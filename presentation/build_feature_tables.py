"""
Build esade_dsf26_features.pptx
2 slides | esade_sm firm + ESADE Consulting template
Slide 1: Raw Feature Assessment (all 25 raw features)
Slide 2: Generated Features by Pillar (24 new features)
"""
import sys, pathlib
sys.path.insert(0, r"C:\Users\Jad Zoghaib\.claude\skills\consulting-deck\builders")

from _base import (load_style, blank_slide, add_rect, add_text,
                   add_title_block, add_slide_chrome, draw_slide_background,
                   PP_ALIGN, MSO_ANCHOR, Inches, Pt)
from deck import Deck
from pptx import Presentation as _Prs
from pptx.dml.color import RGBColor

FIRM     = "esade_sm"
TEMPLATE = r"C:\Users\Jad Zoghaib\.claude\skills\consulting-deck\references\templates\ESADE Consulting.pptx"
SOURCE   = "ESADE DSF 2026 · Kaggle Credit Decision Competition"
OUT      = r"C:\Users\Jad Zoghaib\OneDrive\Desktop\Lending club DSFinance\presentation\esade_dsf26_features.pptx"

style  = load_style(FIRM)
cw     = style["canvas_w"]
ch     = style["canvas_h"]
ml     = style["margin_l"]
mr     = style["margin_r"]
bw     = cw - ml - mr

# ── Color palette ──────────────────────────────────────────────────────────────
NAV     = style["primary"]        # 224BB9
DARK    = style["primary_dark"]   # 000B32
ACC_L   = style["primary_light"]  # EDEDFB
GREY    = style["gray_mid"]       # 595959
OFFWH   = style["off_white"]      # F5F5F5

C_NAV    = RGBColor(0x22, 0x4B, 0xB9)
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
C_GREY   = RGBColor(0x59, 0x59, 0x59)
C_OFF    = RGBColor(0xF5, 0xF5, 0xF5)
C_ACC    = RGBColor(0xED, 0xED, 0xFB)
C_RED_BG = RGBColor(0xFF, 0xF0, 0xEC)   # excluded rows
C_RED_TX = RGBColor(0xC5, 0x5A, 0x11)
C_GRY_BG = RGBColor(0xF0, 0xF0, 0xF0)  # admin rows
C_GRY_TX = RGBColor(0x8A, 0x8A, 0x8A)
C_GRN_BG = RGBColor(0xE8, 0xF5, 0xEE)  # section headers in slide 2 (pillar rows)
C_GRN_TX = RGBColor(0x1A, 0x73, 0x40)
C_DARK   = RGBColor(0x00, 0x0B, 0x32)

# ── Deck + template setup ──────────────────────────────────────────────────────
d = Deck(firm=FIRM, source=SOURCE, template=TEMPLATE)
_prs = _Prs(TEMPLATE)
_prs.slide_width  = Inches(style["canvas_w"])
_prs.slide_height = Inches(style["canvas_h"])
_RELS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
_lst  = _prs.slides._sldIdLst
while len(_lst) > 0:
    _el = _lst[0]; _rId = _el.get(f'{{{_RELS}}}id')
    _prs.part.drop_rel(_rId); _lst.remove(_el)
d.prs = _prs

# ── Table helper ───────────────────────────────────────────────────────────────
def styled_table(slide, x, y, w, h, headers, col_widths, rows):
    """
    rows: list of dicts with keys:
        cells  : list of str (one per column)
        bg     : RGBColor for row background  (default alternates OFF/ACC)
        tx     : RGBColor for row text        (default C_GREY)
        bold   : bool                         (default False)
        is_section: bool → NAV bg, white text, italic label
    """
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shp = slide.shapes.add_table(
        n_rows, n_cols,
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tbl = tbl_shp.table

    # column widths (scale to exact w)
    total = sum(col_widths)
    for i, cw_i in enumerate(col_widths):
        tbl.columns[i].width = Inches(w * cw_i / total)

    def _cell(cell, text, bg, fg, bold=False, sz=7.0, italic=False):
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        tf = cell.text_frame
        tf.word_wrap = True
        tf.margin_top    = Pt(2.5)
        tf.margin_bottom = Pt(2.5)
        tf.margin_left   = Pt(5)
        tf.margin_right  = Pt(3)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = text
        run.font.size   = Pt(sz)
        run.font.bold   = bold
        run.font.italic = italic
        run.font.color.rgb = fg
        run.font.name   = "Arial"

    # header row
    for j, h_txt in enumerate(headers):
        _cell(tbl.cell(0, j), h_txt, C_NAV, C_WHITE, bold=True, sz=7.5)

    # data rows
    alt = [C_OFF, C_ACC]
    alt_i = 0
    for i, row in enumerate(rows):
        if row.get("is_section"):
            bg = row.get("bg", C_NAV)
            fg = row.get("tx", C_WHITE)
            for j, txt in enumerate(row["cells"]):
                _cell(tbl.cell(i+1, j), txt, bg, fg, bold=True, sz=6.5, italic=True)
        else:
            bg = row.get("bg", alt[alt_i % 2])
            fg = row.get("tx", C_GREY)
            bd = row.get("bold", False)
            for j, txt in enumerate(row["cells"]):
                _cell(tbl.cell(i+1, j), txt, bg, fg, bold=bd, sz=7.0)
            alt_i += 1

    return tbl_shp


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Raw Feature Assessment (25 features)
# ═══════════════════════════════════════════════════════════════════════════════
slide1 = blank_slide(d.prs)
sh1    = slide1.shapes
draw_slide_background(sh1, style)
body_y = add_title_block(sh1, style,
    "All 25 raw features assessed — 4 excluded, 5 administrative, 16 kept or cleaned",
    "Color coding: red = excluded on principle  |  grey = administrative (used but not modelled)  |  white/blue = processed into model")
add_slide_chrome(sh1, style, SOURCE, d.page_counter)
d.page_counter += 1

# Legend strip
LEG_Y = body_y + 0.04
LEG_H = 0.22
leg_items = [
    ("EXCLUDED",  C_RED_BG,  C_RED_TX),
    ("ADMIN",     C_GRY_BG,  C_GRY_TX),
    ("KEPT / CLEANED / MERGED", C_ACC, C_NAV),
]
leg_x = ml
for label, bg, fg in leg_items:
    w_leg = len(label) * 0.078 + 0.24
    add_rect(sh1, leg_x, LEG_Y, w_leg, LEG_H, bg if bg != C_ACC else ACC_L, NAV if bg == C_ACC else None, 0.6)
    add_text(sh1, label, leg_x + 0.08, LEG_Y + 0.02, w_leg - 0.10, LEG_H - 0.04,
             font="Arial", size=7, bold=True, color_hex=GREY if bg == C_GRY_BG else (
                 "C55A11" if bg == C_RED_BG else NAV),
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
    leg_x += w_leg + 0.12

TBL1_Y = LEG_Y + LEG_H + 0.08
TBL1_H = style["footer_y"] - 0.32 - TBL1_Y

HEADERS1 = ["Feature", "Category", "Treatment Applied", "Output Feature(s)"]
COL_W1   = [1.45, 0.92, 6.10, 3.73]   # proportional; sum=12.20

# Category badge helper
EX  = {"bg": C_RED_BG, "tx": C_RED_TX}
ADM = {"bg": C_GRY_BG, "tx": C_GRY_TX}

ROWS1 = [
    {**ADM,  "cells": ["id",                "ADMIN",    "Dropped — row identifier only",                                                               "—"]},
    {**ADM,  "cells": ["credit_decision",   "TARGET",   "Binary prediction target: 1=Approved, 0=Rejected",                                           "—"]},
    {**EX,   "cells": ["internal_code",     "EXCLUDED", "Post-decision code; single threshold at 51 yields 99.18% accuracy. Textbook leakage trap.",   "—"]},
    {**EX,   "cells": ["external_pd_score", "EXCLUDED", "100% missing in test set — unusable at inference time regardless of training signal.",        "—"]},
    {**EX,   "cells": ["religion",          "EXCLUDED", "Protected attribute under fair-lending law. Exclusion is mandatory.",                         "—"]},
    {**EX,   "cells": ["race",              "EXCLUDED", "Protected attribute under fair-lending law. Exclusion is mandatory.",                         "—"]},
    {**ADM,  "cells": ["date",              "ADMIN",    "Two legacy formats (Mon-YYYY / ISO); parsed for age imputation and legacy_source flag.",       "legacy_source"]},
    {**ADM,  "cells": ["birth_year",        "ADMIN",    "Used only to impute missing age values; not retained as a model feature.",                    "age (imputed)"]},
    {"cells": ["ann_income",       "CLEANED", "49% of rows recorded in thousands (legacy system); rows <300 multiplied by 1,000.",      "ann_income, total_income, log_income, amount_to_income, income_per_dependent"]},
    {"cells": ["other_income",     "CLEANED", "Same unit inconsistency as ann_income; same fix applied; binary presence flag added.",   "other_income, has_other_income, total_income"]},
    {"cells": ["amount",           "KEPT",    "No quality issues; log-transformed for skew compression.",                               "amount, log_amount, amount_to_income"]},
    {"cells": ["age",              "CLEANED", "10% missing; imputed from birth_year where available; missingness flag added.",          "age, age_missing"]},
    {"cells": ["highest_ed",       "KEPT",    "Education level; kept as-is; no quality issues found.",                                 "highest_ed"]},
    {"cells": ["kids",             "KEPT",    "Kept as numeric; also used in income-per-dependent ratio.",                             "kids, income_per_dependent"]},
    {"cells": ["prev_default",     "CLEANED", "Five encodings for two states ('0','no','1','yes', NaN); unified to 0/1. NaN treated as 0 (approval rate identical to 'no default').", "prev_default"]},
    {"cells": ["cr_scores_fico",   "MERGED",  "90% missing; z-standardised (subtract mean, divide by std); primary in fallback chain.", "cr_score_z, n_credit_scores"]},
    {"cells": ["cr_scores_vantage","MERGED",  "95% missing; z-standardised on same scale; used where FICO is absent.",                 "cr_score_z, n_credit_scores"]},
    {"cells": ["cr_scores_schufa", "MERGED",  "97% missing; z-standardised; last-resort fallback if both FICO and Vantage missing.",   "cr_score_z, n_credit_scores"]},
    {"cells": ["risk_indicator_1", "MERGED",  "49% missing; identical to ri2 in all 1,007 overlapping rows; coalesced into ri12.",     "risk_ind_12, risk_ind_12_missing, risk_ind_diff, risk_mean/max/min"]},
    {"cells": ["risk_indicator_2", "MERGED",  "49% missing; perfect duplicate of ri1 in every non-null row; collapsed into ri12.",     "(merged into risk_ind_12)"]},
    {"cells": ["risk_indicator_3", "KEPT",    "0% missing; kept as-is; used in spread and aggregate features with ri12.",              "risk_ind_3, risk_ind_diff, risk_mean, risk_max, risk_min"]},
    {"cells": ["analyst_opinion",  "NLP",     "60 distinct text templates; positive/negative word counts extracted; OOF target encoding on all 60 types (smoothing=20, IV=1.28).", "op_pos, op_neg, op_sent, op_len, opinion_te"]},
    {"cells": ["status",           "KEPT",    "Employment status; categorical; no quality issues.",                                    "status"]},
    {"cells": ["job_category",     "KEPT",    "Job category; categorical; no quality issues.",                                         "job_category"]},
    {"cells": ["vip",              "KEPT",    "Binary VIP flag; monotonic constraint applied (+1 direction).",                         "vip"]},
]

styled_table(slide1, ml, TBL1_Y, bw, TBL1_H, HEADERS1, COL_W1, ROWS1)


# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Generated Features by Pillar (24 new features)
# ═══════════════════════════════════════════════════════════════════════════════
slide2 = blank_slide(d.prs)
sh2    = slide2.shapes
draw_slide_background(sh2, style)
body_y2 = add_title_block(sh2, style,
    "24 features generated from scratch — 21 in engineer(), 3 from the OOF target-encoding step",
    "Monotonic constraint direction shown where applicable  (+1 = higher value raises approval odds,  -1 = lowers them)")
add_slide_chrome(sh2, style, SOURCE, d.page_counter)
d.page_counter += 1

TBL2_Y = body_y2 + 0.10
TBL2_H = style["footer_y"] - 0.32 - TBL2_Y

HEADERS2 = ["Generated Feature", "Source Input(s)", "What it captures", "Monotonic"]
COL_W2   = [1.80, 2.50, 7.10, 0.80]

def PIL(label):
    return {"is_section": True, "bg": C_NAV, "tx": C_WHITE,
            "cells": [label, "", "", ""]}

ROWS2 = [
    PIL("PILLAR 1 — Income & Loan  (6 features)"),
    {"cells": ["total_income",        "ann_income + other_income",          "Combined income base used in all ratio and log calculations.",                              "+1"]},
    {"cells": ["has_other_income",    "other_income",                       "Binary flag: applicant has a secondary income source (other_income > 0).",                 "+1"]},
    {"cells": ["log_income",          "total_income",                       "log1p(total_income) — compresses the heavy right tail of the income distribution.",        "+1"]},
    {"cells": ["log_amount",          "amount",                             "log1p(amount) — compresses the heavy right tail of the loan amount distribution.",         ""]},
    {"cells": ["amount_to_income",    "amount / total_income",              "Loan-to-income ratio — the core affordability metric for credit decisioning.",             "-1"]},
    {"cells": ["income_per_dependent","total_income / (kids + 1)",          "Disposable income per household member; proxy for repayment capacity after dependents.",  "+1"]},

    PIL("PILLAR 2 — Demographics & Data Source  (3 features)"),
    {"cells": ["age",                 "age + birth_year",                   "Raw age kept; where missing, imputed as (application year - birth_year). 10% imputed.",    ""]},
    {"cells": ["age_missing",         "age.isna()",                         "Binary flag: 1 where age was absent and imputed from birth_year, 0 otherwise.",            ""]},
    {"cells": ["legacy_source",       "date column format",                 "1 = Mon-YYYY legacy format (12,293 rows); 0 = ISO format. Proxies the source system.",     ""]},

    PIL("PILLAR 3 — Credit & Risk Signals  (11 features, incl. 2 OOF)"),
    {"cells": ["cr_score_z",          "fico / vantage / schufa",            "Composite z-score: FICO filled by Vantage, then Schufa. Single unified credit signal.",    "+1"]},
    {"cells": ["n_credit_scores",     "all 3 bureau scores",                "Count of non-missing bureau scores per applicant (0, 1, 2, or 3). Credit history depth.", ""]},
    {"cells": ["n_missing",           "9 key columns",                      "Total missing-value count across prev_default, age, external_pd_score, all credit scores, ri1, ri2, religion.", ""]},
    {"cells": ["risk_ind_12",         "risk_indicator_1, _2",               "Coalesced: ri1 fills ri2 gaps (perfect duplicates in all overlapping rows).",              ""]},
    {"cells": ["risk_ind_12_missing", "risk_ind_12.isna()",                 "Binary flag: both ri1 and ri2 are absent for this row.",                                   ""]},
    {"cells": ["risk_ind_diff",       "risk_ind_12 - risk_ind_3",           "Spread between the two risk systems — captures divergence between indicators.",            ""]},
    {"cells": ["risk_mean",           "risk_ind_12, risk_indicator_3",      "Row-wise mean across both available risk indicators (NaN-safe).",                          ""]},
    {"cells": ["risk_max",            "risk_ind_12, risk_indicator_3",      "Row-wise maximum across both risk indicators (NaN-safe).",                                 ""]},
    {"cells": ["risk_min",            "risk_ind_12, risk_indicator_3",      "Row-wise minimum across both risk indicators (NaN-safe).",                                 ""]},
    {"cells": ["risk_ind_12_binTE",   "risk_ind_12 (10 equal-width bins)",  "OOF bin-target encoding: approval rate per decile. Captures non-linear shape of risk indicator.", "+1"]},
    {"cells": ["risk_ind_3_binTE",    "risk_indicator_3 (10 equal-width bins)", "OOF bin-target encoding: approval rate per decile of risk_indicator_3.",              "+1"]},

    PIL("PILLAR 4 — NLP & Analyst Opinion  (5 features, incl. 1 OOF)"),
    {"cells": ["op_pos",              "analyst_opinion text",               "Count of favourable words from 17-term positive lexicon (e.g. 'strong', 'stable', 'solid').", "+1"]},
    {"cells": ["op_neg",              "analyst_opinion text",               "Count of unfavourable words from 15-term negative lexicon (e.g. 'weak', 'concern', 'risk').", "-1"]},
    {"cells": ["op_sent",             "op_pos - op_neg",                    "Net sentiment score: positive minus negative word count. Single signed signal.",            "+1"]},
    {"cells": ["op_len",              "analyst_opinion text",               "Word count of the opinion string. Opinion verbosity as a feature.",                        ""]},
    {"cells": ["opinion_te",          "analyst_opinion (60 templates)",     "OOF target encoding: smoothed approval rate per template type (smoothing=20). IV=1.28. Anti-leakage: encoding uses only out-of-fold training rows.", "+1"]},
]

styled_table(slide2, ml, TBL2_Y, bw, TBL2_H, HEADERS2, COL_W2, ROWS2)


# ═══════════════════════════════════════════════════════════════════════════════
# Save
# ═══════════════════════════════════════════════════════════════════════════════
d.save(OUT)
print(f"Saved: 2 slides | {OUT}")
