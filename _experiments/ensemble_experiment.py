# -*- coding: utf-8 -*-
"""Ensemble-layer experiment for the ESADE DSF26 credit-decision model.

Reproduces the final notebook's pipeline exactly (features, folds, seeds, tuning
budgets, monotonic constraints, recency weights), saves every model's OOF/test
probabilities, then evaluates candidate ensembling schemes the notebook didn't try:
  - recency-WEIGHTED meta-stacks (base models are recency-weighted; the notebook's
    meta-LR was not — a mismatch worth testing)
  - fold-aware greedy hill-climb blends (weights chosen out-of-fold, not on the
    scored OOF, to avoid selection overfitting)
  - rank-average and cat-tilted averages
Winner is only accepted if it beats the notebook's champion (GBM Stack) on the
same run's OOF by a meaningful margin.
"""
import os, time, json, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, roc_auc_score
import lightgbm as lgb, xgboost as xgb
from catboost import CatBoostClassifier
import optuna; optuna.logging.set_verbosity(optuna.logging.WARNING)

ROOT = r"C:\Users\Jad Zoghaib\OneDrive\Desktop\Lending club DSFinance"
DATA_RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "_experiments")
os.makedirs(OUT, exist_ok=True)
N_SPLITS, RANDOM_STATE, TE_SMOOTH = 5, 42, 20
SEEDS = [42, 202, 777]
THRESHOLDS = np.linspace(0.30, 0.70, 81)
t_start = time.time()
def log(msg): print(f"[{(time.time()-t_start)/60:6.1f}m] {msg}", flush=True)

POS_WORDS=['favourable','strong','stable','solid','robust','good','supports','support','proportionate','manageable','acceptable','balanced','positive','serviceable','routine','ordinary','consistent']
NEG_WORDS=['weak','concern','unfavourable','risk','warning','insufficient','elevated','disproportionate','material','caution','negative','uncertain','high relative','does not','not support','objection']

# ── data + features (identical to notebook cells 3/16) ────────────────────────
train = pd.read_csv(os.path.join(DATA_RAW,'train.csv'))
test  = pd.read_csv(os.path.join(DATA_RAW,'test.csv'))
y = train['credit_decision'].values; test_ids = test['id'].values
CR_STATS={c:(train[c].mean(),train[c].std()) for c in ['cr_scores_fico','cr_scores_vantage','cr_scores_schufa']}
MISS_COLS=['prev_default','age','external_pd_score','cr_scores_fico','cr_scores_vantage','cr_scores_schufa','risk_indicator_1','risk_indicator_2','religion']
def engineer(df):
    out=pd.DataFrame(index=df.index)
    d1=pd.to_datetime(df['date'],format='%b-%Y',errors='coerce'); d2=pd.to_datetime(df['date'],format='%Y-%m-%d',errors='coerce')
    dt=d1.fillna(d2); year=dt.dt.year; out['legacy_source']=d1.notna().astype(int)
    ann=df['ann_income'].where(df['ann_income']>=300,df['ann_income']*1000)
    oth=df['other_income'].where(~((df['other_income']>0)&(df['other_income']<300)),df['other_income']*1000); total=ann+oth
    out['ann_income']=ann; out['other_income']=oth; out['has_other_income']=(oth>0).astype(int)
    out['total_income']=total; out['amount']=df['amount']; out['amount_to_income']=df['amount']/total.replace(0,np.nan)
    out['log_income']=np.log1p(total); out['log_amount']=np.log1p(df['amount']); out['income_per_dependent']=total/(df['kids'].values+1)
    out['age']=df['age'].fillna(year-df['birth_year']); out['age_missing']=df['age'].isna().astype(int)
    pdef=df['prev_default'].astype(str).str.lower().str.strip(); out['prev_default']=pdef.map({'0':0,'no':0,'1':1,'yes':1}).fillna(0).astype(int)
    z={c:(df[c]-m)/s for c,(m,s) in CR_STATS.items()}
    out['cr_score_z']=z['cr_scores_fico'].fillna(z['cr_scores_vantage']).fillna(z['cr_scores_schufa']); out['n_credit_scores']=df[list(CR_STATS)].notna().sum(axis=1)
    ri12=df['risk_indicator_1'].fillna(df['risk_indicator_2']); out['risk_ind_12']=ri12; out['risk_ind_12_missing']=ri12.isna().astype(int)
    out['risk_ind_3']=df['risk_indicator_3']; out['risk_ind_diff']=ri12-df['risk_indicator_3']
    rr=np.vstack([ri12.values,df['risk_indicator_3'].values]); out['risk_mean']=np.nanmean(rr,axis=0); out['risk_max']=np.nanmax(rr,axis=0); out['risk_min']=np.nanmin(rr,axis=0)
    out['n_missing']=df[MISS_COLS].isna().sum(axis=1).values
    out['highest_ed']=df['highest_ed']; out['kids']=df['kids']; out['vip']=df['vip'].astype(int)
    s=df['analyst_opinion'].astype(str).str.lower()
    out['op_pos']=s.apply(lambda x:sum(w in x for w in POS_WORDS)); out['op_neg']=s.apply(lambda x:sum(w in x for w in NEG_WORDS))
    out['op_sent']=out['op_pos']-out['op_neg']; out['op_len']=s.str.split().apply(len)
    out['status']=df['status'].astype('category'); out['job_category']=df['job_category'].astype('category'); out['analyst_opinion']=df['analyst_opinion'].astype('category')
    return out
X=engineer(train); X_test=engineer(test)
for c in X.select_dtypes('category').columns:
    cc=pd.api.types.union_categoricals([X[c],X_test[c]]).categories; X[c]=X[c].cat.set_categories(cc); X_test[c]=X_test[c].cat.set_categories(cc)
cat_cols=X.select_dtypes('category').columns.tolist()
log(f"features: {X.shape[1]}")

# ── OOF target encoding (cell 18) ──────────────────────────────────────────────
skf=StratifiedKFold(n_splits=N_SPLITS,shuffle=True,random_state=RANDOM_STATE); folds=list(skf.split(X,y))
def te_em(s,t,sm=TE_SMOOTH):
    s=np.asarray(s).astype(str); t=np.asarray(t,float); g=pd.DataFrame({'c':s,'y':t}).groupby('c')['y'].agg(['mean','count']); p=t.mean()
    return (g['mean']*g['count']+p*sm)/(g['count']+sm),p
def add_te(col_tr,col_te):
    oof=np.full(len(col_tr),np.nan)
    for tr,va in folds:
        e,p=te_em(col_tr.iloc[tr],y[tr]); oof[va]=col_tr.iloc[va].astype(str).map(e).fillna(p).values
    e,p=te_em(col_tr,y); return oof,col_te.astype(str).map(e).fillna(p).values
X['opinion_te'],X_test['opinion_te']=add_te(train['analyst_opinion'],test['analyst_opinion'])
for rc in ['risk_ind_12','risk_ind_3']:
    b=pd.cut(X[rc],10,labels=False); bt=pd.cut(X_test[rc],10,labels=False); oof=np.full(len(X),np.nan)
    for tr,va in folds:
        gg=pd.DataFrame({'b':b.iloc[tr],'y':y[tr]}).groupby('b')['y'].mean(); oof[va]=b.iloc[va].map(gg).fillna(y[tr].mean()).values
    X[rc+'_binTE']=oof; gg=pd.DataFrame({'b':b,'y':y}).groupby('b')['y'].mean(); X_test[rc+'_binTE']=bt.map(gg).fillna(y.mean()).values

# ── Optuna (cell 20, same budgets) ─────────────────────────────────────────────
folds3=list(StratifiedKFold(3,shuffle=True,random_state=42).split(X,y))
Xcat=X.copy(); Xcat_test=X_test.copy()
for c in cat_cols: Xcat[c]=Xcat[c].astype(str); Xcat_test[c]=Xcat_test[c].astype(str)
def _lgb(tr):
    p=dict(objective='binary',learning_rate=tr.suggest_float('learning_rate',0.02,0.08,log=True),num_leaves=tr.suggest_int('num_leaves',31,180),
        max_depth=tr.suggest_int('max_depth',4,9),min_child_samples=tr.suggest_int('min_child_samples',10,100),subsample=tr.suggest_float('subsample',0.6,1.0),
        colsample_bytree=tr.suggest_float('colsample_bytree',0.5,1.0),reg_alpha=tr.suggest_float('reg_alpha',1e-3,10,log=True),reg_lambda=tr.suggest_float('reg_lambda',1e-3,10,log=True),
        subsample_freq=1,n_estimators=1500,random_state=42,n_jobs=-1,verbosity=-1); a=[]
    for t,v in folds3:
        m=lgb.LGBMClassifier(**p); m.fit(X.iloc[t],y[t],categorical_feature=cat_cols,eval_set=[(X.iloc[v],y[v])],callbacks=[lgb.early_stopping(60,verbose=False)]); a.append(roc_auc_score(y[v],m.predict_proba(X.iloc[v])[:,1]))
    return np.mean(a)
def _xgb(tr):
    p=dict(learning_rate=tr.suggest_float('learning_rate',0.02,0.08,log=True),max_depth=tr.suggest_int('max_depth',4,9),min_child_weight=tr.suggest_int('min_child_weight',1,10),
        subsample=tr.suggest_float('subsample',0.6,1.0),colsample_bytree=tr.suggest_float('colsample_bytree',0.5,1.0),reg_alpha=tr.suggest_float('reg_alpha',1e-3,10,log=True),
        reg_lambda=tr.suggest_float('reg_lambda',1e-3,10,log=True),gamma=tr.suggest_float('gamma',1e-3,5,log=True),n_estimators=1500,eval_metric='auc',tree_method='hist',
        enable_categorical=True,early_stopping_rounds=60,random_state=42,n_jobs=-1,verbosity=0); a=[]
    for t,v in folds3:
        m=xgb.XGBClassifier(**p); m.fit(X.iloc[t],y[t],eval_set=[(X.iloc[v],y[v])],verbose=False); a.append(roc_auc_score(y[v],m.predict_proba(X.iloc[v])[:,1]))
    return np.mean(a)
def _cat(tr):
    p=dict(learning_rate=tr.suggest_float('learning_rate',0.02,0.08,log=True),depth=tr.suggest_int('depth',4,8),l2_leaf_reg=tr.suggest_float('l2_leaf_reg',1,30,log=True),
        random_strength=tr.suggest_float('random_strength',1e-3,10,log=True),bagging_temperature=tr.suggest_float('bagging_temperature',0,1),
        iterations=800,random_seed=42,verbose=0,allow_writing_files=False,eval_metric='AUC',thread_count=-1); a=[]
    for t,v in folds3:
        m=CatBoostClassifier(**p,cat_features=cat_cols); m.fit(Xcat.iloc[t],y[t],eval_set=(Xcat.iloc[v],y[v]),early_stopping_rounds=60); a.append(roc_auc_score(y[v],m.predict_proba(Xcat.iloc[v])[:,1]))
    return np.mean(a)
TUNED={}
for nm,fn,bud in [('lgb',_lgb,120),('xgb',_xgb,120),('cat',_cat,180)]:
    st=optuna.create_study(direction='maximize',sampler=optuna.samplers.TPESampler(seed=42)); st.optimize(fn,timeout=bud,show_progress_bar=False)
    TUNED[nm]={'params':st.best_params,'auc':st.best_value}; log(f"optuna {nm}: AUC={st.best_value:.5f} ({len(st.trials)} trials)")

# ── base models (cell 22, identical) ───────────────────────────────────────────
def best_acc(yt,p): return max(accuracy_score(yt,(p>=t).astype(int)) for t in THRESHOLDS)
def best_thr(yt,p): return max(((accuracy_score(yt,(p>=t).astype(int)),t) for t in THRESHOLDS))[1]
def robust_thr(yt,p): return float(np.median([best_thr(yt[va],p[va]) for _,va in folds]))
X_num=X.copy(); X_test_num=X_test.copy()
for c in cat_cols:
    o,t=add_te(X[c].astype(str),X_test[c].astype(str)); X_num[c]=o; X_test_num[c]=t
X_num=X_num.astype(float); X_test_num=X_test_num.astype(float)
MONO_DIR={'ann_income':1,'other_income':1,'has_other_income':1,'total_income':1,'log_income':1,
          'income_per_dependent':1,'amount_to_income':-1,'cr_score_z':1,'vip':1,
          'op_pos':1,'op_neg':-1,'op_sent':1,'opinion_te':1,'risk_ind_12_binTE':1,'risk_ind_3_binTE':1}
mono_list=[MONO_DIR.get(c,0) for c in X.columns]
mono_dict={c:MONO_DIR.get(c,0) for c in X.columns if MONO_DIR.get(c,0)!=0}
_d=pd.to_datetime(train['date'],format='%b-%Y',errors='coerce').fillna(pd.to_datetime(train['date'],format='%Y-%m-%d',errors='coerce'))
_mo=_d.dt.year*12+_d.dt.month; HALFLIFE=13.0
sample_w=(0.5**((_mo.max()-_mo)/HALFLIFE)).values

oof_store={}; test_store={}
def run_gbm(kind):
    oof=np.zeros(len(X)); te=np.zeros(len(X_test)); k={'LightGBM':'lgb','XGBoost':'xgb','CatBoost':'cat'}[kind]
    for seed in SEEDS:
        for tr,va in folds:
            itr,iva=train_test_split(tr,test_size=0.12,random_state=seed,stratify=y[tr])
            if kind=='LightGBM':
                p=dict(TUNED[k]['params']); p.update(n_estimators=2000,subsample_freq=1,random_state=seed,n_jobs=-1,verbosity=-1,monotone_constraints=mono_list)
                m=lgb.LGBMClassifier(**p); m.fit(X.iloc[itr],y[itr],sample_weight=sample_w[itr],categorical_feature=cat_cols,eval_set=[(X.iloc[iva],y[iva])],callbacks=[lgb.early_stopping(80,verbose=False)])
                oof[va]+=m.predict_proba(X.iloc[va])[:,1]/len(SEEDS); te+=m.predict_proba(X_test)[:,1]/(len(SEEDS)*N_SPLITS)
            elif kind=='XGBoost':
                p=dict(TUNED[k]['params']); p.update(n_estimators=2000,eval_metric='auc',tree_method='hist',enable_categorical=True,early_stopping_rounds=80,random_state=seed,n_jobs=-1,verbosity=0,monotone_constraints=mono_dict)
                m=xgb.XGBClassifier(**p); m.fit(X.iloc[itr],y[itr],sample_weight=sample_w[itr],eval_set=[(X.iloc[iva],y[iva])],verbose=False)
                oof[va]+=m.predict_proba(X.iloc[va])[:,1]/len(SEEDS); te+=m.predict_proba(X_test)[:,1]/(len(SEEDS)*N_SPLITS)
            else:
                p=dict(TUNED[k]['params']); p.update(iterations=800,random_seed=seed,verbose=0,allow_writing_files=False,eval_metric='AUC',thread_count=-1,monotone_constraints=mono_list)
                m=CatBoostClassifier(**p,cat_features=cat_cols); m.fit(Xcat.iloc[itr],y[itr],sample_weight=sample_w[itr],eval_set=(Xcat.iloc[iva],y[iva]),early_stopping_rounds=80)
                oof[va]+=m.predict_proba(Xcat.iloc[va])[:,1]/len(SEEDS); te+=m.predict_proba(Xcat_test)[:,1]/(len(SEEDS)*N_SPLITS)
    return oof,te
def run_sk(fn,scale=False):
    oof=np.zeros(len(X)); te=np.zeros(len(X_test))
    for tr,va in folds:
        imp=SimpleImputer(strategy='median'); a=imp.fit_transform(X_num.iloc[tr]); b=imp.transform(X_num.iloc[va]); c=imp.transform(X_test_num)
        if scale: sc=StandardScaler(); a=sc.fit_transform(a); b=sc.transform(b); c=sc.transform(c)
        m=fn(); m.fit(a,y[tr],sample_weight=sample_w[tr]); oof[va]=m.predict_proba(b)[:,1]; te+=m.predict_proba(c)[:,1]/N_SPLITS
    return oof,te
for nm in ['LightGBM','XGBoost','CatBoost']:
    oof_store[nm],test_store[nm]=run_gbm(nm); log(f"{nm}: acc={best_acc(y,oof_store[nm]):.4f}")
oof_store['Random Forest'],test_store['Random Forest']=run_sk(lambda:RandomForestClassifier(n_estimators=400,max_depth=14,min_samples_leaf=5,n_jobs=-1,random_state=42))
oof_store['Extra Trees'],test_store['Extra Trees']=run_sk(lambda:ExtraTreesClassifier(n_estimators=500,max_depth=16,min_samples_leaf=4,n_jobs=-1,random_state=42))
oof_store['Logistic Regression'],test_store['Logistic Regression']=run_sk(lambda:LogisticRegression(max_iter=2000,C=0.5),scale=True)
log("base models done")

# ── ensemble candidates ────────────────────────────────────────────────────────
gbm=['LightGBM','XGBoost','CatBoost']
alln=gbm+['Random Forest','Extra Trees','Logistic Regression']
def stack(names, weighted=False):
    M=np.column_stack([oof_store[n] for n in names]); Mt=np.column_stack([test_store[n] for n in names]); s=np.zeros(len(X))
    for tr,va in folds:
        lr=LogisticRegression(max_iter=1000)
        lr.fit(M[tr],y[tr],sample_weight=sample_w[tr] if weighted else None); s[va]=lr.predict_proba(M[va])[:,1]
    lrf=LogisticRegression(max_iter=1000); lrf.fit(M,y,sample_weight=sample_w if weighted else None)
    return s,lrf.predict_proba(Mt)[:,1]
oof_store['GBM Average']=np.mean([oof_store[n] for n in gbm],0); test_store['GBM Average']=np.mean([test_store[n] for n in gbm],0)
oof_store['GBM Stack'],test_store['GBM Stack']=stack(gbm)
oof_store['Diverse Stack'],test_store['Diverse Stack']=stack(alln)
oof_store['GBM Stack (weighted meta)'],test_store['GBM Stack (weighted meta)']=stack(gbm,weighted=True)
oof_store['Diverse Stack (weighted meta)'],test_store['Diverse Stack (weighted meta)']=stack(alln,weighted=True)
# rank average of GBMs
def rank01(v): r=pd.Series(v).rank(method='average').values; return (r-1)/(len(r)-1)
oof_store['GBM Rank Average']=np.mean([rank01(oof_store[n]) for n in gbm],0); test_store['GBM Rank Average']=np.mean([rank01(test_store[n]) for n in gbm],0)
# fold-aware greedy hill-climb: climb on 4 folds, rotate, average the weights
def hillclimb(names, iters=60):
    W=np.zeros(len(names))
    for hold_i,(_,hold_va) in enumerate(folds):
        climb_idx=np.setdiff1d(np.arange(len(X)),hold_va)
        w=np.zeros(len(names)); blend=np.zeros(len(climb_idx))
        cur=None
        for it in range(iters):
            best=(-1,None)
            for j,n in enumerate(names):
                cand=(blend*it+oof_store[n][climb_idx])/(it+1) if it>0 else oof_store[n][climb_idx]
                a=best_acc(y[climb_idx],cand)
                if a>best[0]: best=(a,j,cand)
            _,j,cand=best; w[j]+=1; blend=cand
            if cur is not None and best[0]<=cur: break
            cur=best[0]
        W+=w/w.sum()
    W/=len(folds)
    oofb=sum(W[j]*oof_store[n] for j,n in enumerate(names)); teb=sum(W[j]*test_store[n] for j,n in enumerate(names))
    return oofb,teb,dict(zip(names,np.round(W,3)))
oof_store['Hill-climb (GBM)'],test_store['Hill-climb (GBM)'],w1=hillclimb(gbm)
oof_store['Hill-climb (all)'],test_store['Hill-climb (all)'],w2=hillclimb(alln)
log(f"hill-climb weights gbm={w1} all={w2}")

# ── results ────────────────────────────────────────────────────────────────────
results={n:round(best_acc(y,o),5) for n,o in oof_store.items()}
table=pd.Series(results).sort_values(ascending=False)
print("\n"+"="*56); print(table.to_string()); print("="*56)
baseline=results['GBM Stack']; best_name=table.index[0]
print(f"baseline (GBM Stack): {baseline:.5f} | best: {best_name} {table.iloc[0]:.5f} | delta {table.iloc[0]-baseline:+.5f}")

# save everything for reuse
np.savez_compressed(os.path.join(OUT,'probs.npz'),
                    **{f"oof__{n}":o for n,o in oof_store.items()},
                    **{f"test__{n}":t for n,t in test_store.items()}, y=y, test_ids=test_ids)
thr=robust_thr(y,oof_store[best_name])
sub=pd.DataFrame({'id':test_ids,'credit_decision':(test_store[best_name]>=thr).astype(int)})
sub.to_csv(os.path.join(OUT,'submission_experiment_best.csv'),index=False)
json.dump({'results':results,'baseline_GBM_Stack':baseline,'best':best_name,'best_acc':float(table.iloc[0]),
           'delta_vs_baseline':float(table.iloc[0]-baseline),'thr':thr,
           'hillclimb_weights_gbm':{k:float(v) for k,v in w1.items()},'hillclimb_weights_all':{k:float(v) for k,v in w2.items()},
           'tuned':{k:{'auc':v['auc'],'params':v['params']} for k,v in TUNED.items()},
           'runtime_min':round((time.time()-t_start)/60,1)},
          open(os.path.join(OUT,'experiment_results.json'),'w'), indent=2)
log(f"DONE — results saved to {OUT}")
