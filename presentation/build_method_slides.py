"""
Build esade_dsf26_methods.pptx — 2 slides
Slide 1: OOF target encoding + Optuna hyperparameter tuning
Slide 2: Model training tree (all models + accuracies + ensemble connections)
"""
import sys, pathlib
sys.path.insert(0, r"C:\Users\Jad Zoghaib\.claude\skills\consulting-deck\builders")

from _base import (load_style, blank_slide, add_rect, add_text, add_hline, add_vline,
                   add_title_block, add_slide_chrome, draw_slide_background,
                   PP_ALIGN, MSO_ANCHOR, Inches, Pt, rgb)
from deck import Deck
from pptx import Presentation as _Prs
from pptx.dml.color import RGBColor

FIRM     = "esade_sm"
TEMPLATE = r"C:\Users\Jad Zoghaib\.claude\skills\consulting-deck\references\templates\ESADE Consulting.pptx"
SOURCE   = "ESADE DSF 2026 · Kaggle Credit Decision Competition"
OUT      = r"C:\Users\Jad Zoghaib\OneDrive\Desktop\Lending club DSFinance\presentation\esade_dsf26_methods.pptx"

style  = load_style(FIRM)
cw     = style["canvas_w"]
ch     = style["canvas_h"]
ml     = style["margin_l"]
mr     = style["margin_r"]
bw     = cw - ml - mr

NAV   = style["primary"]        # 224BB9
DARK  = style["primary_dark"]   # 000B32
ACC_L = style["primary_light"]  # EDEDFB
MID   = style["accent"]         # F1595C
GREY  = style["gray_mid"]       # 595959
LGREY = style["gray_light"]     # D9D9D9
OFFWH = style["off_white"]      # F5F5F5
GREEN = "1A7340"
GRN_L = "E8F5EE"

d = Deck(firm=FIRM, source=SOURCE, template=TEMPLATE)
_prs = _Prs(TEMPLATE)
_prs.slide_width  = Inches(cw)
_prs.slide_height = Inches(ch)
_RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_lst  = _prs.slides._sldIdLst
while len(_lst) > 0:
    _el = _lst[0]; _rId = _el.get(f'{{{_RELS}}}id')
    _prs.part.drop_rel(_rId); _lst.remove(_el)
d.prs = _prs

def hline(sh, x, y, w, color_hex, h=0.03):
    """Thin horizontal rectangle used as a line."""
    add_rect(sh, x, y - h/2, w, h, color_hex)

def vline_rect(sh, x, y_top, y_bot, color_hex, w=0.03):
    """Thin vertical rectangle used as a line."""
    add_rect(sh, x - w/2, y_top, w, y_bot - y_top, color_hex)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — OOF Target Encoding + Optuna
# ═══════════════════════════════════════════════════════════════════════════════
slide1 = blank_slide(d.prs)
sh1    = slide1.shapes
draw_slide_background(sh1, style)
body_y = add_title_block(sh1, style,
    "Two preparatory steps before model training: anti-leakage encoding, then hyperparameter search",
    "")
add_slide_chrome(sh1, style, SOURCE, d.page_counter)
d.page_counter += 1

PANEL_Y  = body_y + 0.08
PANEL_H  = style["footer_y"] - 0.30 - PANEL_Y   # ≈ 5.9"

# ── Left panel: OOF encoding ───────────────────────────────────────────────────
LEFT_W  = bw * 0.54     # ≈ 6.60"
SEP_X   = ml + LEFT_W + 0.12
RIGHT_X = SEP_X + 0.22
RIGHT_W = ml + bw - RIGHT_X

# Left panel header
add_rect(sh1, ml, PANEL_Y, LEFT_W, 0.30, NAV)
add_text(sh1, "STEP 1  —  OUT-OF-FOLD TARGET ENCODING (analyst_opinion, risk bins)",
         ml+0.14, PANEL_Y+0.04, LEFT_W-0.20, 0.22,
         font="Arial", size=8, bold=True, color_hex="FFFFFF")

# Sub-layout inside left panel:
#   left sub (fold diagram): 42% of LEFT_W
#   right sub (process text): 58% of LEFT_W
FOLD_COL_W  = LEFT_W * 0.42
PROC_COL_X  = ml + FOLD_COL_W + 0.15
PROC_COL_W  = LEFT_W - FOLD_COL_W - 0.18

FOLDS_START = PANEL_Y + 0.40
FOLD_H      = 0.54
FOLD_GAP    = 0.09
FOLDS = [
    (NAV,   "Fold 1",  "VALIDATION FOLD — gets encoded"),
    (ACC_L, "Fold 2",  "training source"),
    (ACC_L, "Fold 3",  "training source"),
    (ACC_L, "Fold 4",  "training source"),
    (ACC_L, "Fold 5",  "training source"),
]
FOLD_TX = ["FFFFFF", NAV, NAV, NAV, NAV]
fold_centers = []
for i, (fill, label, sublabel) in enumerate(FOLDS):
    fy = FOLDS_START + i * (FOLD_H + FOLD_GAP)
    add_rect(sh1, ml+0.10, fy, FOLD_COL_W-0.10, FOLD_H, fill, NAV, 0.75)
    add_text(sh1, label, ml+0.18, fy+0.05, FOLD_COL_W-0.28, 0.24,
             font="Georgia", size=10, bold=True, color_hex=FOLD_TX[i])
    add_text(sh1, sublabel, ml+0.18, fy+0.28, FOLD_COL_W-0.28, 0.20,
             font="Arial", size=7.5, color_hex=FOLD_TX[i])
    fold_centers.append(fy + FOLD_H/2)

# Bracket on the right side of folds 2-5
BRACK_X = ml + FOLD_COL_W + 0.02
BRACK_W = 0.08
brack_top    = fold_centers[1] - 0.06
brack_bottom = fold_centers[4] + 0.06
add_rect(sh1, BRACK_X, brack_top, BRACK_W, brack_bottom - brack_top, None, GREY, 0.75)
# Short label
add_text(sh1, "compute\nrate", BRACK_X + BRACK_W + 0.03, (brack_top+brack_bottom)/2 - 0.18,
         0.50, 0.36, font="Arial", size=6.5, color_hex=GREY, align=PP_ALIGN.CENTER)

# Arrow down from bracket midpoint toward fold 1
ARR_Y_START = (brack_top + brack_bottom)/2
ARR_Y_END   = fold_centers[0] + FOLD_H/2 + 0.04
add_rect(sh1, BRACK_X + BRACK_W/2 - 0.015, ARR_Y_START,
         0.03, ARR_Y_END - ARR_Y_START, GREY)
# Arrowhead (small triangle via text "▼")
add_text(sh1, "▼", BRACK_X + BRACK_W/2 - 0.12, ARR_Y_END,
         0.24, 0.20, font="Arial", size=10, color_hex=GREY, align=PP_ALIGN.CENTER)

# Process steps in right sub-column
steps = [
    ("1", "Split into 5 folds",
     "The 25,000 training rows are divided into 5 equal groups using stratified sampling (same approval rate in each fold)."),
    ("2", "For each fold in turn: hold it out",
     "One fold becomes the 'validation' fold. The other 4 folds become the 'training source' for the encoding calculation."),
    ("3", "Compute approval rate per template",
     "Using only the 4 training-source folds: for each of the 60 analyst opinion templates, compute the approval rate. Apply smoothing (factor=20) so rare templates shrink toward the global mean."),
    ("4", "Encode the validation fold",
     "Replace each row's raw opinion text with the rate just computed — from data that row was NOT part of."),
    ("5", "Repeat for all 5 folds",
     "Every row gets encoded exactly once, using only the other rows. No row ever influences its own encoding. This is the anti-leakage guarantee."),
]
STEP_H   = (PANEL_H - 0.42) / len(steps) - 0.06
STEP_Y   = PANEL_Y + 0.38
for i, (num, headline, body) in enumerate(steps):
    sy = STEP_Y + i * (STEP_H + 0.06)
    # Number circle
    add_rect(sh1, PROC_COL_X, sy + 0.04, 0.26, 0.26, NAV)
    add_text(sh1, num, PROC_COL_X, sy + 0.04, 0.26, 0.26,
             font="Georgia", size=10, bold=True, color_hex="FFFFFF",
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    # Headline
    add_text(sh1, headline, PROC_COL_X + 0.32, sy + 0.04, PROC_COL_W - 0.32, 0.22,
             font="Georgia", size=9, bold=True, color_hex=NAV)
    # Body
    add_text(sh1, body, PROC_COL_X + 0.32, sy + 0.26, PROC_COL_W - 0.32, STEP_H - 0.26,
             font="Arial", size=7.5, color_hex=GREY, wrap=True, line_spacing=1.3)

# Separator
add_vline(sh1, SEP_X, PANEL_Y, PANEL_Y + PANEL_H, LGREY, 0.5)

# ── Right panel: Optuna ────────────────────────────────────────────────────────
add_rect(sh1, RIGHT_X, PANEL_Y, RIGHT_W, 0.30, NAV)
add_text(sh1, "STEP 2  —  HYPERPARAMETER TUNING (Optuna TPE)",
         RIGHT_X+0.14, PANEL_Y+0.04, RIGHT_W-0.20, 0.22,
         font="Arial", size=8, bold=True, color_hex="FFFFFF")

add_text(sh1, "Tuned on 3-fold AUC (smoother than accuracy — faster convergence for tree search). "
              "Search space bounded: depth ≤ 9, lr ≥ 0.02, iterations ≤ 1,500.",
         RIGHT_X+0.08, PANEL_Y+0.36, RIGHT_W-0.12, 0.34,
         font="Arial", size=7.5, color_hex=GREY, wrap=True, line_spacing=1.3)

OPT_MODELS = [
    ("LightGBM",  "7 trials", "0.9365",
     "learning rate, num_leaves, max_depth,\nmin_child_samples, subsample,\ncolsample_bytree, reg_alpha, reg_lambda"),
    ("XGBoost",   "4 trials", "0.9349",
     "learning rate, max_depth, min_child_weight,\nsubsample, colsample_bytree,\nreg_alpha, reg_lambda, gamma"),
    ("CatBoost",  "1 trial",  "0.9376",
     "learning rate, depth, l2_leaf_reg,\nrandom_strength, bagging_temperature"),
]
CARD_START = PANEL_Y + 0.78
CARD_H     = (PANEL_H - 0.82) / 3 - 0.10
for i, (name, trials, auc, params) in enumerate(OPT_MODELS):
    cy = CARD_START + i * (CARD_H + 0.10)
    add_rect(sh1, RIGHT_X+0.08, cy, RIGHT_W-0.08, CARD_H, ACC_L, NAV, 0.75)
    # Model name bar
    add_rect(sh1, RIGHT_X+0.08, cy, RIGHT_W-0.08, 0.28, NAV)
    add_text(sh1, name, RIGHT_X+0.18, cy+0.04, (RIGHT_W-0.28)*0.55, 0.20,
             font="Georgia", size=10, bold=True, color_hex="FFFFFF")
    add_text(sh1, f"{trials}  ·  Best AUC {auc}",
             RIGHT_X+0.18 + (RIGHT_W-0.28)*0.55, cy+0.06, (RIGHT_W-0.28)*0.42, 0.18,
             font="Arial", size=8, color_hex=ACC_L, align=PP_ALIGN.RIGHT)
    add_text(sh1, "Tuned params:", RIGHT_X+0.18, cy+0.34, RIGHT_W-0.30, 0.18,
             font="Arial", size=7.5, bold=True, color_hex=GREY)
    add_text(sh1, params, RIGHT_X+0.18, cy+0.52, RIGHT_W-0.28, CARD_H-0.58,
             font="Arial", size=7.5, color_hex=GREY, wrap=True, line_spacing=1.25)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Model Training Tree
# ═══════════════════════════════════════════════════════════════════════════════
slide2 = blank_slide(d.prs)
sh2    = slide2.shapes
draw_slide_background(sh2, style)
body_y2 = add_title_block(sh2, style,
    "Six models trained independently — the GBM trio then stacked via a logistic regression meta-learner",
    "OOF accuracy reported for each model (5-fold × 3 seeds). sklearn model accuracies are approximate.")
add_slide_chrome(sh2, style, SOURCE, d.page_counter)
d.page_counter += 1

# ── Layout constants ────────────────────────────────────────────────────────────
MODEL_X  = ml           # 0.55
MODEL_W  = 5.10
MODEL_R  = MODEL_X + MODEL_W   # 5.65

ENS_X    = 8.10
ENS_W    = ml + bw - ENS_X     # 12.78 - 8.10 = 4.68
ENS_R    = ENS_X + ENS_W       # 12.78

START_Y  = body_y2 + 0.10
BOX_H    = 0.82
GAP      = 0.09
STEP     = BOX_H + GAP

# 6 model y positions
LGB_Y = START_Y
XGB_Y = START_Y + STEP
CB_Y  = START_Y + 2*STEP
SEP_LINE_Y = CB_Y + BOX_H + 0.14
RF_Y  = SEP_LINE_Y + 0.18
ET_Y  = RF_Y + STEP
LR_Y  = ET_Y + STEP

def mcy(y): return y + BOX_H/2   # center-y of a box

LGB_CY = mcy(LGB_Y); XGB_CY = mcy(XGB_Y); CB_CY = mcy(CB_Y)
RF_CY  = mcy(RF_Y);  ET_CY  = mcy(ET_Y);  LR_CY = mcy(LR_Y)

GBM_MID = (LGB_CY + CB_CY) / 2   # midpoint of GBM trio — ensembles aligned to this
ALL_MID = (LGB_CY + LR_CY) / 2   # midpoint of all 6

# ── Ensemble box positions — aligned to bracket midpoints, no overlap ───────────
ENS_H = 1.42
# GBM Stack centered on GBM trio midpoint
GBM_STACK_CY = GBM_MID
GBM_STACK_Y  = GBM_STACK_CY - ENS_H/2
# Diverse Stack: push down enough to clear GBM Stack + 0.25" gap
DIV_STACK_Y  = GBM_STACK_Y + ENS_H + 0.30
DIV_STACK_CY = DIV_STACK_Y + ENS_H/2

# Bracket x positions (right of model column, left of connector zone)
BRACK1_X = MODEL_R + 0.22   # NAV blue bracket for GBM trio → GBM Stack
BRACK2_X = MODEL_R + 0.44   # grey bracket for all 6 → Diverse Stack

# ── GROUP HEADERS ───────────────────────────────────────────────────────────────
HDR_H = 0.22
add_rect(sh2, MODEL_X, START_Y - HDR_H - 0.04, MODEL_W, HDR_H, NAV)
add_text(sh2, "GBM LEARNERS  —  Optuna-tuned, monotonic constraints, 3-seed averaging",
         MODEL_X+0.12, START_Y - HDR_H - 0.04 + 0.02, MODEL_W-0.20, HDR_H-0.04,
         font="Arial", size=7, bold=True, color_hex="FFFFFF")

SKLEARN_HDR_Y = RF_Y - HDR_H - 0.06
add_rect(sh2, MODEL_X, SKLEARN_HDR_Y, MODEL_W, HDR_H, GREY)
add_text(sh2, "SCIKIT-LEARN LEARNERS  —  recency-weighted, no hyperparameter tuning",
         MODEL_X+0.12, SKLEARN_HDR_Y+0.02, MODEL_W-0.20, HDR_H-0.04,
         font="Arial", size=7, bold=True, color_hex="FFFFFF")

# ── INDIVIDUAL MODEL BOXES ─────────────────────────────────────────────────────
MODELS = [
    (LGB_Y, "LightGBM",      "85.69%", NAV,  "FFFFFF"),
    (XGB_Y, "XGBoost",       "85.60%", NAV,  "FFFFFF"),
    (CB_Y,  "CatBoost",      "85.92%", NAV,  "FFFFFF"),
    (RF_Y,  "Random Forest", "~84.5%", GREY, "FFFFFF"),
    (ET_Y,  "Extra Trees",   "~84.5%", GREY, "FFFFFF"),
    (LR_Y,  "Logistic Reg.", "~83.0%", GREY, "FFFFFF"),
]
for (by, name, acc, fill, txt) in MODELS:
    add_rect(sh2, MODEL_X, by, MODEL_W, BOX_H, "FFFFFF", fill, 1.2)
    # Left accent bar (colored)
    add_rect(sh2, MODEL_X, by, 0.10, BOX_H, fill)
    # Model name
    add_text(sh2, name, MODEL_X+0.20, by+0.12, MODEL_W*0.55, 0.32,
             font="Georgia", size=12, bold=True, color_hex=fill)
    # Accuracy badge
    add_rect(sh2, MODEL_X + MODEL_W - 1.22, by + 0.20, 1.10, 0.42, fill)
    add_text(sh2, acc,
             MODEL_X + MODEL_W - 1.22, by + 0.20, 1.10, 0.42,
             font="Georgia", size=16, bold=True, color_hex="FFFFFF",
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    # OOF label
    add_text(sh2, "OOF accuracy",
             MODEL_X + MODEL_W - 1.22, by + 0.62, 1.10, 0.16,
             font="Arial", size=6.5, color_hex=GREY, align=PP_ALIGN.CENTER)

# GBM separator line between CatBoost and Random Forest
add_hline(sh2, MODEL_X, SEP_LINE_Y, MODEL_W, LGREY, 0.75)

# ── CONNECTOR LINES — bracket + rectangle approach (no add_connector) ───────────

# --- Diverse Stack (grey, drawn first so blue sits on top) ---
# Stubs: each model right edge → BRACK2_X
for model_cy in [LGB_CY, XGB_CY, CB_CY, RF_CY, ET_CY, LR_CY]:
    hline(sh2, MODEL_R, model_cy + 0.015, BRACK2_X - MODEL_R, LGREY, h=0.022)
# Vertical bracket spanning all 6
vline_rect(sh2, BRACK2_X, LGB_CY + 0.015, LR_CY + 0.015, LGREY, w=0.022)
# Spine from bracket midpoint to Diverse Stack left edge
hline(sh2, BRACK2_X, DIV_STACK_CY, ENS_X - BRACK2_X, LGREY, h=0.022)

# --- GBM Stack (NAV blue, on top) ---
# Stubs: each GBM right edge → BRACK1_X
for model_cy in [LGB_CY, XGB_CY, CB_CY]:
    hline(sh2, MODEL_R, model_cy, BRACK1_X - MODEL_R, NAV, h=0.032)
# Vertical bracket spanning GBM trio
vline_rect(sh2, BRACK1_X, LGB_CY, CB_CY, NAV, w=0.032)
# Spine from bracket midpoint (= GBM_STACK_CY) to GBM Stack left edge
hline(sh2, BRACK1_X, GBM_STACK_CY, ENS_X - BRACK1_X, NAV, h=0.032)

# ── ENSEMBLE BOXES ─────────────────────────────────────────────────────────────

# ── GBM Stack (WINNER — green border + badge) ──────────────────────────────────
add_rect(sh2, ENS_X, GBM_STACK_Y, ENS_W, ENS_H, GRN_L, GREEN, 2.0)
add_rect(sh2, ENS_X, GBM_STACK_Y, ENS_W, 0.34, GREEN)

# WINNER badge
BADGE_W = 1.00
add_rect(sh2, ENS_R - BADGE_W - 0.05, GBM_STACK_Y + 0.05, BADGE_W, 0.24, "FFFFFF")
add_text(sh2, "BEST MODEL", ENS_R - BADGE_W - 0.05, GBM_STACK_Y + 0.05, BADGE_W, 0.24,
         font="Arial", size=7, bold=True, color_hex=GREEN,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

add_text(sh2, "GBM Stack", ENS_X+0.15, GBM_STACK_Y+0.06, ENS_W-1.20, 0.22,
         font="Georgia", size=11, bold=True, color_hex="FFFFFF")
# Big accuracy
add_text(sh2, "85.98%",
         ENS_X+0.15, GBM_STACK_Y+0.44, ENS_W-0.25, 0.54,
         font="Georgia", size=28, bold=True, color_hex=GREEN,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
add_text(sh2, "OOF accuracy", ENS_X+0.15, GBM_STACK_Y+0.98, ENS_W-0.25, 0.18,
         font="Arial", size=7.5, color_hex=GREY)
add_text(sh2,
         "Logistic regression meta-learner trained on the out-of-fold "
         "probability vectors of LightGBM, XGBoost, and CatBoost.\n"
         "Threshold calibrated to test-period approval rate: thr = 0.545.",
         ENS_X+0.15, GBM_STACK_Y+1.18, ENS_W-0.22, ENS_H-1.24,
         font="Arial", size=8, color_hex=GREY, wrap=True, line_spacing=1.3)

# ── Diverse Stack ──────────────────────────────────────────────────────────────
add_rect(sh2, ENS_X, DIV_STACK_Y, ENS_W, ENS_H, ACC_L, NAV, 1.2)
add_rect(sh2, ENS_X, DIV_STACK_Y, ENS_W, 0.30, NAV)
add_text(sh2, "Diverse Stack", ENS_X+0.15, DIV_STACK_Y+0.05, ENS_W-0.25, 0.22,
         font="Georgia", size=11, bold=True, color_hex="FFFFFF")
add_text(sh2, "≈ 85.98%",
         ENS_X+0.15, DIV_STACK_Y+0.42, ENS_W-0.25, 0.48,
         font="Georgia", size=22, bold=True, color_hex=NAV,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
add_text(sh2, "OOF accuracy", ENS_X+0.15, DIV_STACK_Y+0.90, ENS_W-0.25, 0.18,
         font="Arial", size=7.5, color_hex=GREY)
add_text(sh2,
         "Same meta-learner approach, but fed all six base learners "
         "(LGB + XGB + CB + RF + ET + LR). Marginally matched by GBM Stack — "
         "the simpler 3-model ensemble is preferred.",
         ENS_X+0.15, DIV_STACK_Y+1.10, ENS_W-0.22, ENS_H-1.16,
         font="Arial", size=8, color_hex=GREY, wrap=True, line_spacing=1.3)

# ── CONNECTOR ZONE LABEL ───────────────────────────────────────────────────────
add_text(sh2, "LR\nmeta-learner\non OOF probs",
         MODEL_R + 0.08, body_y2 + 0.10, ENS_X - MODEL_R - 0.08, 0.56,
         font="Arial", size=7, color_hex=GREY, align=PP_ALIGN.CENTER,
         wrap=True, line_spacing=1.2)


# ═══════════════════════════════════════════════════════════════════════════════
d.save(OUT)
print("Saved: esade_dsf26_methods.pptx — 2 slides")
