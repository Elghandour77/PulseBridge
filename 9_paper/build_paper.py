"""Build the PulseBridge manuscript and its companion files from manuscript.md.

    python build_paper.py            (Anaconda Python; needs the pulsebridge database and Node with docx)

Every number in the text comes from results.json, the CSV tables of analysis/, the notebook summary or a
query on the warehouse; every table is generated here from the same sources. Outputs in 9_paper/out/:
    PulseBridge_Manuscript.docx   the paper (then PDF through Word, see make_pdf)
    PulseBridge_Tables.xlsx       one sheet per table of the paper
    PulseBridge_Figures_PNG.zip   every figure of the paper, 300 dpi PNG, named by figure number
"""
import json, re, shutil, subprocess, sys, warnings, zipfile
from pathlib import Path

import pandas as pd
import pyodbc
from PIL import Image

warnings.filterwarnings("ignore")
PAPER = Path(__file__).resolve().parent
ROOT = PAPER.parent
WH = ROOT
TAB = PAPER / "tables"
OUT = PAPER / "out"
BUILD = PAPER / "build"
OUT.mkdir(exist_ok=True)
BUILD.mkdir(exist_ok=True)

cn = pyodbc.connect("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\\SQLEXPRESS;DATABASE=pulsebridge;Trusted_Connection=yes")
q = lambda s: pd.read_sql(s, cn)
R = json.loads((PAPER / "results.json").read_text(encoding="utf8"))
S = json.loads((WH / "ml_outputs" / "summary.json").read_text(encoding="utf8"))
REFS = json.loads((PAPER / "refs" / "ieee.json").read_text(encoding="utf8"))
APP_MODEL = json.loads((WH / "ml_outputs" / "app_model.json").read_text(encoding="utf8"))
SUS_FILE = PAPER / "sus" / "results" / "sus_summary.json"      # written by sus/analyze_sus.py from the real responses only
SUS = json.loads(SUS_FILE.read_text(encoding="utf8")) if SUS_FILE.exists() else None
VIS = pd.read_csv(TAB / "T_visibility_map.csv").rename(columns={"Unnamed: 0": "target"}).set_index("target")


def f0(x):
    return f"{int(round(x)):,}"


# ---------------------------------------------------------------- numbers used in the text
def numbers():
    rows = q("""SELECT s.name AS sch, SUM(p.rows) AS n FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
                JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0,1) GROUP BY s.name""").set_index("sch").n
    sc = S["screening"]
    fl = S["flag_top20_all"]
    d = S["death"]
    death = VIS.loc["died by 2019"]
    return {
        "model_people": f0(R["people_model_table"]), "women": f0(R["women"]), "men": f0(R["men"]),
        "bronze_rows": f0(rows["bronze"]), "silver_rows": f0(rows["silver"]), "gold_rows": f0(rows["gold"]),
        "codebook_lines": f0(q("SELECT COUNT(*) n FROM audit.publisher_check").n[0]),
        "silver_rules": f0(q("SELECT COUNT(*) n FROM meta.cleaning_rule").n[0]),
        "cv_seconds": f0(R["seconds_total"]), "mlp_fits": f0(R["mlp_hit_max_iter"]),
        "pca_pc1": f"{100 * R['pca_var_pc1']:.1f}", "pca_pc2": f"{100 * R['pca_var_pc2']:.1f}",
        "deaths": f0(d["deaths"]), "death_people": f0(d["people"]),
        "auc_watch": f"{death['3 + watch']:.3f}", "auc_check": f"{death['4 + check-up, no watch']:.3f}",
        "auc_both": f"{death['5 + check-up + watch']:.3f}",
        "never_told": f0(sc["never_told_people"]), "hidden_cases": f0(sc["hidden_cases"]),
        "found_model": f0(sc["found_by_model"]), "found_model_pct": f"{100 * sc['found_by_model'] / sc['hidden_cases']:.0f}",
        "found_age": f0(sc["found_oldest_first"]), "found_age_pct": f"{100 * sc['found_oldest_first'] / sc['hidden_cases']:.0f}",
        "found_random": f"{sc['found_random_expected']:.0f}",
        "flag_found": f0(fl["found"]), "flag_cases": f0(fl["cases"]), "flag_normal": f0(fl["normal_tests"]),
        "flag_precision": f"{fl['precision']:.2f}",
        "app_auc_min": f"{min(m['roc_auc'] for m in APP_MODEL.values()):.3f}", "app_auc_max": f"{max(m['roc_auc'] for m in APP_MODEL.values()):.3f}",
        **compute_numbers(), **sus_numbers(), **best_numbers(),
    }


def best_numbers():
    d = pd.read_csv(TAB / "T_model_metrics.csv")
    b = d.loc[d.groupby("target").roc_auc_mean.idxmax()].sort_values("roc_auc_mean", ascending=False)
    top, low = b.iloc[0], b.iloc[-1]
    return {"best_top": f"{top.roc_auc_mean:.3f}", "best_top_sd": f"{top.roc_auc_std:.3f}", "best_top_name": TNAME[top.target].lower(),
            "best_top_model": MNAME[top.model], "best_low": f"{low.roc_auc_mean:.3f}", "best_low_name": TNAME[low.target].lower(),
            "best_n_lr": WORD[int((b.model == "logistic").sum())], "best_n_70": WORD[int((b.roc_auc_mean >= 0.70).sum())]}


WORD = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]


def sus_numbers():
    if not SUS:
        return {}
    tasks = SUS.get("tasks", {}).values()
    tries = sum(t["n"] for t in tasks)
    alone = sum(t["n"] * t["alone_pct"] for t in tasks) / tries if tries else None
    p = SUS["t_test_vs_68"]["p"]
    return {"sus_n": f0(SUS["scored"]), "sus_mean": f"{SUS['sus_mean']:.1f}", "sus_sd": f"{SUS['sus_sd']:.1f}",
            "sus_ci_lo": f"{SUS['ci95'][0]:.1f}", "sus_ci_hi": f"{SUS['ci95'][1]:.1f}", "sus_median": f"{SUS['sus_median']:.1f}",
            "sus_above": f"{SUS['at_or_above_68_pct']:.0f}", "sus_t": f"{SUS['t_test_vs_68']['t']:.2f}",
            "sus_p": "< 0.001" if p < 0.001 else f"{p:.3f}", "sus_alpha": f"{SUS['cronbach_alpha']:.2f}",
            "sus_alone": f"{alone:.0f}" if alone is not None else "n/a"}


def compute_numbers():
    d = pd.read_csv(TAB / "T_compute.csv").set_index("model")
    out = {"train_n": f0(d.train_people.iloc[0]), "inputs": f0(d.inputs_after_indicators.iloc[0])}
    for m, k in (("LR", "lr"), ("RF", "rf"), ("XGBoost", "xgb"), ("MLP", "mlp")):
        out[f"fit_{k}"] = f"{d.loc[m, 'fit_seconds_mean']:.2f}"
        out[f"pred_{k}"] = f"{d.loc[m, 'predict_ms_per_1000']:.1f}"
        out[f"size_{k}"] = f0(d.loc[m, "size"])
    out["fit_ratio"] = f"{d.loc['MLP', 'fit_seconds_mean'] / d.loc['LR', 'fit_seconds_mean']:.0f}"
    return out


# ---------------------------------------------------------------- tables
LABEL = {"age": "Age (y)", "male": "Male sex", "bmi": "BMI (kg/m²)", "waist_cm": "Waist (cm)", "avg_steps": "Mean daily steps",
         "avg_sleep_hours": "Mean sleep (h)", "steps_sd": "SD of daily steps", "weekend_ratio": "Weekend/weekday steps",
         "min_steps": "Steps, quietest day", "kcal_eaten": "Energy intake (kcal)", "sodium_mg": "Sodium (mg)",
         "fiber_per_1000kcal": "Fiber (g/1000 kcal)", "sat_fat_pct": "Saturated fat (% kcal)", "sugar_g": "Total sugars (g)",
         "carbs_pct": "Carbohydrate (% kcal)", "protein_pct": "Protein (% kcal)", "sugar_hba1c": "HbA1c (%)",
         "cholesterol": "Total cholesterol (mg/dL)", "hdl": "HDL cholesterol (mg/dL)", "egfr": "eGFR (mL/min/1.73 m²)",
         "urine_acr": "Urine ACR (mg/g)", "hemoglobin": "Hemoglobin (g/dL)", "systolic_bp": "Systolic BP (mm Hg)",
         "diastolic_bp": "Diastolic BP (mm Hg)"}
TNAME = {"t_diabetes": "Diabetes-range HbA1c", "t_high_cholesterol": "High total cholesterol", "t_low_hdl": "Low HDL cholesterol",
         "t_high_bp": "Stage 2 blood pressure", "t_kidney_disease": "Sign of CKD", "t_anemia": "Anemia",
         "t_metabolic_syndrome": "Metabolic syndrome", "t_died": "Death by 2019"}
VNAME = {"sugar in the diabetes range": "Diabetes-range HbA1c", "high cholesterol": "High total cholesterol",
         "low HDL": "Low HDL cholesterol", "blood pressure stage 2": "Stage 2 blood pressure", "kidney disease sign": "Sign of CKD",
         "anemia": "Anemia", "metabolic syndrome": "Metabolic syndrome", "died by 2019": "Death by 2019"}
MNAME = {"logistic": "LR", "random_forest": "RF", "xgboost": "XGBoost", "neural_net": "MLP"}


def c(*keys):
    return "[@" + "; @".join(keys) + "]"


def t_related():
    h = ["Study", "Data", "Method", "Outcome", "Reported result", "Limitation for the present question"]
    r = [
        [c("yu2010"), "NHANES 1999–2004; anthropometrics, history", "SVM", "(Un)diagnosed diabetes; diabetes or prediabetes", "AUC 0.835; 0.732", "No wearable signal"],
        [c("bang2009"), "NHANES 1999–2004; age, sex, history, obesity, activity", "LR score", "Undiagnosed diabetes", "Self-assessment score", "Self-reported activity, no device"],
        [c("salem2022"), "Pima Indians Diabetes Dataset; clinical attributes", "Tuned fuzzy KNN", "Diabetes", "Accuracy 90.63 %; AUC 94.13 %", "Small benchmark; glucose is an input"],
        [c("elhasnony2022"), "Heart disease dataset; clinical attributes", "Multi-label active learning", "Heart disease", "Accuracy and F-score", "Clinical inputs; no wearable"],
        [c("avram2020"), "Smartphone PPG, 53,870 adults", "Deep neural network", "Prevalent diabetes", "AUC 0.766; 0.830 with demographics, BMI", "Gain over demographics not tested"],
        [c("ballinger2018"), "Wearable heart rate, 57,675 person-weeks", "Semi-supervised LSTM", "Diabetes; high cholesterol; high BP", "AUC 0.845; 0.744; 0.809", "Demographics not isolated"],
        [c("dunn2021"), "Consumer wearables", "RF, Lasso", "Laboratory values", "Lower error than clinic vital signs", "Continuous values, not screening"],
        [c("smirnova2020"), "NHANES 2003–2006, 50–85 y, hip accelerometer", "LR", "5-year mortality", "AUC 0.771 (activity count)", "Older adults; hip-worn device"],
        ["This study", "NHANES 2013–2014, 20–79 y, wrist; 3,088 adults", "LR, RF, XGBoost, MLP on a feature ladder", "8 check-up outcomes and death",
         "Paired ΔAUC of the wrist; screening yield", "Cross-sectional; one wear week; unweighted"],
    ]
    return h, r, [9, 22, 15, 17, 19, 18]


def t_sources():
    m = q("SELECT source, COUNT(*) AS files, SUM(CAST(row_count AS bigint)) AS rows_ FROM audit.extract_manifest GROUP BY source").set_index("source")
    def g(prefix):
        x = m[m.index.str.startswith(prefix)]
        return f"{int(x.files.sum())}", f"{int(x.rows_.sum()):,}"
    h = ["Source", "Content used", "Landing files", "Bronze rows", "Licence / access"]
    r = [[f"NHANES 2013–2014 (CDC/NCHS) {c('nhanes2013', 'johnson2014')}",
          "Demographics; 9 laboratory tests; body measures; blood pressure; 4 diagnosed-condition questions; first 24-h dietary recall; daily wear and sleep minutes of the wrist accelerometer",
          *g("CDC"), "U.S. government public data"],
         [f"PhysioNet minute-level steps, v1.0.2 {c('koffman2024')}", "Steps per minute of the same wrist device (self-supervised model), summed to steps per day",
          *g("PhysioNet"), "Open access"],
         [f"NCHS linked mortality file 2019 {c('nchs2019')}", "Vital status at 31 Dec 2019 and months of follow-up", *g("NCHS"), "Public use"],
         [f"Crowd-sourced Fitbit data {c('furberg2016')}", "Daily steps and sleep of 35 Fitbit users (kept as a separate group)", *g("Fitbit"), "CC BY 4.0"],
         ["Published guidelines (12 sources)", "66 guideline levels with units, sex and age limits, severity and source", *g("Health and diet guidelines"),
          "Cited row by row"]]
    return h, r, [24, 40, 10, 11, 15]


def t_rules():
    d = q("SELECT rule_id, layer, table_name, action, rule_text FROM meta.cleaning_rule ORDER BY layer DESC, rule_id")
    order = {"BRONZE": 0, "SILVER": 1, "GOLD": 2}
    d["o"] = d.layer.map(order)
    d = d.sort_values(["o", "rule_id"])
    return ["Rule", "Layer", "Table", "Action", "Rule text"], d[["rule_id", "layer", "table_name", "action", "rule_text"]].values.tolist(), [6, 9, 15, 9, 61]


def t_levels():
    h = ["Outcome", "Definition", "Ref."]
    r = [["Diabetes-range HbA1c", "HbA1c ≥ 6.5 %", c("ada2024")],
         ["High total cholesterol", "≥ 240 mg/dL", c("ncep2002")],
         ["Low HDL cholesterol", "< 40 mg/dL (men), < 50 mg/dL (women)", c("ncep2002")],
         ["Stage 2 blood pressure", "Systolic ≥ 140 or diastolic ≥ 90 mm Hg", c("whelton2018")],
         ["Sign of CKD", "eGFR < 60 mL/min/1.73 m² or ACR ≥ 30 mg/g", c("kdigo2013")],
         ["Anemia", "Hemoglobin < 13 g/dL (men), < 12 g/dL (women)", c("who2011")],
         ["Metabolic syndrome", "≥ 3 of 5: large waist, high triglycerides, low HDL, BP ≥ 130/85 mm Hg, fasting glucose ≥ 100 mg/dL", c("grundy2005")],
         ["Death by 2019", "Deceased in the linked mortality file", c("nchs2019")]]
    return h, r, [30, 56, 14]


def t_quality():
    g = q("""SELECT gate_id, layer, MIN(check_text) AS check_text, COUNT(*) AS n, SUM(CAST(passed AS int)) AS ok
             FROM audit.quality_gate q WHERE batch_id IN (SELECT TOP 1 batch_id FROM audit.quality_gate WHERE layer = q.layer ORDER BY checked_at DESC)
             GROUP BY gate_id, layer""")
    g["k"] = g.gate_id.str[0] + g.gate_id.str[1:].str.zfill(2)
    g = g.sort_values(["layer", "k"], ascending=[False, True])
    pub = q("SELECT COUNT(*) n, SUM(CASE WHEN matched = 1 THEN 1 ELSE 0 END) ok FROM audit.publisher_check").iloc[0]
    man = q("SELECT COUNT(*) n FROM audit.extract_manifest").n[0]
    rej = q("SELECT COUNT(*) n FROM silver.reject_log").n[0]
    r = [["Extract", "Manifest", f"Row and column count and SHA-256 digest of every original and landing file ({man} files)", "Recorded"],
         ["Bronze", "Load check", "Rows in each Bronze table equal the manifest", "21 of 21"],
         ["Bronze", "Publisher check", "Frequency counts printed in the CDC codebooks recomputed from Bronze", f"{pub.ok} of {pub.n}"]]
    text = {"S8": "Reconciliation balance = 0 for every Bronze table and check-up measure (Eq. 2)",
            "G1": "Row counts: Silver = Gold facts and dimensions; dim_person = person_summary",
            "G2": "Sums of check-up values, calories, steps and deaths: Silver = Gold"}
    for _, x in g.iterrows():
        r.append([x.layer.title(), x.gate_id, text.get(x.gate_id, x.check_text), f"{x.ok} of {x.n}"])
    r.append(["Silver", "Reject log", "Rows refused, each with its rule and reason", f"{rej} rows (death records without an exam)"])
    r.append(["Silver", "Rollback demo", "Forced failure inside the transaction leaves Silver unchanged; the audit log keeps the steps", "Passed"])
    return ["Layer", "Control", "What it verifies", "Result"], r, [10, 15, 57, 18]


def t_ladder():
    h = ["Step", "Features added", "n"]
    r = [["1", "Age, sex", "2"],
         ["2", "+ BMI, waist", "4"],
         ["3", "+ wrist: mean steps, mean sleep, SD of steps, weekend/weekday ratio, steps on the quietest day", "9"],
         ["4", "+ diet: energy, sodium, fiber density, saturated fat %, sugars, carbohydrate %, protein % (not for death)", "16"],
         ["4′", "Death only: step 2 + HbA1c, total and HDL cholesterol, eGFR, ACR, hemoglobin, systolic and diastolic BP", "12"],
         ["5′", "Death only: step 4′ + wrist", "17"]]
    return h, r, [10, 80, 10]


def t_hyper():
    h = ["Model", "Settings", "Preprocessing (fitted inside each fold)"]
    r = [["Logistic regression (LR)", "L2 penalty, C = 1, lbfgs, max_iter = 3000", "Median imputation + missingness indicator; standardization"],
         ["Random forest (RF)", "300 trees, min_samples_leaf = 10, other defaults", "Median imputation + missingness indicator"],
         ["XGBoost", "300 trees, max_depth = 3, learning rate 0.05, subsample 0.8, colsample_bytree 0.8", "Median imputation + missingness indicator"],
         ["Multilayer perceptron (MLP)", "Hidden layers (16, 8), ReLU, L2 alpha = 1.0, L-BFGS, max_iter = 400", "Median imputation + missingness indicator; standardization"],
         ["All", "Stratified 5-fold CV, seed 42; 3 × 5-fold with seeds 42–44 for the full metrics; bootstrap with 500 resamples", "No tuning; same settings at every ladder step"]]
    return h, r, [22, 45, 33]


def t_metrics():
    h = ["Metric", "Definition", "Meaning"]
    r = [["Accuracy", "(TP + TN) / (TP + TN + FP + FN)", "Share classified correctly"],
         ["Precision", "TP / (TP + FP)", "Share of flagged people who have the outcome"],
         ["Recall (sensitivity)", "TP / (TP + FN)", "Share of cases flagged"],
         ["Specificity", "TN / (TN + FP)", "Share of non-cases not flagged"],
         ["F1", "2 · Precision · Recall / (Precision + Recall)", "Harmonic mean of precision and recall"],
         ["MCC", "(TP·TN − FP·FN) / √[(TP+FP)(TP+FN)(TN+FP)(TN+FN)]", "Correlation of prediction and outcome, −1 to 1"],
         ["ROC-AUC", "Area under TPR against FPR = P(risk of a case > risk of a non-case)", "Discrimination, threshold-free"],
         ["PR-AUC (AP)", "Σₙ (Rₙ − Rₙ₋₁) Pₙ over thresholds n", "Precision–recall trade-off under imbalance"],
         ["Brier score", "(1/N) Σᵢ (p̂ᵢ − yᵢ)²", "Accuracy of the predicted risks (lower is better)"]]
    return h, r, [18, 47, 35]


def t_journey():
    """What happened to every source row on its way from Bronze to Silver (audit.vw_reconciliation), grouped by kind of data."""
    v = q("SELECT * FROM audit.vw_reconciliation")
    g = lambda m: v[m]
    groups = [("People (DEMO_H)", v.bronze_table == "cdc_people", "Adults aged 20–79 kept (P2)"),
              ("Check-up results (10 files, 15 measures; one row per value)", v.silver_table.str.startswith("silver.checkup"), "Blank = not tested (C1); out-of-range values would be rejected (C2); eGFR is then computed from creatinine (C4)"),
              ("Diagnosed-condition answers (3 files)", v.bronze_table.str.endswith("question") | v.bronze_table.str.endswith("questions"), "Coded yes / no / unknown (P4–P6)"),
              ("Wrist days (PhysioNet steps × CDC wear)", v.bronze_table == "physionet_daily_steps", "Joined on person and day (W1)"),
              ("One-day dietary recall (DR1TOT_H)", v.bronze_table == "cdc_food_day", "Unreliable or missing recalls not loaded (F1)"),
              ("Linked mortality file", v.bronze_table == "nchs_deaths", "Linked adults only (O1); no exam date rejected (O2)"),
              ("Fitbit days and nights", v.bronze_table.str.startswith("fitbit"), "Days in both exports kept once (W4, W5)"),
              ("Guideline levels", v.bronze_table == "guidelines", "Stored as data, one row per level")]
    h = ["Data", "Bronze rows", "Silver rows", "Not applicable", "Out of study", "Dupl.", "Rejected", "What happened"]
    r = []
    for name, m, what in groups:
        x = v[m][["bronze_rows", "silver_rows", "not_applicable", "out_of_study", "duplicates", "rejected", "balance"]].sum()
        assert x.balance == 0, name
        r.append([name] + [f"{int(x[k]):,}" for k in ["bronze_rows", "silver_rows", "not_applicable", "out_of_study", "duplicates", "rejected"]] + [what])
    w = q("""SELECT COUNT(DISTINCT person_id) AS people, COUNT(*) AS days, SUM(CAST(full_day AS int)) AS full_days FROM silver.watch_day WHERE person_id LIKE 'NHANES%'""").iloc[0]
    fx = len(q("SELECT person_id FROM gold.vw_ml_features"))
    r.append(["Modelling population", "", "", "", "", "", "", f"{int(w.days):,} wear days of {int(w.people):,} adults; {int(w.full_days):,} complete days (W2); "
              f"{fx:,} adults with ≥ 3 complete days (A1)"])
    return h, r, [22, 9, 9, 9, 9, 6, 8, 28]


def t_dataset():
    fx = q("SELECT * FROM gold.vw_ml_features")
    days = q("""SELECT AVG(CAST(s.full_days AS float)) m, MIN(s.full_days) lo, MAX(s.full_days) hi
                FROM gold.person_summary s JOIN gold.vw_ml_features f ON f.person_id = s.person_id""").iloc[0]
    h = ["Property", "Value"]
    r = [["Source view", "gold.vw_ml_features (one row per adult)"],
         ["Adults (20–79 y, ≥ 3 complete wear days)", f"{len(fx):,} ({(fx.male == 0).sum():,} women, {(fx.male == 1).sum():,} men)"],
         ["Age, mean (SD)", f"{fx.age.mean():.1f} ({fx.age.std():.1f}) years"],
         ["Complete wear days per adult, mean (range)", f"{days.m:.1f} ({int(days.lo)}–{int(days.hi)})"],
         ["Non-laboratory features", "16 (2 demographic, 2 body, 5 wrist, 7 dietary)"],
         ["Laboratory and examination features", "8 (used only for death, ladder steps 4′–5′)"],
         ["Outcomes", "8 binary ({{T:targets}})"],
         ["Adults with a one-day dietary record", f"{fx.kcal_eaten.notna().sum():,} ({100 * fx.kcal_eaten.notna().mean():.1f} %)"],
         ["Missing values in non-laboratory features", "0–5.7 % (weekend/weekday ratio 11.1 %)"]]
    return h, r, [50, 50]


def t_stats():
    d = pd.read_csv(TAB / "T_dataset_statistics.csv")
    h = ["Feature", "n", "Missing %", "Mean", "SD", "Median", "Min", "Max", "Skewness", "Kurtosis"]
    def fm(v):
        return f"{v:,.0f}" if abs(v) >= 1000 else (f"{v:.1f}" if abs(v) >= 10 else f"{v:.2f}")
    r = [[LABEL.get(x.feature, x.label), f"{x.n:,}", f"{x.missing_pct:.1f}", fm(x["mean"]), fm(x["std"]), fm(x["median"]), fm(x["min"]), fm(x["max"]),
          f"{x['skewness']:.2f}", f"{x['kurtosis']:.2f}"] for _, x in d.iterrows()]
    return h, r, [22, 7, 8, 9, 9, 9, 8, 9, 9, 10]


def t_targets():
    d = pd.read_csv(TAB / "T_targets.csv")
    h = ["Outcome", "n", "Pos.", "Prev. %", "Ratio", "H (bits)"]
    r = [[x.target.replace("All-cause death by 2019", "Death by 2019"), f"{x.n:,}", f"{x.positives:,}", f"{x.prevalence_pct:.1f}",
          f"{x.imbalance_ratio:.2f}", f"{x.entropy_bits:.2f}"] for _, x in d.iterrows()]
    return h, r, [36, 13, 11, 13, 13, 14]


def t_corr():
    d = pd.read_csv(TAB / "T_correlations.csv")
    tg = ["Diabetes-range HbA1c", "Metabolic syndrome", "Sign of CKD"]
    h = ["Feature"] + [f"{t.split()[0] if t != 'Sign of CKD' else 'CKD'} {m}" for t in ["Diabetes", "MetS", "Sign of CKD"] for m in ["r", "ρ", "MI"]]
    h = ["Feature", "Diab. r", "Diab. ρ", "Diab. MI", "MetS r", "MetS ρ", "MetS MI", "CKD r", "CKD ρ", "CKD MI"]
    r = []
    for f in d.feature.unique():
        row = [LABEL.get(f, f)]
        for t in tg:
            x = d[(d.feature == f) & (d.target == t)].iloc[0]
            row += [f"{x.pearson_r:.3f}", f"{x.spearman_rho:.3f}", f"{x.mutual_information:.3f}"]
        r.append(row)
    return h, r, [19] + [9] * 9


def t_hidden():
    d = pd.read_csv(TAB / "T_hidden_by_age.csv")
    h = ["Age group", "HbA1c tested", "Hidden diabetes-range HbA1c", "Cholesterol tested", "Hidden high cholesterol", "BP measured",
         "Hidden stage 2 BP", "Kidney tested", "Hidden sign of CKD"]
    r = [[x.age_group, f"{x.sugar_tested:,}", f"{x.hidden_high_sugar:,} ({x.hidden_sugar_pct:.1f} %)", f"{x.cholesterol_tested:,}",
          f"{x.hidden_high_cholesterol:,} ({x.hidden_cholesterol_pct:.1f} %)", f"{x.bp_measured:,}", f"{x.hidden_high_bp:,} ({x.hidden_bp_pct:.1f} %)",
          f"{x.kidney_tested:,}", f"{x.hidden_kidney_disease:,} ({x.hidden_kidney_pct:.1f} %)"] for _, x in d.iterrows()]
    return h, r, [10, 9, 13, 10, 13, 9, 13, 10, 13]


def t_visibility():
    cols = ["1 age, sex", "2 + body", "3 + watch", "4 + food"]
    h = ["Outcome", "1", "2", "3", "4", "Δ body", "Δ wrist"]
    r = []
    for t, x in VIS.iterrows():
        v = [x[c_] for c_ in cols]
        r.append([VNAME[t]] + ["—" if pd.isna(a) else f"{a:.3f}" for a in v] + [f"{v[1] - v[0]:+.3f}", f"{v[2] - v[1]:+.3f}"])
    return h, r, [30, 10, 10, 10, 10, 15, 15]


def t_models():
    d = pd.read_csv(TAB / "T_model_metrics.csv")
    h = ["Outcome", "LR", "RF", "XGBoost", "MLP", "Best", "PR-AUC", "Recall", "Spec.", "F1", "MCC", "Brier"]
    r = []
    for t, name in TNAME.items():
        g = d[d.target == t].set_index("model")
        b = g.roc_auc_mean.idxmax(); x = g.loc[b]
        r.append([name] + [f"{g.loc[m, 'roc_auc_mean']:.3f} ± {g.loc[m, 'roc_auc_std']:.3f}" for m in MNAME] + [MNAME[b]] +
                 [f"{x[m + '_mean']:.3f}" for m in ["pr_auc", "recall", "specificity", "f1", "mcc", "brier"]])
    return h, r, [17, 10, 10, 10, 10, 7, 6, 6, 6, 6, 6, 6]


def t_convergence():
    d = pd.read_csv(TAB / "T_mlp_convergence.csv")
    h = ["Iteration cap", "Iterations used (mean)", "Folds converged", "Training loss (mean)", "Out-of-fold ROC-AUC", "Time, 5 folds (s)"]
    r = [[f"{int(x.max_iter):,}", f"{x.iterations_used_mean:,.0f}", f"{int(x.converged_folds)} of 5", f"{x.train_loss_mean:.3f}",
          f"{x.oof_roc_auc:.3f}", f"{x.seconds_5_folds:.1f}"] for _, x in d.iterrows()]
    return h, r, [15, 18, 15, 17, 18, 17]


def t_generalization():
    d = pd.read_csv(TAB / "T_generalization.csv")
    h = ["Outcome", "Model", "Training ROC-AUC", "Held-out ROC-AUC", "Gap"]
    r = [[x.target, x.model, f"{x.train_auc:.3f}", f"{x.test_auc:.3f}", f"{x.gap:.3f}"] for _, x in d.iterrows()]
    return h, r, [30, 15, 19, 19, 17]


def t_preprocessing():
    d = pd.read_csv(TAB / "T_preprocessing.csv")
    def sg(v):
        t = f"{v:+.3f}"
        return "0.000" if t in ("+0.000", "-0.000") else t.replace("-", "−")
    def delta(x):
        return f"{sg(x.delta)} [{sg(x.delta_low)}, {sg(x.delta_high)}]"
    h = ["Outcome", "Model", "Paper protocol (95 % CI)", "Δ without indicator", "Δ without standardization", "Complete cases (n)"]
    r = []
    for (o, m), g in d.groupby(["outcome", "model"], sort=False):
        g = g.set_index("preprocessing")
        base = g.loc["Median + missing indicator (paper)"]; cc = g.loc["Complete cases only"]
        ns = g.loc["Median + indicator, no standardization"] if "Median + indicator, no standardization" in g.index else None
        r.append([o, m, f"{base.auc:.3f} ({base.auc_low:.3f}–{base.auc_high:.3f})", delta(g.loc["Median, no indicator"]),
                  delta(ns) if ns is not None else "—", f"{cc.auc:.3f} ({int(cc.n):,})"])
    return h, r, [20, 9, 18, 18, 18, 17]


def t_lrscaling():
    d = pd.read_csv(TAB / "T_lr_scaling.csv")
    h = ["Logistic regression setup", "Out-of-fold ROC-AUC", "Solver iterations per fold"]
    r = [[x.setup, f"{x.oof_roc_auc:.3f}", f"{int(x.iterations_min):,}" if x.iterations_min == x.iterations_max
          else f"{int(x.iterations_min):,}–{int(x.iterations_max):,}"] for _, x in d.iterrows()]
    return h, r, [58, 20, 22]


def t_compute():
    d = pd.read_csv(TAB / "T_compute.csv")
    h = ["Model", "Fit per fold (s)", "Scoring (ms / 1,000)", "Size"]
    unit = {"coefficients": "coef.", "tree nodes": "nodes", "weights": "weights"}
    r = [[x.model, f"{x.fit_seconds_mean:.3f} ± {x.fit_seconds_sd:.3f}", f"{x.predict_ms_per_1000:.1f}", f"{int(x['size']):,} {unit[x.size_unit]}"]
         for _, x in d.iterrows()]
    return h, r, [22, 30, 24, 24]


def t_adds():
    d = pd.read_csv(TAB / "T_watch_adds.csv")
    verdict = {"no": "not shown", "gain": "gain shown", "loss": "loss shown"}
    h = ["Outcome", "Model (best at step 3)", "AUC step 2", "AUC step 3", "ΔAUC", "95 % CI", "Verdict"]
    r = [[VNAME[x.target], MNAME[x.model], f"{x.auc_step2_body:.3f}", f"{x.auc_step3_watch:.3f}", f"{x.watch_adds:+.3f}",
          f"{x.low:+.3f} to {x.high:+.3f}", verdict[x.shown]] for _, x in d.iterrows()]
    return h, r, [25, 15, 11, 11, 10, 16, 12]


def t_death():
    x = VIS.loc["died by 2019"]
    h = ["Step", "Features", "Best ROC-AUC"]
    r = [["1", "Age, sex", f"{x['1 age, sex']:.3f}"], ["2", "+ BMI, waist", f"{x['2 + body']:.3f}"],
         ["3", "+ wrist", f"{x['3 + watch']:.3f}"], ["4′", "Step 2 + laboratory check-up (no wrist)", f"{x['4 + check-up, no watch']:.3f}"],
         ["5′", "Step 4′ + wrist", f"{x['5 + check-up + watch']:.3f}"]]
    return h, r, [12, 63, 25]


def t_compare():
    x = VIS
    dia = f"{x.loc['sugar in the diabetes range', '3 + watch']:.3f}"
    h = ["Study", "Data and model", "Glucose input", "Outcome", "Their AUC", "Ours"]
    r = [[c("hasan2020"), "Pima, weighted ensemble", "Yes", "Diabetes", "0.950", dia],
         [c("salem2022"), "Pima, tuned fuzzy KNN", "Yes", "Diabetes", "0.941", dia],
         [c("yu2010"), "NHANES 1999–2004, SVM; body, family history, hypertension", "No", "Diabetes", "0.835", dia],
         [c("avram2020"), "Smartphone PPG + demographics, BMI; DNN", "No", "Diabetes", "0.830", dia],
         [c("ballinger2018"), "Wearable heart rate; LSTM", "No", "Diabetes", "0.845", dia],
         [c("ballinger2018"), "Wearable heart rate; LSTM", "No", "High cholesterol", "0.744", f"{x.loc['high cholesterol', '3 + watch']:.3f}"],
         [c("ballinger2018"), "Wearable heart rate; LSTM", "No", "High BP (ours: stage 2)", "0.809", f"{x.loc['blood pressure stage 2', '3 + watch']:.3f}"],
         [c("smirnova2020"), "NHANES 2003–2006, 50–85 y, hip accelerometer; LR", "No", "Mortality", "0.771", f"{x.loc['died by 2019', '3 + watch']:.3f}"]]
    return h, r, [9, 37, 9, 21, 12, 12]


TABLES = {k[2:]: v for k, v in globals().items() if k.startswith("t_")}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]
WIDE = {"related", "models", "preprocessing", "system", "histograms", "boxplots", "journey"}   # span both columns
UNNUMBERED = {"Declarations", "Acknowledgment", "References"}


# ---------------------------------------------------------------- citations and inline text
order = sorted(REFS, key=lambda k: REFS[k]["n"])


def cite(keys):
    nums = sorted({REFS[k]["n"] for k in keys})
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append(f"[{nums[i]}]–[{nums[j]}]")
        else:
            out += [f"[{n}]" for n in nums[i:j + 1]]
        i = j + 1
    return ", ".join(out)


def resolve(text, N, labels):
    for k in re.findall(r"\[@([^\]]+)\]", text):
        keys = [s.strip().lstrip("@") for s in k.split(";")]
        missing = [x for x in keys if x not in REFS]
        if missing:
            raise SystemExit(f"citation not in the bibliography: {missing}")
        text = text.replace(f"[@{k}]", cite(keys))
    text = re.sub(r"\{\{N:([a-z_0-9]+)\}\}", lambda m: N[m.group(1)], text)
    text = re.sub(r"\{\{T:([a-z]+)\}\}", lambda m: f"Table {labels['T'][m.group(1)]}", text)
    text = re.sub(r"\{\{F:([a-z]+)\}\}", lambda m: f"Fig. {labels['F'][m.group(1)]}", text)
    if "{{" in text:
        raise SystemExit("unresolved directive: " + text[text.index("{{"):][:80])
    return text


def runs(text):
    """Split **bold** markup into runs."""
    out = []
    for p in re.split(r"(\*\*[^*]+\*\*|_\{[^}]+\})", text):
        if p.startswith("**"):
            out.append({"t": p[2:-2], "b": True})
        elif p.startswith("_{"):
            out.append({"t": p[2:-1], "sub": True})
        elif p:
            out.append({"t": p})
    return out


def eq_runs(text):
    out = []
    for p in re.split(r"(\^\{[^}]*\}|_\{[^}]*\}|\^[^\s×)\]]+|_[A-Za-z]+)", text):   # ^{..} and _{..} take several characters
        if not p:
            continue
        if p.startswith("^"):
            out.append({"t": p[1:].strip("{}") if p.startswith("^{") else p[1:], "sup": True, "i": False})
        elif p.startswith("_"):
            out.append({"t": p[2:-1] if p.startswith("_{") else p[1:], "sub": True})
        else:
            out.append({"t": p})
    return out


def conditional(md, flags):
    """Keep a paragraph that starts with {{IF:x}} only when flag x is set, and one with {{IFNOT:x}} only when it is not."""
    out = []
    for para in re.split(r"\n\s*\n", md.strip()):
        m = re.match(r"\s*\{\{IF(NOT)?:([a-z]+)\}\}", para)
        if m:
            if bool(flags[m.group(2)]) == bool(m.group(1)):
                continue
            para = para[m.end():]
        out.append(para)
    if not flags.get("sus"):
        print("note: no SUS results yet, the usability section prints a placeholder")
    return "\n\n".join(out)


# ---------------------------------------------------------------- parse manuscript
def build():
    md = (PAPER / "manuscript.md").read_text(encoding="utf8")
    md = conditional(md, {"sus": SUS is not None})
    N = numbers()
    tabs = re.findall(r"\{\{TAB:([a-z]+)\|", md)
    figs = re.findall(r"\{\{FIG:([a-z]+)\|", md)
    labels = {"T": {t: ROMAN[i] for i, t in enumerate(tabs)}, "F": {f: i + 1 for i, f in enumerate(figs)}}
    sec = {"h1": 0, "h2": 0}
    after_abstract = False
    meta, blocks, built_tables, fig_files = {}, [], [], []
    for para in re.split(r"\n\s*\n", md.strip()):
        para = para.strip()
        if para.startswith("% "):
            for line in para.splitlines():
                k, v = line[2:].split(":", 1)
                meta[k.strip()] = v.strip()
            meta.update(team_meta(meta))
            continue
        if para.startswith("{{FIG:"):
            fid, path, cap = re.match(r"\{\{FIG:([a-z]+)\|([^|]+)\|(.*)\}\}$", para, re.S).groups()
            src = ROOT / path
            w, h = Image.open(src).size
            n = labels["F"][fid]
            dst = BUILD / f"Fig{n:02d}_{fid}.png"
            shutil.copy(src, dst)
            fig_files.append(dst)
            blocks.append({"k": "fig", "path": str(dst), "w": w, "h": h, "n": n, "cap": runs(resolve(cap, N, labels)), "wide": fid in WIDE})
            continue
        if para.startswith("{{TAB:"):
            tid, cap = re.match(r"\{\{TAB:([a-z]+)\|(.*)\}\}$", para, re.S).groups()
            h, rows, widths = TABLES[tid]()
            rows = [[resolve(str(x), N, labels) for x in row] for row in rows]
            n = labels["T"][tid]
            capt = resolve(cap, N, labels)
            built_tables.append((n, tid, capt, h, rows))
            blocks.append({"k": "table", "n": n, "cap": runs(capt), "head": h, "rows": rows, "widths": widths, "wide": tid in WIDE})
            continue
        if para.startswith("{{EQ:"):
            body, n = re.match(r"\{\{EQ:(.*)\|(\d+)\}\}$", para, re.S).groups()
            lines = [l.strip() for l in body.split("||")]
            blocks.append({"k": "eq", "n": n, "lines": [eq_runs(l) for l in lines]})
            continue
        if para.startswith("### "):
            blocks.append({"k": "h2", "t": f"{chr(65 + sec['h2'])}. {para[4:]}"})
            sec["h2"] += 1
            continue
        if para.startswith("## "):
            title = para[3:]
            if title == "Abstract":
                after_abstract = True
                continue
            if title in UNNUMBERED:
                blocks.append({"k": "h1", "t": title})
            else:
                blocks.append({"k": "h1", "t": f"{ROMAN[sec['h1']]}. {title}"})
                sec["h1"] += 1
            sec["h2"] = 0
            continue
        if after_abstract:
            after_abstract = False
            blocks.append({"k": "abstract", "runs": runs(resolve(" ".join(para.splitlines()), N, labels))})
            continue
        if para.startswith("**Index Terms**"):
            blocks.append({"k": "keywords", "t": para.split("—", 1)[1].strip()})
            continue
        if all(l.startswith("- ") for l in para.splitlines()):
            for l in para.splitlines():
                blocks.append({"k": "bullet", "runs": runs(resolve(l[2:], N, labels))})
            continue
        blocks.append({"k": "p", "runs": runs(resolve(" ".join(para.splitlines()), N, labels))})
    refs = [f"[{REFS[k]['n']}] {REFS[k]['text']}" for k in order]
    spec = {"meta": meta, "blocks": blocks, "refs": refs}
    (BUILD / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf8")
    return spec, built_tables, fig_files, N


def write_excel(built_tables):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for n, tid, cap, h, rows in built_tables:
        ws = wb.create_sheet(f"Table {n}")
        ws.append([f"Table {n}. {cap}"])
        ws["A1"].font = Font(bold=True)
        ws.append(h)
        for cell in ws[2]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor="D9E2F3")
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for row in rows:
            vals = []
            for v in row:
                try:
                    vals.append(float(v.replace(",", "")) if re.fullmatch(r"[+−-]?[\d,]*\.?\d+", v) else v)
                except ValueError:
                    vals.append(v)
            ws.append(vals)
        for i, col in enumerate(ws.iter_cols(min_row=2), 1):
            width = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[ws.cell(2, i).column_letter].width = min(max(10, width + 2), 60)
        for row in ws.iter_rows(min_row=3):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(OUT / "PulseBridge_Tables.xlsx")


TEAM = ROOT.parent / "team" / "PulseBridge_Students.xlsx"     # outside git: personal data
TEAM_HEAD = ["No.", "First name (English)", "Last name (English)", "Full name (English)", "Student ID", "University e-mail", "Mobile number",
             "Role (Leader / Member)"]


def write_students_template():
    """Create the students file once; never overwrite it, so the names typed into it are kept."""
    if TEAM.exists():
        return
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    TEAM.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook(); ws = wb.active; ws.title = "Students"
    ws.append(["PulseBridge team: Data Mining and Data Warehousing, New Mansoura University (fill one row per student; the leader first)"])
    ws["A1"].font = Font(bold=True)
    ws.append(TEAM_HEAD)
    for c in ws[2]:
        c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="D9E2F3"); c.alignment = Alignment(wrap_text=True, vertical="top")
    for i in range(1, 7):
        ws.append([i] + [None] * 6 + ["Leader" if i == 1 else "Member"])
    for col, w in zip("ABCDEFGH", (6, 20, 20, 40, 14, 38, 18, 22)):
        ws.column_dimensions[col].width = w
    for r in range(3, 9):
        for c in (5, 7):
            ws.cell(r, c).number_format = "@"  # text: keep student IDs and the leading 0 of mobile numbers
    wb.save(TEAM)
    print(f"created the students template: {TEAM}")


def team_meta(meta):
    """Author line of the paper from the students file, once the names are filled in (placeholders such as the supervisor are kept)."""
    if not TEAM.exists():
        return {}
    from openpyxl import load_workbook
    ws = load_workbook(TEAM).active
    head = [c.value for c in ws[2]]
    rows = [dict(zip(head, r)) for r in ws.iter_rows(min_row=3, values_only=True)]
    rows = [r for r in rows if r.get("First name (English)") and r.get("Last name (English)")]
    if not rows:
        return {}
    rows.sort(key=lambda r: str(r.get("Role (Leader / Member)", "")).lower() != "leader")
    name = lambda r: r.get("Full name (English)") or f'{r["First name (English)"]} {r["Last name (English)"]}'
    keep = [a.strip() for a in meta.get("AUTHORS", "").split(",") if not a.strip().startswith("[Author")]   # the supervisor stays last
    lead = rows[0]
    return {"AUTHORS": ", ".join([f"{name(r)}¹" for r in rows] + keep),
            "CORRESPONDING": f"Corresponding author: {name(lead)}, {lead.get('University e-mail') or '[university e-mail]'}"}


def write_zip(fig_files):
    with zipfile.ZipFile(OUT / "PulseBridge_Figures_PNG.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in fig_files:
            z.write(f, f.name)


def main():
    write_students_template()
    spec, built_tables, fig_files, N = build()
    write_excel(built_tables)
    write_zip(fig_files)
    words = sum(len(" ".join(r["t"] for r in b.get("runs", [])).split()) for b in spec["blocks"])
    print(f"{len(spec['blocks'])} blocks, {len(built_tables)} tables, {len(fig_files)} figures, {len(spec['refs'])} references, ~{words:,} words of body text")
    r = subprocess.run(["node", str(PAPER / "build_docx.js"), str(BUILD / "spec.json"), str(OUT / "PulseBridge_Manuscript.docx")],
                       cwd=PAPER, capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
