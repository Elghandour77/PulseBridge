"""PulseBridge: build and run the two analysis notebooks.

    python 7_ml/build_notebooks.py            (needs the pulsebridge database and 2_sql/50_ml.sql)

  7_ml/eda.ipynb      Exploratory Data Analysis of the flattened Gold table
  7_ml/models.ipynb   the models: can the watch see the check-up? Training, evaluation, explanation; results saved to ml.*
Both are executed here; their outputs (figures, tables, html copies) go to warehouse/ml_outputs.
The code is in the notebooks themselves, so whoever opens them reads exactly what ran.
"""
import os, sys
from pathlib import Path

import nbformat
from nbconvert import HTMLExporter
from nbconvert.preprocessors import ExecutePreprocessor

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "ml_outputs"

SETUP = r'''import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pandas as pd, pyodbc
import matplotlib.pyplot as plt
pd.set_option("display.max_columns", 60); pd.set_option("display.width", 200)
OUT = Path("../ml_outputs"); OUT.mkdir(exist_ok=True)
driver = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server") if d in pyodbc.drivers()][0]
cn = pyodbc.connect(f"Driver={{{driver}}};Server=localhost\\SQLEXPRESS;Database=pulsebridge;Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no", autocommit=True)
q = lambda sql: pd.read_sql(sql, cn)
BLUE, ORANGE, GREEN, RED, GREY, AMBER = "#0A6CFF", "#F28C28", "#2E9E5B", "#D64545", "#8A8F98", "#E0B12E"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
                     "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold"})
def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / name, dpi=150, bbox_inches="tight"); plt.show()'''

# ------------------------------------------------------------------------------------------------ EDA
EDA = [
("md", r'''# PulseBridge: Exploratory Data Analysis

**The question.** A wrist watch sees your steps and sleep. Your yearly check-up sees your blood, urine, weight and blood pressure.
How much of the check-up can the watch see?

**The data.** The flattened Gold table `gold.person_summary` (one row per person) and the Gold facts and views. Every number below is
computed in this notebook from the `pulsebridge` database; nothing is typed by hand.

**The plan.** 1) who has which data, 2) what the values look like, 3) outliers, 4) guideline levels, 5) the targets the models will predict,
6) how the features relate, 7) first look at watch against check-up, 8) the week and the food, 9) leakage check before any model.'''),
("code", SETUP),
("code", r'''ps = q("SELECT * FROM gold.person_summary WHERE dataset = 'NHANES'")
fx = q("SELECT * FROM gold.vw_ml_features")
print(f"NHANES adults aged 20-79: {len(ps):,}")
print(f"with a watch week (3+ full days):  {ps.avg_steps.notna().sum():,}")
print(f"rows in the model table (gold.vw_ml_features): {len(fx):,}")
print(f"columns in the flattened Gold table: {ps.shape[1]}")'''),
("md", r'''## 1. Who has which data
Not every adult did every part of the survey. The fasting tests (fasting sugar, triglycerides, LDL) were done only for people examined in the
morning after fasting, so about half the adults have them. This decides how many people each model can learn from.'''),
("code", r'''cover = pd.Series({
    "watch week (3+ full days)": ps.avg_steps.notna().sum(), "HbA1c (sugar)": ps.sugar_hba1c.notna().sum(),
    "fasting sugar": ps.fasting_sugar.notna().sum(), "total cholesterol": ps.cholesterol.notna().sum(), "HDL": ps.hdl.notna().sum(),
    "LDL": ps.ldl.notna().sum(), "triglycerides": ps.triglycerides.notna().sum(), "eGFR (kidney)": ps.egfr.notna().sum(),
    "urine albumin": ps.urine_acr.notna().sum(), "hemoglobin": ps.hemoglobin.notna().sum(), "BMI": ps.bmi.notna().sum(),
    "waist": ps.waist_cm.notna().sum(), "blood pressure (both numbers)": ps.bp_level.notna().sum(),
    "food record (one day)": ps.kcal_eaten.notna().sum(), "death record to 2019": ps.died.notna().sum()}).sort_values()
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.barh(cover.index, cover.values, color=[ORANGE if "fasting" in i or i in ("LDL", "triglycerides") else BLUE for i in cover.index])
for i, v in enumerate(cover.values): ax.text(v + 30, i, f"{v:,}  ({100 * v / len(ps):.0f} %)", va="center", fontsize=9)
ax.set_xlim(0, len(ps) * 1.25); ax.set_title(f"How many of the {len(ps):,} adults have each part (orange = fasting group only)")
save(fig, "eda_01_coverage.png")'''),
("md", r'''## 2. What the values look like
Histograms of the main numbers. The dashed lines are the guideline limits, read from `gold.dim_level` (the same limits the warehouse uses).'''),
("code", r'''lim = q("""SELECT m.measure, l.low FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key
           WHERE l.low IS NOT NULL AND l.sex IS NULL AND l.age_from IS NULL""").groupby("measure")["low"].apply(list).to_dict()
lim["steps"] = [6000, 8000]
cols = [("avg_steps", "steps", "steps a day"), ("avg_sleep_hours", "sleep_hours", "hours of sleep"), ("bmi", "bmi", "BMI"),
        ("waist_cm", None, "waist, cm"), ("sugar_hba1c", "sugar_hba1c", "HbA1c, %"), ("cholesterol", "cholesterol", "cholesterol, mg/dL"),
        ("hdl", None, "HDL, mg/dL"), ("systolic_bp", "systolic_bp", "blood pressure top number"), ("egfr", "egfr", "eGFR"),
        ("urine_acr", "urine_acr", "urine albumin, mg/g (log)"), ("kcal_eaten", None, "calories eaten (one day)"), ("sodium_mg", "sodium", "sodium, mg")]
fig, axs = plt.subplots(3, 4, figsize=(14, 9))
for ax, (c, m, title) in zip(axs.flat, cols):
    v = ps[c].dropna().astype(float)
    if c == "urine_acr":
        ax.hist(np.log10(v), bins=40, color=BLUE, alpha=.85); [ax.axvline(np.log10(x), ls="--", c=RED) for x in lim.get(m, [])]
        ax.set_xticks([0, 1, 2, 3]); ax.set_xticklabels(["1", "10", "100", "1000"])
    else:
        ax.hist(v.clip(upper=v.quantile(.995)), bins=40, color=BLUE, alpha=.85); [ax.axvline(float(x), ls="--", c=RED) for x in lim.get(m, [])]
    ax.set_title(f"{title}  (n={len(v):,})", fontsize=10)
save(fig, "eda_02_distributions.png")'''),
("code", r'''num = ["age", "avg_steps", "avg_sleep_hours", "bmi", "waist_cm", "systolic_bp", "diastolic_bp", "sugar_hba1c", "fasting_sugar", "cholesterol",
       "hdl", "ldl", "triglycerides", "egfr", "urine_acr", "hemoglobin", "kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct"]
d = ps[num].astype(float).describe(percentiles=[.25, .5, .75]).T[["count", "mean", "min", "25%", "50%", "75%", "max"]]
d["missing %"] = 100 * (1 - d["count"] / len(ps))
d.round(1)'''),
("md", r'''## 3. Outliers
Counted with the usual rule (beyond 1.5 times the middle half, the IQR). They are **kept**: every value passed the plausible range of its measure
in Silver (rule C2, 0 rejected), and the very high ones are real illness (for example triglycerides in the thousands). Tree models are not
disturbed by them; for the logistic regression and the neural network the values are standardized.'''),
("code", r'''def iqr_out(s):
    s = s.dropna().astype(float); q1, q3 = s.quantile(.25), s.quantile(.75); w = 1.5 * (q3 - q1)
    return int(((s < q1 - w) | (s > q3 + w)).sum())
out = pd.DataFrame({"values": ps[num].notna().sum(), "outliers (IQR rule)": [iqr_out(ps[c]) for c in num]})
out["outliers %"] = (100 * out["outliers (IQR rule)"] / out["values"]).round(1)
out.sort_values("outliers %", ascending=False)'''),
("md", r'''## 4. Guideline levels
Each result already has its level in Gold (rule L1, `gold.fn_level`). Green is fine, amber borderline, orange a problem, red serious.'''),
("code", r'''lv = q("""SELECT m.measure_name, l.level, l.severity, ISNULL(l.low, -1) AS low, COUNT(*) AS n FROM gold.fact_checkup f
          JOIN gold.dim_measure m ON m.measure_key = f.measure_key JOIN gold.dim_level l ON l.level_key = f.level_key
          JOIN gold.dim_person p ON p.person_key = f.person_key WHERE p.dataset = 'NHANES'
          GROUP BY m.measure_name, l.level, l.severity, l.low""")
lv["pct"] = 100 * lv.n / lv.groupby("measure_name").n.transform("sum")
sev_col = {0: GREEN, 1: AMBER, 2: ORANGE, 3: RED}
order = lv[lv.severity >= 2].groupby("measure_name").pct.sum().reindex(lv.measure_name.unique()).fillna(0).sort_values().index
fig, ax = plt.subplots(figsize=(10, 6))
for i, m in enumerate(order):
    left = 0
    for _, r in lv[lv.measure_name == m].sort_values(["severity", "low"]).iterrows():
        ax.barh(i, r.pct, left=left, color=sev_col[r.severity], edgecolor="white")
        if r.pct > 6: ax.text(left + r.pct / 2, i, r.level.replace("_", " "), ha="center", va="center", fontsize=7, color="white")
        left += r.pct
ax.set_yticks(range(len(order))); ax.set_yticklabels(order); ax.set_xlabel("% of the adults tested"); ax.set_xlim(0, 100)
ax.set_title("Every check-up result in its guideline level")
save(fig, "eda_03_levels.png")'''),
("md", r'''## 5. The targets
What the models will try to predict, each a yes/no from a guideline. Few "yes" cases means accuracy is misleading (always saying "no" would
look good), so the models are judged with ROC-AUC and PR-AUC instead.'''),
("code", r'''T = {"t_diabetes": "sugar in the diabetes range", "t_high_cholesterol": "high cholesterol", "t_low_hdl": "low HDL (good cholesterol)",
     "t_high_bp": "blood pressure stage 2", "t_kidney_disease": "a sign of kidney disease", "t_anemia": "anemia",
     "t_metabolic_syndrome": "metabolic syndrome", "t_died": "died by the end of 2019"}
tb = pd.DataFrame({"target": list(T.values()), "people": [int(fx[c].notna().sum()) for c in T], "yes": [int(fx[c].sum()) for c in T]}, index=list(T))
tb["yes %"] = (100 * tb.yes / tb.people).round(1)
tb'''),
("md", r'''## 6. How the features relate
Spearman correlation (ranks, so outliers do not dominate) between the features and the targets.'''),
("code", r'''feat = ["age", "male", "bmi", "waist_cm", "avg_steps", "avg_sleep_hours", "steps_sd", "weekend_ratio", "min_steps",
        "kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct", "sugar_g"]
cm = fx[feat + list(T)].astype(float).corr(method="spearman")
fig, ax = plt.subplots(figsize=(11, 9))
im = ax.imshow(cm.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(cm))); ax.set_xticklabels(cm.columns, rotation=60, ha="right", fontsize=8)
ax.set_yticks(range(len(cm))); ax.set_yticklabels(cm.index, fontsize=8)
for i in range(len(cm)):
    for j in range(len(cm)):
        if abs(cm.values[i, j]) >= .3 and i != j: ax.text(j, i, f"{cm.values[i, j]:.1f}", ha="center", va="center", fontsize=6)
fig.colorbar(im, shrink=.7); ax.set_title("Spearman correlation (numbers shown when 0.3 or more)")
save(fig, "eda_04_correlation.png")
cm.loc[feat, list(T)].round(2)'''),
("md", r'''## 7. First look: the watch against every check-up result
The share of people with a problem (guideline severity 2 or 3), below and at the step target. This is the drill-across view
`gold.vw_checkup_by_steps`. A difference here is a hint, not a proof: age is mixed in (older people walk less and have more problems).'''),
("code", r'''cs = q("SELECT * FROM gold.vw_checkup_by_steps")
cs["gap"] = cs.problem_pct_below_target - cs.problem_pct_at_target
cs = cs.sort_values("gap")
fig, ax = plt.subplots(figsize=(9, 5.5))
y = np.arange(len(cs))
ax.hlines(y, cs.problem_pct_at_target, cs.problem_pct_below_target, color=GREY)
ax.scatter(cs.problem_pct_at_target, y, color=GREEN, label="at the step target", zorder=3)
ax.scatter(cs.problem_pct_below_target, y, color=ORANGE, label="below the step target", zorder=3)
ax.set_yticks(y); ax.set_yticklabels(cs.measure_name); ax.set_xlabel("% with a problem"); ax.legend(loc="lower right")
ax.set_title("Who walks less has more problems in some tests, not in all")
save(fig, "eda_05_steps_vs_checkup.png")
cs[["measure_name", "tested_below_target", "problem_pct_below_target", "tested_at_target", "problem_pct_at_target", "gap"]]'''),
("code", r'''hid = q("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all' AND age_group <> 'all ages' ORDER BY age_group")
cols = [("hidden_sugar_pct", "sugar", BLUE), ("hidden_cholesterol_pct", "cholesterol", ORANGE), ("hidden_bp_pct", "blood pressure", RED), ("hidden_kidney_pct", "kidney", GREEN)]
fig, ax = plt.subplots(figsize=(9, 4.5)); x = np.arange(len(hid)); w = .2
for k, (c, name, col) in enumerate(cols):
    ax.bar(x + (k - 1.5) * w, hid[c], w, label=name, color=col)
    for xi, v in zip(x, hid[c]): ax.text(xi + (k - 1.5) * w, v + .3, f"{v}", ha="center", fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(hid.age_group); ax.set_ylabel("% of the tested"); ax.legend()
ax.set_title("Hidden problems: the result is high and no doctor ever said so")
save(fig, "eda_06_hidden_by_age.png")
q("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all'")'''),
("md", r'''## 8. The week and the food
The watch gives more than an average: how much the steps change from day to day (`steps_sd`), weekend against weekdays (`weekend_ratio`)
and the quietest day (`min_steps`). Food is one recorded day per person: good for groups, noisy for one person.'''),
("code", r'''fig, axs = plt.subplots(1, 3, figsize=(14, 3.8))
for ax, (c, title) in zip(axs, [("steps_sd", "steps: day-to-day spread (SD)"), ("weekend_ratio", "weekend steps / weekday steps"), ("min_steps", "steps on the quietest day")]):
    v = fx[c].dropna().astype(float); ax.hist(v.clip(upper=v.quantile(.99)), bins=40, color=BLUE, alpha=.85); ax.set_title(f"{title} (n={len(v):,})", fontsize=10)
save(fig, "eda_07_week_features.png")
food = ps[ps.kcal_eaten.notna() & ps.kcal_need.notna()]
fig, ax = plt.subplots(figsize=(5.5, 5))
ax.scatter(food.kcal_need, food.kcal_eaten, s=6, alpha=.35, color=BLUE); m = max(food.kcal_need.max(), 4000); ax.plot([0, m], [0, m], c=RED, ls="--")
ax.set_xlim(1000, 4000); ax.set_ylim(0, 6000); ax.set_xlabel("calories needed (Mifflin-St Jeor x steps)"); ax.set_ylabel("calories eaten (one day)")
ax.set_title(f"Eaten against needed (n={len(food):,})")
save(fig, "eda_08_kcal.png")
q("SELECT * FROM gold.vw_diet_by_age ORDER BY age_group")'''),
("md", r'''## 9. Leakage check, before any model
A model must not see the answer. Rules for the models notebook:
* The "a doctor told me" answers are **never** features: they are close to the answer for the known cases.
* Check-up results are **not** features when a check-up result is the target. They are used only to predict death.
* Blood pressure is not a feature for any target (it is a target itself and part of the metabolic syndrome).
* Waist is one of the 5 signs of the metabolic syndrome, so the body step helps that target partly by definition; the notebook says so.
* Every score comes from people the model did not learn from (5-fold cross-validation).'''),
("code", r'''leak = pd.DataFrame({"feature group": ["age, sex", "body: BMI, waist", "watch: steps, sleep, week shape", "food: one day", "check-up results", "told_ answers"],
                     "used for check-up targets": ["yes", "yes", "yes", "yes", "no (they are the targets)", "never"],
                     "used for death": ["yes", "yes", "yes", "no", "yes (step 4-5)", "never"]})
leak'''),
("code", r'''print("Summary of the data, computed above:")
print(f"* {len(fx):,} adults have a full watch week; {int(fx.t_diabetes.notna().sum()):,} of them have an HbA1c test and {int(fx.t_died.notna().sum()):,} a death record.")
print(f"* The rarest target is {tb['yes %'].idxmin()} ({tb['yes %'].min()} % yes); the most common is {tb['yes %'].idxmax()} ({tb['yes %'].max()} % yes).")
top = cm.loc[["avg_steps", "steps_sd", "min_steps", "avg_sleep_hours"], list(T)].abs().stack().sort_values(ascending=False).head(3)
print("* Strongest watch-target correlations: " + "; ".join(f"{a} ~ {b}: {cm.loc[a, b]:.2f}" for (a, b), _ in top.items()))
print(f"* {out['outliers (IQR rule)'].sum():,} outlying values are kept (all inside the plausible ranges).")'''),
]

# ------------------------------------------------------------------------------------------------ models
MODELS = [
("md", r'''# PulseBridge: Models

**The question.** How much of the yearly check-up can a wrist watch see? And for death by 2019: does the watch add something the blood
does not?

**The ladder.** The same people, the same models, four steps. Each step adds one more thing a person can measure:

| step | what you know | features |
|---|---|---|
| 1 | nothing but yourself | age, sex |
| 2 | + a scale and a tape at home | BMI, waist |
| 3 | + the watch | average steps, sleep, day-to-day spread, weekend/weekday, quietest day |
| 4 | + one day of food | calories, salt, fiber, saturated fat, sugar, carbs and protein shares |

How much the score rises from step 2 to step 3 is how much the watch sees. For death there is a fifth step: the check-up itself.

**The models.** Logistic regression (simple, explainable), random forest, XGBoost (gradient-boosted trees) and a neural network (MLP).
Their settings are fixed, common values chosen before seeing the results (no tuning on this data), so every step of the ladder gets the same models.
**The scores.** 5-fold stratified cross-validation: every person is scored by a model that never saw them. ROC-AUC (0.5 = coin, 1 = perfect)
with a 95 % bootstrap interval, PR-AUC (better when "yes" is rare) and the Brier score (error of the risk, lower is better).'''),
("code", SETUP + r'''
import json, time
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix
from sklearn.calibration import calibration_curve
from xgboost import XGBClassifier
SEED, FOLDS = 42, 5'''),
("code", r'''fx = q("SELECT * FROM gold.vw_ml_features")
BASE = ["age", "male"]; BODY = ["bmi", "waist_cm"]; WATCH = ["avg_steps", "avg_sleep_hours", "steps_sd", "weekend_ratio", "min_steps"]
FOOD = ["kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct", "sugar_g", "carbs_pct", "protein_pct"]
CHECK = ["sugar_hba1c", "cholesterol", "hdl", "egfr", "urine_acr", "hemoglobin", "systolic_bp", "diastolic_bp"]
RUNGS = {"1 age, sex": BASE, "2 + body": BASE + BODY, "3 + watch": BASE + BODY + WATCH, "4 + food": BASE + BODY + WATCH + FOOD}
DEATH_RUNGS = {"1 age, sex": BASE, "2 + body": BASE + BODY, "3 + watch": BASE + BODY + WATCH,
               "4 + check-up, no watch": BASE + BODY + CHECK, "5 + check-up + watch": BASE + BODY + CHECK + WATCH}
T = {"t_diabetes": "sugar in the diabetes range", "t_high_cholesterol": "high cholesterol", "t_low_hdl": "low HDL",
     "t_high_bp": "blood pressure stage 2", "t_kidney_disease": "kidney disease sign", "t_anemia": "anemia",
     "t_metabolic_syndrome": "metabolic syndrome", "t_died": "died by 2019"}
fx[BASE + BODY + WATCH + FOOD + CHECK] = fx[BASE + BODY + WATCH + FOOD + CHECK].astype(float)
print(f"{len(fx):,} adults with a full watch week")

def make(name):
    imp = SimpleImputer(strategy="median", add_indicator=True)       # a missing value gets the median and a "was missing" flag
    if name == "logistic":      return make_pipeline(imp, StandardScaler(), LogisticRegression(max_iter=3000))
    if name == "random_forest": return make_pipeline(imp, RandomForestClassifier(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEED))
    if name == "xgboost":       return make_pipeline(imp, XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8,
                                                                       colsample_bytree=0.8, eval_metric="logloss", random_state=SEED, n_jobs=4))
    if name == "neural_net":    return make_pipeline(imp, StandardScaler(), MLPClassifier(hidden_layer_sizes=(16, 8), solver="lbfgs", alpha=1.0,
                                                                                          max_iter=400, random_state=SEED))    # lbfgs + strong L2: stable on small data
MODELS = ["logistic", "random_forest", "xgboost", "neural_net"]

def boot(y, p, n=500, other=None):
    """95 % bootstrap interval of the ROC-AUC (or of the AUC difference p - other, on the same people)."""
    rng, out = np.random.default_rng(SEED), []
    for _ in range(n):
        s = rng.integers(0, len(y), len(y))
        if y[s].min() == y[s].max(): continue
        a = roc_auc_score(y[s], p[s]); out.append(a - roc_auc_score(y[s], other[s]) if other is not None else a)
    return np.percentile(out, [2.5, 97.5])'''),
("md", r'''## 1. Train and score every target, step and model
Out-of-fold predictions: the data is cut in 5 parts; each part is scored by a model trained on the other 4.'''),
("code", r'''rows, OOF, t0 = [], {}, time.time()
skf = StratifiedKFold(FOLDS, shuffle=True, random_state=SEED)
for t, tname in T.items():
    d = fx[fx[t].notna()].reset_index(drop=True); y = d[t].astype(int).values
    for rung, feats in (DEATH_RUNGS if t == "t_died" else RUNGS).items():
        for m in MODELS:
            p = cross_val_predict(make(m), d[feats], y, cv=skf, method="predict_proba")[:, 1]
            lo, hi = boot(y, p)
            OOF[(t, rung, m)] = (d.person_id.values, y, p)
            rows.append({"target": t, "rung": rung, "model": m, "people": len(y), "positives": int(y.sum()), "roc_auc": roc_auc_score(y, p),
                         "roc_auc_low": lo, "roc_auc_high": hi, "pr_auc": average_precision_score(y, p), "brier": brier_score_loss(y, p)})
res = pd.DataFrame(rows)
res.to_csv(OUT / "metrics.csv", index=False)
print(f"{len(res)} models scored in {time.time() - t0:.0f} s")
res.groupby("target")[["people", "positives"]].first().assign(name=lambda x: x.index.map(T))'''),
("md", r'''## 2. The visibility map: how well each step sees each target
The best of the four models at each step (ROC-AUC). Read a row from left to right: how much each added source helps.'''),
("code", r'''best = res.loc[res.groupby(["target", "rung"]).roc_auc.idxmax()]
vm = best.pivot(index="target", columns="rung", values="roc_auc").reindex(list(T))
vm.index = [T[i] for i in vm.index]
fig, ax = plt.subplots(figsize=(11, 5))
im = ax.imshow(vm.values, cmap="Blues", vmin=.5, vmax=.95, aspect="auto")
ax.set_xticks(range(vm.shape[1])); ax.set_xticklabels(vm.columns, rotation=15); ax.set_yticks(range(len(vm))); ax.set_yticklabels(vm.index)
for i in range(vm.shape[0]):
    for j in range(vm.shape[1]):
        if not np.isnan(vm.values[i, j]): ax.text(j, i, f"{vm.values[i, j]:.2f}", ha="center", va="center", color="white" if vm.values[i, j] > .78 else "black")
fig.colorbar(im, shrink=.8, label="ROC-AUC (0.5 = coin)"); ax.set_title("What each step can see (best model, out-of-fold ROC-AUC)")
save(fig, "ml_01_visibility_map.png")
vm.round(3)'''),
("md", r'''## 3. Does the watch add anything? Step 2 against step 3, same people, same model
The difference in ROC-AUC with a paired 95 % bootstrap interval. If the interval crosses 0, the watch adds nothing we can show.'''),
("code", r'''add = []
for t in T:
    m = res[(res.target == t) & (res.rung == "3 + watch")].sort_values("roc_auc").iloc[-1].model     # the best model at step 3
    ids, y, p3 = OOF[(t, "3 + watch", m)]; _, _, p2 = OOF[(t, "2 + body", m)]
    lo, hi = boot(y, p3, other=p2)
    add.append({"target": T[t], "model": m, "auc_step2_body": roc_auc_score(y, p2), "auc_step3_watch": roc_auc_score(y, p3),
                "watch_adds": roc_auc_score(y, p3) - roc_auc_score(y, p2), "low": lo, "high": hi,
                "shown": "gain" if lo > 0 else ("loss" if hi < 0 else "no")})   # gain or loss shown with 95 % confidence, or neither
add = pd.DataFrame(add)
fig, ax = plt.subplots(figsize=(8, 4.5)); yy = np.arange(len(add))
for i, r in add.iterrows():
    ax.errorbar(r.watch_adds, i, xerr=[[r.watch_adds - r.low], [r.high - r.watch_adds]], fmt="o", capsize=3, ecolor=GREY,
                color={"gain": GREEN, "loss": RED}.get(r.shown, BLUE))
ax.axvline(0, c=RED, ls="--"); ax.set_yticks(yy); ax.set_yticklabels(add.target); ax.set_xlabel("ROC-AUC gained by adding the watch (95 % interval)")
ax.set_title("What the watch adds on top of age, sex, BMI and waist")
save(fig, "ml_02_watch_adds.png")
add.round(3)'''),
("md", r'''## 4. The four models side by side (step 4, all features)'''),
("code", r'''cmp = res[res.rung.isin(["4 + food", "5 + check-up + watch"])].pivot(index="target", columns="model", values="roc_auc").reindex(list(T))
cmp.index = [T[i] for i in cmp.index]
cmp["best"] = cmp.idxmax(axis=1)
cmp.round(3)'''),
("md", r'''## 5. Death by 2019: the watch against the blood
Step 4 uses the check-up without the watch, step 5 both. If step 5 beats step 4, the watch sees something about survival that the blood does not.'''),
("code", r'''dd = res[res.target == "t_died"].pivot(index="rung", columns="model", values="roc_auc")
m = res[(res.target == "t_died") & (res.rung == "5 + check-up + watch")].sort_values("roc_auc").iloc[-1].model
ids, y, p5 = OOF[("t_died", "5 + check-up + watch", m)]; _, _, p4 = OOF[("t_died", "4 + check-up, no watch", m)]; _, _, p3 = OOF[("t_died", "3 + watch", m)]
lo, hi = boot(y, p5, other=p4)
print(f"best model at step 5: {m}")
print(f"watch on top of the check-up: AUC {roc_auc_score(y, p4):.3f} -> {roc_auc_score(y, p5):.3f}, gain {roc_auc_score(y, p5) - roc_auc_score(y, p4):+.3f} (95 % {lo:+.3f} to {hi:+.3f})")
lo2, hi2 = boot(y, p4, other=p3)
print(f"check-up instead of the watch (step 4 vs step 3): {roc_auc_score(y, p4) - roc_auc_score(y, p3):+.3f} (95 % {lo2:+.3f} to {hi2:+.3f})")
fig, ax = plt.subplots(figsize=(8, 4))
r = res[(res.target == "t_died") & (res.model == m)].set_index("rung")
ax.barh(r.index, r.roc_auc, xerr=[r.roc_auc - r.roc_auc_low, r.roc_auc_high - r.roc_auc], color=[GREY, GREY, BLUE, ORANGE, GREEN], capsize=3)
ax.set_xlim(.5, 1); ax.invert_yaxis(); ax.set_xlabel(f"ROC-AUC ({m}), 95 % interval"); ax.set_title(f"Predicting death by 2019 ({int(y.sum())} deaths of {len(y):,})")
save(fig, "ml_03_death.png")
dd.round(3)'''),
("md", r'''## 6. Screening: who should get the sugar test first?
Among people a doctor never told they have diabetes, rank everyone by the model's risk (step 3: age, sex, body and watch, things anyone can
measure) and test the top 20 %. How many of the hidden diabetes cases are found, against testing 20 % at random or the oldest 20 %?'''),
("code", r'''m = res[(res.target == "t_diabetes") & (res.rung == "3 + watch")].sort_values("roc_auc").iloc[-1].model
ids, y, p = OOF[("t_diabetes", "3 + watch", m)]
sc = pd.DataFrame({"person_id": ids, "y": y, "risk": p}).merge(fx[["person_id", "age", "told_diabetes"]], on="person_id")
sc = sc[sc.told_diabetes == "no"].reset_index(drop=True)
hidden = int(sc.y.sum()); share = np.linspace(0, 1, 101)
def found(order): s = sc.loc[order, "y"].cumsum().values; return np.array([0] + [s[max(int(f * len(sc)) - 1, 0)] for f in share[1:]]) / hidden
f_model = found(sc.risk.sort_values(ascending=False).index); f_age = found(sc.age.sort_values(ascending=False, kind="stable").index)
k = int(.2 * len(sc))
top_model = int(sc.loc[sc.risk.sort_values(ascending=False).index[:k], "y"].sum()); top_age = int(sc.loc[sc.age.sort_values(ascending=False, kind="stable").index[:k], "y"].sum())
fig, ax = plt.subplots(figsize=(6.5, 5))
ax.plot(100 * share, 100 * share, c=GREY, ls="--", label="random"); ax.plot(100 * share, 100 * f_age, c=ORANGE, label="oldest first")
ax.plot(100 * share, 100 * f_model, c=BLUE, lw=2, label=f"PulseBridge model ({m})"); ax.axvline(20, c=RED, ls=":")
ax.set_xlabel("% of people tested"); ax.set_ylabel("% of hidden diabetes found"); ax.legend(); ax.set_title(f"Finding the {hidden} hidden cases")
save(fig, "ml_04_screening.png")
print(f"Testing the top 20 % ({k:,} people) finds: model {top_model} of {hidden} ({100 * top_model / hidden:.0f} %), "
      f"oldest first {top_age} ({100 * top_age / hidden:.0f} %), random about {0.2 * hidden:.0f} (20 %).")'''),
("code", r'''# the same ranking as a yes/no decision: flag the top 20 % by risk
thr = np.sort(p)[::-1][int(.2 * len(p))]
tn, fp, fn, tp = confusion_matrix(y, (p >= thr).astype(int)).ravel()
print(f"flag the top 20 % for a sugar test (all {len(y):,} people): found {tp} of {tp + fn} diabetes-range cases (sensitivity {tp / (tp + fn):.2f}), "
      f"{fp:,} tests came back normal, precision {tp / (tp + fp):.2f}")
pd.DataFrame([[tn, fp], [fn, tp]], index=["truly no", "truly yes"], columns=["not flagged", "flagged"])'''),
("md", r'''## 7. Can the risk be trusted? Calibration
If the model says 20 %, about 20 of 100 such people should have it.'''),
("code", r'''fig, ax = plt.subplots(figsize=(5.5, 5)); ax.plot([0, .6], [0, .6], c=GREY, ls="--")
for t, col in [("t_diabetes", BLUE), ("t_high_bp", RED), ("t_kidney_disease", GREEN)]:
    mm = res[(res.target == t) & (res.rung == "3 + watch")].sort_values("roc_auc").iloc[-1].model
    _, yy, pp = OOF[(t, "3 + watch", mm)]; fr, mp = calibration_curve(yy, pp, n_bins=8, strategy="quantile")
    ax.plot(mp, fr, "o-", c=col, label=f"{T[t]} ({mm})")
ax.set_xlabel("risk the model gave"); ax.set_ylabel("share that really had it"); ax.legend(fontsize=8); ax.set_title("Calibration, step 3")
save(fig, "ml_05_calibration.png")'''),
("md", r'''## 8. Why does the model say so? SHAP
XGBoost trained on all people (step 4) for sugar in the diabetes range. SHAP splits each prediction into the push of every feature.'''),
("code", r'''import shap
feats = RUNGS["4 + food"]; d = fx[fx.t_diabetes.notna()].reset_index(drop=True)
pipe = make("xgboost").fit(d[feats], d.t_diabetes.astype(int))
X = pd.DataFrame(pipe[0].transform(d[feats]), columns=pipe[0].get_feature_names_out(feats))
ex = shap.TreeExplainer(pipe[-1]); sv = ex(X)
imp = pd.Series(np.abs(sv.values).mean(0), index=X.columns).sort_values()
fig, ax = plt.subplots(figsize=(7, 5.5)); ax.barh(imp.index[-14:], imp.values[-14:], color=BLUE)
ax.set_xlabel("mean |SHAP| (push on the risk, log-odds)"); ax.set_title("What drives the sugar prediction")
save(fig, "ml_06_shap_global.png")
who = "NHANES-73595"
if who in set(d.person_id):
    i = int(d.index[d.person_id == who][0]); plt.figure(); shap.plots.waterfall(sv[i], max_display=10, show=False)
    plt.title(f"{who}: why this risk"); plt.tight_layout(); plt.savefig(OUT / "ml_07_shap_person.png", dpi=150, bbox_inches="tight"); plt.show()
    print(f"{who}: HbA1c {d.loc[i, 'sugar_hba1c']} %, told diabetes: {d.loc[i, 'told_diabetes']}, risk {pipe.predict_proba(d.loc[[i], feats])[0, 1]:.2f} "
          "(this model learned from everyone, this person included: an explanation, not an independent score; the out-of-fold scores are above)")'''),
("md", r'''## 9. The model the app uses
The app asks for what a person knows: age, sex, weight and height (BMI), waist, average steps and sleep. One logistic regression per target,
trained on all people; its coefficients are written to `app_model.json` so the app computes the risk on the phone, with no server.'''),
("code", r'''APP = ["age", "male", "bmi", "waist_cm", "avg_steps", "avg_sleep_hours"]
app, app_rows, app_oof = {}, [], []
for t in [k for k in T if k != "t_died"]:
    d = fx[fx[t].notna()].reset_index(drop=True); y = d[t].astype(int).values
    pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=3000))
    p = cross_val_predict(pipe, d[APP], y, cv=skf, method="predict_proba")[:, 1]
    pipe.fit(d[APP], y); imp_, sc_, lr = pipe
    app[t] = {"name": T[t], "features": APP, "median": imp_.statistics_.round(4).tolist(), "mean": sc_.mean_.round(4).tolist(),
              "scale": sc_.scale_.round(4).tolist(), "coef": lr.coef_[0].round(5).tolist(), "intercept": round(float(lr.intercept_[0]), 5),
              "roc_auc": round(roc_auc_score(y, p), 3), "people": len(y), "positives": int(y.sum())}
    app_rows.append({"target": T[t], "roc_auc": roc_auc_score(y, p), **{f: c for f, c in zip(APP, lr.coef_[0])}})
    app_oof += [(pid, t, r) for pid, r in zip(d.person_id, p)]
(OUT / "app_model.json").write_text(json.dumps(app, indent=1))
pd.DataFrame(app_rows).round(3)'''),
("md", r'''## 10. Save the run in the warehouse
`ml.run`, `ml.metric`, `ml.importance` and `ml.prediction`: the results live next to the data they came from.'''),
("code", r'''cur = cn.cursor()
cur.execute("INSERT ml.run (notebook, people, folds, seed, note) OUTPUT INSERTED.run_id VALUES (?, ?, ?, ?, ?)",
            "models.ipynb", len(fx), FOLDS, SEED, "ladder: age-sex, +body, +watch, +food (+check-up for death); 4 models; out-of-fold scores")
run_id = cur.fetchone()[0]
cur.fast_executemany = True
cur.executemany("INSERT ml.metric VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                [(run_id, r.target, r.rung, r.model, int(r.people), int(r.positives), round(r.roc_auc, 3), round(r.roc_auc_low, 3),
                  round(r.roc_auc_high, 3), round(r.pr_auc, 3), round(r.brier, 4)) for r in res.itertuples()])
imp_rows = [(run_id, "t_diabetes", "shap_xgboost", f, round(float(v), 6)) for f, v in imp.items()]
imp_rows += [(run_id, t, "logistic_app_coef", f, round(c, 6)) for t, a in app.items() for f, c in zip(a["features"], a["coef"])]
cur.executemany("INSERT ml.importance VALUES (?,?,?,?,?)", imp_rows)
cur.executemany("INSERT ml.prediction VALUES (?,?,?,?)", [(run_id, pid, t, round(float(r), 4)) for pid, t, r in app_oof])
print(f"run {run_id}: {len(res)} metrics, {len(imp_rows)} importances, {len(app_oof):,} predictions saved")
q(f"SELECT target, rung, model, roc_auc, roc_auc_low, roc_auc_high FROM ml.metric WHERE run_id = {run_id} AND rung = '3 + watch' AND model = 'xgboost'")'''),
("code", r'''# the key results as files, so the reports and the paper quote them exactly
add.to_csv(OUT / "watch_adds.csv", index=False)
cmp.to_csv(OUT / "models_compared.csv")
vm.to_csv(OUT / "visibility_map.csv")
m_d = res[(res.target == "t_died") & (res.rung == "5 + check-up + watch")].sort_values("roc_auc").iloc[-1].model
_, y_d, p4_d = OOF[("t_died", "4 + check-up, no watch", m_d)]; _, _, p5_d = OOF[("t_died", "5 + check-up + watch", m_d)]; _, _, p3_d = OOF[("t_died", "3 + watch", m_d)]
summary = {"run_id": int(run_id), "people": int(len(fx)),
           "screening": {"model": m, "tested_share": 0.2, "hidden_cases": hidden, "found_by_model": top_model, "found_oldest_first": top_age,
                         "found_random_expected": round(0.2 * hidden, 1), "never_told_people": int(len(sc))},
           "flag_top20_all": {"found": int(tp), "cases": int(tp + fn), "normal_tests": int(fp), "precision": round(tp / (tp + fp), 3)},
           "death": {"model": m_d, "auc_watch_no_checkup": round(roc_auc_score(y_d, p3_d), 3), "auc_checkup_no_watch": round(roc_auc_score(y_d, p4_d), 3),
                     "auc_checkup_and_watch": round(roc_auc_score(y_d, p5_d), 3), "deaths": int(y_d.sum()), "people": int(len(y_d))}}
(OUT / "summary.json").write_text(json.dumps(summary, indent=1))
summary'''),
("md", r'''## 11. What the models found'''),
("code", r'''print("Computed above, in plain words:")
for _, r in add.iterrows():
    print(f"* {r.target}: age+sex+body {r.auc_step2_body:.2f} -> with the watch {r.auc_step3_watch:.2f} "
          f"({ {'gain': 'the watch adds a little, shown', 'loss': 'the watch makes this model worse, shown (it learns noise from the extra features)'}.get(r.shown, 'the watch adds nothing we can show') }; change {r.watch_adds:+.3f}, 95 % {r.low:+.3f} to {r.high:+.3f})")
print(f"* Screening for hidden diabetes: the top 20 % by risk holds {100 * top_model / hidden:.0f} % of the hidden cases (oldest first: {100 * top_age / hidden:.0f} %, random: 20 %).")
print(f"* Death by 2019: check-up without the watch {roc_auc_score(y_d := OOF[('t_died', '4 + check-up, no watch', m_d := res[(res.target == 't_died') & (res.rung == '5 + check-up + watch')].sort_values('roc_auc').iloc[-1].model)][1], OOF[('t_died', '4 + check-up, no watch', m_d)][2]):.2f}, "
      f"with the watch {roc_auc_score(y_d, OOF[('t_died', '5 + check-up + watch', m_d)][2]):.2f}.")'''),
]


def run_in_process(nb):
    """Run the code cells in this Python process (IPython) and store their outputs in the notebook.
    Same result as a Jupyter kernel, without the kernel's local sockets (blocked on some machines)."""
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    InteractiveShell.clear_instance()
    shell = InteractiveShell.instance()
    shell.displayhook.write_output_prompt = lambda: None          # the last value goes into the notebook, not printed as text
    shell.displayhook.write_format_data = lambda *a, **k: None
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from IPython.core.pylabtools import select_figure_formats
    from IPython.display import display
    select_figure_formats(shell, {"png"}, dpi=110)                  # a figure is shown as a PNG, like Jupyter's inline plots

    def show(*_, **__):
        for num in plt.get_fignums():
            display(plt.figure(num))
        plt.close("all")
    plt.show = show
    count = 0
    for cell in nb.cells:
        if cell.cell_type != "code":
            continue
        count += 1
        plt._REPL_DISPLAYHOOK = plt._ReplDisplayHook.NONE           # no IPython drawing hook here, so plt.ioff() has nothing to remove
        with capture_output() as cap:
            r = shell.run_cell(cell.source, store_history=True)
        outs = []
        if cap.stdout:
            outs.append(nbformat.v4.new_output("stream", name="stdout", text=cap.stdout))
        for o in cap.outputs:
            outs.append(nbformat.v4.new_output("display_data", data=o.data, metadata=o.metadata))
        if r.result is not None:
            data, meta = shell.display_formatter.format(r.result)
            outs.append(nbformat.v4.new_output("execute_result", data=data, metadata=meta, execution_count=count))
        cell.outputs, cell.execution_count = outs, count
        if not r.success:
            raise RuntimeError(f"cell {count} failed:\n{cap.stdout[-3000:]}\n{cap.stderr[-3000:]}")
        print(f"  cell {count} done", flush=True)


def build(cells, name, kernel=False, timeout=3600):
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell(src) if kind == "md" else nbformat.v4.new_code_cell(src) for kind, src in cells]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    cwd = os.getcwd()
    os.chdir(HERE)                                                  # the notebooks write to ../ml_outputs
    try:
        if kernel:
            ExecutePreprocessor(timeout=timeout, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
        else:
            run_in_process(nb)
    finally:
        os.chdir(cwd)
    nbformat.write(nb, HERE / f"{name}.ipynb")
    html, _ = HTMLExporter().from_notebook_node(nb)
    (OUT / f"{name}.html").write_text(html, encoding="utf-8")
    print(f"ran and wrote 7_ml/{name}.ipynb and ml_outputs/{name}.html")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    kernel = "--kernel" in sys.argv                                  # default: run in this process
    if "--models-only" not in sys.argv:
        build(EDA, "eda", kernel)
    build(MODELS, "models", kernel)
