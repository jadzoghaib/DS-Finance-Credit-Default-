# Credit Decisioning under a Leakage Trap — ESADE DSF 2026

Binary classification of personal-loan approval (`credit_decision`) on a 25,000-application training set, evaluated on **accuracy** against a **May-2026 out-of-time test set** of 5,000 applications. The brief also graded **variable appropriateness** — which turned out to be the heart of the challenge.

## The headline finding: a deliberate leakage trap

The dataset contains a field called `internal_code`. A single threshold on that one column reproduces the target at **≈99% accuracy** — behaviour no genuine origination-time variable can exhibit. It is a post-decision processing code: information that only exists *after* the credit decision is made, planted as a textbook target-leakage trap.

**This project excludes it and reports honest accuracy without it: ≈0.86 out-of-fold.** Every design decision downstream follows from taking variable appropriateness seriously:

| Excluded variable | Reason |
|---|---|
| `internal_code` | Target leakage — post-decision code, single-threshold ≈99% |
| `external_pd_score` | 100% missing in the test set |
| `religion`, `race` | Protected attributes under fair-lending law — excluded on principle |

## Data forensics (the legacy-systems layer)

The training data merges two source systems, and the seams show. All five issues were detected and repaired in feature engineering:

1. **Income units differ by source**: rows from the `Mon-YYYY` date format store income in thousands (100% overlap) — rescaled ×1000.
2. **`prev_default` has four encodings**: `0/no/1/yes` plus NaN — normalized to binary; missing behaves identically to "no default".
3. **Two date formats** (`Mon-YYYY` vs ISO) — parsed jointly; the format itself becomes a `legacy_source` feature.
4. **`risk_indicator_1` ≡ `risk_indicator_2`** wherever both exist (1,007/1,007 rows) — coalesced into one.
5. **`age` recoverable from `birth_year`** where missing — imputed from application-year minus birth-year.

## Method

- **36 engineered features** from 24 raw columns: income normalization and ratios, credit-score z-fusion across three bureaus (FICO/Vantage/Schufa), risk-indicator coalescing, missingness counters, and a lexicon-based sentiment score over the free-text `analyst_opinion` (the strongest single signal, ρ ≈ 0.49 via out-of-fold target encoding).
- **Temporal awareness**: the test set is entirely May-2026, so training rows are exponentially down-weighted by age (half-life 13 months) — the single largest out-of-time improvement found.
- **Monotonic constraints** (regulatory scorecard requirement): higher income or credit score may only raise approval odds; higher loan-to-income may only lower them.
- **Out-of-fold discipline everywhere**: 5-fold stratified CV with 3-seed averaging; target encodings computed strictly out-of-fold; every candidate feature vetted on a rolling out-of-time harness before inclusion (features that only helped in-fold were rejected).
- **Models**: LightGBM, XGBoost, CatBoost, Random Forest, Extra Trees, Logistic Regression → logistic-regression meta-stack.
- **Decision threshold** tuned on out-of-fold predictions (median of per-fold optima), calibrated to the test-period approval base rate — a single principled cutoff, chosen before scoring.

## Results (out-of-fold accuracy)

| Model | OOF accuracy |
|---|---|
| **GBM Stack (LGB+XGB+CAT → LR)** | **0.8598** |
| Diverse Stack (6 models → LR) | 0.8596 |
| CatBoost | 0.8592 |
| GBM Average | 0.8584 |
| LightGBM | 0.8569 |
| XGBoost | 0.8560 |
| Random Forest | 0.8463 |
| Extra Trees | 0.8433 |
| Logistic Regression | 0.7991 |

The gap between a tuned linear baseline (0.799) and the full ensemble (0.860) is real but modest — most of the signal lives in the features, not the model class. With `internal_code`, any model scores ≈0.99; that delta *is* the leakage.

### Did further ensembling help? No — and that is the finding.

The pipeline was re-run and eight additional ensembling schemes were tested against the champion GBM Stack: recency-weighted meta-learners, fold-aware greedy hill-climb blends, and rank averaging. Every scheme landed within **0.0004** of the stack (all clustered at ≈0.8596) — 4th-decimal noise, not signal. The best hill-climb blend weights CatBoost/LightGBM/XGBoost at 0.47/0.30/0.23 and the linear/tree bagging models at zero, essentially rediscovering the GBM stack. **Conclusion: the model is at the feature-set ceiling; accuracy gains would have to come from new legitimate features, not from a cleverer ensemble.** The experiment script and its raw results are in `_experiments/` for audit.

## Repository structure

```
notebooks/esade_dsf26_credit_decision_final.ipynb   the complete pipeline (EDA → forensics →
                                                    leakage audit → features → tuning → ensemble)
data/raw/            train.csv, test.csv, data dictionary, sample submission
data/processed/      submission.csv (primary), submission_alt.csv (0.50 cut),
                     test_probabilities_final.csv
reports/figures/     all figures exported by the notebook
presentation/        slide decks presented for the course
docs/deck/           HTML summary deck (open index.html)
```

## Reproducing

```bash
uv run --with pandas --with numpy --with scikit-learn --with lightgbm --with xgboost \
       --with catboost --with optuna --with matplotlib --with seaborn --with jupyter \
       jupyter nbconvert --to notebook --execute notebooks/esade_dsf26_credit_decision_final.ipynb
```

Full run ≈ 80–90 minutes (Optuna budgets 2–3 min/model; CatBoost dominates the runtime: 3 seeds × 5 folds). Set seeds are fixed (42/202/777); results reproduce to the fourth decimal.

## Ethics notes

- Protected attributes (`religion`, `race`) are excluded from all models — not because they lack predictive signal, but because using them in a credit decision is illegal and wrong.
- The leakage variable is excluded even though it "wins": reported accuracy reflects information genuinely available at decision time.
- Accuracy is reported out-of-fold on training data; the temporal test set is used exactly as intended — for final evaluation.
