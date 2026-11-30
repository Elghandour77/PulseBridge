"""PulseBridge paper kit: everything the paper writer needs, in one folder. Every number is read from the database
or from the result files the models notebook saves (ml_outputs/*.csv, summary.json); nothing is typed by hand.

    python 4_deliver/paper_kit.py [--zip]

Writes PulseBridge/PAPER_KIT: a guide in Arabic; summary, methods, results and limitations in English (ready to become
paper sections); tables (CSV); figures (PNG); references; an outline; the main reports.
"""
import argparse, csv, json, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
PROJECT = WAREHOUSE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
from render import DB   # noqa: E402

OUT = PROJECT / "PAPER_KIT"
MLO = WAREHOUSE / "ml_outputs"
TARGET = {"t_diabetes": "Sugar in the diabetes range (HbA1c >= 6.5 %)", "t_high_cholesterol": "High total cholesterol (>= 240 mg/dL)",
          "t_low_hdl": "Low HDL (< 40 men, < 50 women)", "t_high_bp": "Blood pressure stage 2 (>= 140/90)",
          "t_kidney_disease": "Kidney disease sign (eGFR < 60 or urine ACR >= 30)", "t_anemia": "Anemia (Hb < 13 men, < 12 women)",
          "t_metabolic_syndrome": "Metabolic syndrome (3 of 5 signs)", "t_died": "Death by 31 Dec 2019"}


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        if rows:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def md(rows, cols=None):
    cols = cols or list(rows[0].keys())
    f = lambda v: "" if v is None else (f"{v:,}" if isinstance(v, int) else str(v))
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(f(r.get(c)) for c in cols) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", action="store_true")
    a = ap.parse_args()
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")
    if OUT.exists():
        shutil.rmtree(OUT)
    for sub in ("tables", "figures", "reports"):
        (OUT / sub).mkdir(parents=True)

    # ------------------------------------------------------------------ numbers
    q = db.one("""SELECT (SELECT COUNT(*) FROM bronze.cdc_people) AS nhanes_all, (SELECT COUNT(*) FROM silver.person WHERE dataset = 'NHANES') AS adults,
        (SELECT COUNT(*) FROM silver.person WHERE dataset = 'FITBIT') AS fitbit_users, (SELECT COUNT(*) FROM silver.checkup) AS checkup,
        (SELECT COUNT(DISTINCT measure) FROM silver.checkup) AS measures, (SELECT COUNT(*) FROM silver.food_day) AS food,
        (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%') AS nhanes_days, (SELECT SUM(CAST(full_day AS INT)) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%') AS full_days,
        (SELECT COUNT(*) FROM gold.person_summary WHERE dataset = 'NHANES' AND avg_steps IS NOT NULL) AS with_watch, (SELECT COUNT(*) FROM gold.vw_ml_features) AS model_people,
        (SELECT COUNT(*) FROM silver.outcome) AS linked, (SELECT SUM(CAST(died AS INT)) FROM silver.outcome) AS deaths,
        (SELECT CAST(AVG(months_followed / 12.0) AS DECIMAL(4,1)) FROM silver.outcome) AS mean_years, (SELECT COUNT(*) FROM silver.reject_log) AS rejected,
        (SELECT SUM(row_count) FROM audit.extract_manifest) AS raw_rows, (SELECT COUNT(*) FROM meta.landing_file) AS files,
        (SELECT COUNT(*) FROM silver.guideline) AS levels, (SELECT COUNT(*) FROM meta.cleaning_rule) AS rules,
        (SELECT COUNT(*) FROM audit.vw_dictionary) AS columns""")
    pub = db.one("SELECT COUNT(*) AS n, SUM(CAST(matched AS INT)) AS ok FROM audit.publisher_check WHERE batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'BRONZE' ORDER BY load_id DESC)")
    gates = db.one("""SELECT COUNT(*) AS n, SUM(CAST(passed AS INT)) AS ok FROM audit.quality_gate
                      WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC)""")
    hid = db.rows("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all' ORDER BY CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group")
    tot = hid[-1]
    chk = db.rows("SELECT measure_name, measured_by, tested_below_target, problem_pct_below_target, tested_at_target, problem_pct_at_target FROM gold.vw_checkup_by_steps ORDER BY measured_by, measure_name")
    diet = db.rows("SELECT * FROM gold.vw_diet_by_age ORDER BY age_group")
    S = json.loads((MLO / "summary.json").read_text())
    add = read_csv(MLO / "watch_adds.csv")
    vm = read_csv(MLO / "visibility_map.csv")
    cmp = read_csv(MLO / "models_compared.csv")
    run = S["run_id"]
    metrics = db.rows("SELECT target, rung, model, people, positives, roc_auc, roc_auc_low, roc_auc_high, pr_auc, brier FROM ml.metric WHERE run_id = ? ORDER BY target, rung, model", run)
    r3 = lambda v: f"{float(v):.3f}"
    sc = S["screening"]; de = S["death"]

    # ------------------------------------------------------------------ tables
    flow = [{"step": 1, "group": "NHANES 2013-2014 participants", "people": q["nhanes_all"]},
            {"step": 2, "group": "Adults aged 20-79 (the study)", "people": q["adults"]},
            {"step": 3, "group": "with 3 or more full watch days", "people": q["with_watch"]},
            {"step": 4, "group": "in the model table (3+ full days, week-shape features)", "people": q["model_people"]},
            {"step": 5, "group": "linked to the death records (all adults)", "people": q["linked"]},
            {"step": 6, "group": "deaths by 31 Dec 2019 (all linked adults)", "people": q["deaths"]},
            {"step": 7, "group": "with a reliable one-day food record", "people": q["food"]},
            {"step": 8, "group": "Fitbit users (separate group)", "people": q["fitbit_users"]}]
    add_rows = [{"target": r["target"], "model": r["model"], "auc_age_sex_body": r3(r["auc_step2_body"]), "auc_plus_watch": r3(r["auc_step3_watch"]),
                 "gain": r3(r["watch_adds"]), "gain_95_low": r3(r["low"]), "gain_95_high": r3(r["high"]), "gain_shown": r["shown"]} for r in add]
    tables = {"T1_data_sources": db.rows("SELECT source_id AS source, source_name, publisher, link, license, what_we_use FROM meta.source"),
              "T2_study_flow": flow, "T3_hidden_problems_by_age": hid, "T4_checkup_by_steps": chk,
              "T5_visibility_map_best_auc": vm, "T6_what_the_watch_adds": add_rows, "T7_models_compared": cmp,
              "T8_diet_by_age": diet, "T9_guideline_levels": db.rows("SELECT measure, level, severity, sex, low, high, unit, age_from, age_to, factor, meaning, source FROM silver.guideline ORDER BY guideline_id"),
              "S1_rules": db.rows("SELECT rule_id, layer, table_name, rule_text, action FROM meta.cleaning_rule ORDER BY layer, rule_id"),
              "S2_reconciliation": db.rows("SELECT bronze_table, silver_table, bronze_rows, silver_rows, not_applicable, out_of_study, duplicates, rejected, balance FROM audit.vw_reconciliation ORDER BY ord"),
              "S3_quality_gates": db.rows("SELECT layer, gate_id, check_text, expected, actual, IIF(passed = 1, 'PASS', 'FAIL') AS result FROM audit.quality_gate WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC) ORDER BY gate_row"),
              "S4_data_dictionary": db.rows("SELECT layer, table_name, column_name, data_type, meaning FROM audit.vw_dictionary ORDER BY layer_order, table_name, column_id"),
              "S5_all_model_scores": metrics}
    for name, rows in tables.items():
        write_csv(OUT / "tables" / f"{name}.csv", rows)

    # ------------------------------------------------------------------ figures
    figs = {"diagrams/01_proposed_system.png": "F1_proposed_system.png", "diagrams/02_star_schema.png": "F2_star_schema.png",
            "diagrams/03_ml_ladder.png": "F3_ml_ladder.png", "ml_outputs/eda_06_hidden_by_age.png": "F4_hidden_by_age.png",
            "ml_outputs/eda_05_steps_vs_checkup.png": "F5_steps_vs_checkup.png", "ml_outputs/ml_01_visibility_map.png": "F6_visibility_map.png",
            "ml_outputs/ml_02_watch_adds.png": "F7_what_the_watch_adds.png", "ml_outputs/ml_04_screening.png": "F8_screening.png",
            "ml_outputs/ml_03_death.png": "F9_death.png", "ml_outputs/ml_06_shap_global.png": "S_F1_shap.png", "ml_outputs/ml_05_calibration.png": "S_F2_calibration.png",
            "ml_outputs/eda_01_coverage.png": "S_F3_coverage.png", "ml_outputs/eda_03_levels.png": "S_F4_levels.png"}
    for src, dst in figs.items():
        if (WAREHOUSE / src).exists():
            shutil.copy2(WAREHOUSE / src, OUT / "figures" / dst)
    for f in ("gold_report.html", "lineage.html", "data_journey.html", "eda_report.html"):
        shutil.copy2(WAREHOUSE / "reports" / f, OUT / "reports" / f)
    for f in ("eda.html", "models.html"):
        shutil.copy2(MLO / f, OUT / "reports" / f)

    # ------------------------------------------------------------------ text
    dia = next(r for r in add if r["target"].startswith("sugar"))
    best_gain = max(add, key=lambda r: float(r["watch_adds"]))
    shown = [r["target"] for r in add if r["shown"] == "gain"]
    worse = [r["target"] for r in add if r["shown"] == "loss"]
    verdict = ("did not improve the prediction of any outcome that we could show" if not shown
               else f"improved the prediction with 95 % confidence only for {', '.join(shown)}") \
        + (f"; for {', '.join(worse)} it made the best model worse (the extra features added noise)" if worse else "")
    conclusion = ("In this sample the wrist did not see the blood beyond what age and two body measures already show; a check-up remains necessary."
                  if not shown else f"In this sample the watch added little beyond age and two body measures (shown only for {', '.join(shown)}); a check-up remains necessary.")
    summary = f"""# PulseBridge: summary and abstract draft

## Working title
Can a wrist watch see the yearly check-up? Linking accelerometer steps, a full clinical check-up, diet and mortality in NHANES 2013-2014 through a
medallion data warehouse

## Abstract (draft, every number from the warehouse)
**Background.** Wearables measure activity every day, but blood problems such as diabetes, kidney disease or high cholesterol need a laboratory test,
and many people with abnormal results have never been told.
**Methods.** We built a Bronze-Silver-Gold data warehouse (SQL Server) that links five public sources by the CDC person number: NHANES 2013-2014
(a check-up of {q['measures']} measures, four doctor-told questions and a 24-hour food record), PhysioNet minute-level steps from the NHANES wrist
accelerometer, the NCHS Linked Mortality File (to 31 December 2019), {q['fitbit_users']} real Fitbit users (Zenodo 53894) and {q['levels']} published guideline
levels. Every row was reconciled from source to Gold and {gates['ok']} of {gates['n']} quality gates passed. Among {q['model_people']:,} adults with a full watch
week, we predicted eight outcomes with a ladder of feature sets (age and sex; + BMI and waist; + watch; + one day of food; for death, + the check-up)
using logistic regression, random forest, XGBoost and a neural network, scored with 5-fold cross-validation and 95 % bootstrap intervals.
**Results.** {tot['hidden_high_sugar']} of {tot['sugar_tested']:,} adults tested had diabetes-range HbA1c without ever being told, {tot['hidden_high_bp']} of
{tot['bp_measured']:,} had stage 2 blood pressure without being told, and {tot['hidden_kidney_disease']} of {tot['kidney_tested']:,} had a sign of kidney disease
without being told. Once age, sex, BMI and waist were known, adding the watch {verdict}
(for diabetes-range sugar, ROC-AUC {r3(dia['auc_step2_body'])} without and {r3(dia['auc_step3_watch'])} with the watch; largest gain
{float(best_gain['watch_adds']):+.3f} for {best_gain['target']}). Ranking adults never told they have diabetes by the model risk and testing the top 20 %
found {sc['found_by_model']} of {sc['hidden_cases']} hidden cases, against {sc['found_oldest_first']} when testing the oldest 20 % and about
{sc['found_random_expected']} at random. For death by 2019, the check-up without the watch reached ROC-AUC {de['auc_checkup_no_watch']} and the watch without
the check-up {de['auc_watch_no_checkup']}.
**Conclusions.** {conclusion}
A warehouse that keeps lineage, rules and model results together makes this kind of claim checkable.

## Key numbers
{md(flow, ['step', 'group', 'people'])}
"""
    methods = f"""# Methods (draft)

## Data sources
Five public sources (Table T1): CDC NHANES 2013-2014 (demographics, laboratory, examination, questionnaire and dietary files), PhysioNet minute-level
step counts for NHANES 2011-2014 (v1.0.2), the NCHS 2019 public-use Linked Mortality File, crowd-sourced Fitbit exports (Zenodo 53894, CC BY 4.0) and
published guidelines entered as data with a source on every row. {q['files']} files, {q['raw_rows']:,} raw rows.

## Study population
NHANES adults aged 20-79 ({q['adults']:,}). A full watch day is day 2-8 of wear, worn at least 1,368 minutes with at least 600 awake and at most 10
quality flags; averages need 3 or more full days ({q['with_watch']:,} adults). The model table holds {q['model_people']:,} adults (Table T2).

## The warehouse
* **Extract** keeps only the columns used and never changes a value; minute steps are summed into daily steps.
* **Bronze** ({q['files']} text tables) is checked against the extract manifest and {pub['n']} counts printed in the CDC codebooks ({pub['ok']} matched).
* **Silver** loads person, checkup (one row per person and measure), food_day, watch_day, outcome and guideline in one transaction.
  The cleaning rules are written in plain words ({q['rules']} rules in all layers, Table S1). Every Bronze row is reconciled: loaded, not applicable,
  out of study, duplicate or rejected with a reason; the balance is 0 for every file and measure (Table S2). Blood pressure is the mean of the
  readings taken. eGFR uses the CKD-EPI 2021 equation.
* **Gold** is a Kimball star schema with four facts (check-up, food day, watch day, outcome) and five dimensions, plus a flat table with one row per person.
  A semantic layer defines every business term once: the function gold.fn_level places a value in its guideline level by sex and age; rules derive
  blood pressure level, kidney disease (KDIGO), metabolic syndrome (AHA/NHLBI 2005, measured signs only), hidden problems (top guideline level and a
  doctor never said so) and calorie need (Mifflin-St Jeor with an activity factor from steps). {gates['ok']} of {gates['n']} quality gates passed, each
  business rule recomputed a second way (Table S3). Every one of {q['columns']} columns is described in the database (Table S4); lineage runs from
  each original file to each Gold column.

## Machine learning
* **Targets:** {", ".join(TARGET.values())}.
* **Feature ladder:** (1) age, sex; (2) + BMI, waist; (3) + the watch: average steps, sleep, day-to-day standard deviation of steps,
  weekend/weekday ratio, steps on the quietest day; (4) + one day of food: calories, sodium, fiber per 1,000 kcal, saturated fat share, sugar,
  carbohydrate and protein shares. For death: (4) check-up without the watch, (5) check-up and watch.
* **Excluded features:** the doctor-told answers and the check-up results are never features for check-up targets.
* **Models:** logistic regression, random forest (300 trees), XGBoost (300 trees, depth 3) and a neural network (MLP 16-8, L-BFGS, L2 penalty).
  Missing values are set to the median with a missing flag, inside each fold.
* **Evaluation:** stratified 5-fold cross-validation (seed 42), out-of-fold ROC-AUC with a 95 % bootstrap interval (500 resamples), PR-AUC and Brier score.
* **What the watch adds:** paired bootstrap of the AUC difference between step 2 and step 3 (same people, same model).
* **Screening:** among adults never told they have diabetes, capture of hidden cases in the top 20 % by risk.
* **Explanation:** SHAP values (XGBoost), plus calibration.
* **Storage:** every run is stored in the warehouse (ml.run, ml.metric, ml.importance, ml.prediction).

## Software
SQL Server 2022 Express, Python (pandas, scikit-learn, XGBoost, SHAP, matplotlib). One command rebuilds everything from the raw files: run_all.bat fresh.
"""
    results = f"""# Results (draft)

## 1. Hidden problems (Table T3, Figure F4)
{md(hid, ['age_group', 'sugar_tested', 'hidden_high_sugar', 'hidden_sugar_pct', 'cholesterol_tested', 'hidden_high_cholesterol', 'hidden_cholesterol_pct', 'bp_measured', 'hidden_high_bp', 'hidden_bp_pct', 'kidney_tested', 'hidden_kidney_disease', 'hidden_kidney_pct'])}

## 2. The check-up below and at the step target, unadjusted (Table T4, Figure F5)
{md(chk)}

## 3. What each step of the ladder can see (best model, ROC-AUC; Table T5, Figure F6)
{md(vm)}

## 4. What the watch adds on top of age, sex, BMI and waist (paired bootstrap; Table T6, Figure F7)
{md(add_rows)}

Targets where the gain is above 0 with 95 % confidence: {", ".join(shown) if shown else "none"}.
Targets where the watch made the model worse with 95 % confidence: {", ".join(worse) if worse else "none"}.

## 5. The four models on all features (ROC-AUC; Table T7)
{md(cmp)}

## 6. Screening for hidden diabetes (Figure F8)
Among {sc['never_told_people']:,} adults never told they have diabetes, {sc['hidden_cases']} had diabetes-range HbA1c. Testing the top 20 % by the
{sc['model']} risk (age, sex, BMI, waist and the watch) found {sc['found_by_model']}; testing the oldest 20 % found {sc['found_oldest_first']};
testing 20 % at random would find about {sc['found_random_expected']}. Flagging the top 20 % of all adults found {S['flag_top20_all']['found']} of
{S['flag_top20_all']['cases']} diabetes-range cases, with {S['flag_top20_all']['normal_tests']:,} normal tests (precision {S['flag_top20_all']['precision']}).

## 7. Death by 2019 (Figure F9)
{de['deaths']} deaths among {de['people']:,} adults ({de['model']}): age, sex, body and the watch ROC-AUC {de['auc_watch_no_checkup']};
age, sex, body and the check-up {de['auc_checkup_no_watch']}; both {de['auc_checkup_and_watch']}.

## 8. Diet against the Dietary Guidelines, one recorded day (Table T8)
{md(diet)}
"""
    limits = """# Limitations (draft)

* Cross-sectional check-up: the watch week and the tests were done at the same time; nothing here is causal.
* Every test was done once; kidney disease and high blood pressure are diagnosed after repeated tests, so we speak of "a sign of".
* Unweighted sample: the numbers describe the study sample, not the US population (NHANES survey weights were not used).
* Fasting tests (fasting sugar, triglycerides, LDL) exist only for the morning group, about half the adults.
* Metabolic syndrome counts measured signs only; treated people are not counted as having the sign.
* One recorded day of food is noisy for one person; it is used for groups and as a model feature only.
* NHANES steps come from a research wrist accelerometer (stepcount method on PhysioNet); Fitbit users are a separate, small group without age or tests.
* Deaths to 2019 are few (Table T2); death models have wide intervals.
* The app ranks tests from a logistic regression on age, sex, BMI, waist, steps and sleep; it is a study tool, not a diagnosis.
"""
    refs = """# References

1. Centers for Disease Control and Prevention, National Center for Health Statistics. National Health and Nutrition Examination Survey 2013-2014. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013
2. Koffman L, Crainiceanu C, Muschelli J. Minute-level step count for NHANES 2011-2014 (version 1.0.2). PhysioNet. doi:10.13026/d7sw-f662
3. National Center for Health Statistics. The Linkage of National Center for Health Statistics Survey Data to the National Death Index: 2019 Linked Mortality File, public-use. https://www.cdc.gov/nchs/data-linkage/mortality-public.htm
4. Furberg R, Brinton J, Keating M, Ortiz A. Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016. Zenodo, 2016. https://zenodo.org/records/53894
5. American Diabetes Association. Standards of Care in Diabetes 2024, section 2: Diagnosis and Classification. Diabetes Care 2024;47(Suppl 1).
6. National Cholesterol Education Program. Third Report of the Expert Panel on Detection, Evaluation, and Treatment of High Blood Cholesterol in Adults (ATP III). NHLBI, 2002.
7. Grundy SM, et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752.
8. KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150.
9. Inker LA, et al. New creatinine- and cystatin C-based equations to estimate GFR without race. N Engl J Med 2021;385:1737-1749.
10. World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011.
11. World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000.
12. Whelton PK, et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115.
13. Paluch AE, et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228.
14. Saint-Maurice PF, et al. Association of daily step count and step intensity with mortality among US adults. JAMA 2020;323(12):1151-1160.
15. Watson NF, et al. Recommended amount of sleep for a healthy adult: AASM and Sleep Research Society consensus statement. Sleep 2015;38(6):843-844.
16. Tudor-Locke C, Bassett DR. How many steps/day are enough? Preliminary pedometer indices for public health. Sports Med 2004;34(1):1-8.
17. Mifflin MD, et al. A new predictive equation for resting energy expenditure in healthy individuals. Am J Clin Nutr 1990;51:241-247.
18. NHLBI. Clinical Guidelines on the Identification, Evaluation, and Treatment of Overweight and Obesity in Adults. NIH Publication 98-4083, 1998.
19. U.S. Department of Agriculture, U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020.
20. Kimball R, Ross M. The Data Warehouse Toolkit, 3rd edition. Wiley, 2013.
21. Pedregosa F, et al. Scikit-learn: machine learning in Python. J Mach Learn Res 2011;12:2825-2830.
22. Chen T, Guestrin C. XGBoost: a scalable tree boosting system. Proc. KDD 2016:785-794.
23. Lundberg SM, Lee SI. A unified approach to interpreting model predictions. NeurIPS 2017.
"""
    outline = """# Suggested outline

1. Introduction: wearables are everywhere; check-ups find hidden disease; can one replace the other? (refs 13, 14)
2. Data: the five sources (T1), the study flow (T2)
3. Methods: the warehouse (F1, F2, S1-S4), the guideline levels (T9), the models and the ladder (F3)
4. Results: hidden problems (T3, F4); first look (T4, F5); the visibility map (T5, F6); what the watch adds (T6, F7);
   the models compared (T7); screening (F8); death (F9); diet (T8)
5. Discussion: the wrist does not see the blood beyond age and body; where the watch still helps (screening order, activity, calories);
   why the warehouse matters (lineage, rules, results stored together)
6. Limitations (04_Limitations_EN.md)
7. Conclusion
Supplement: S1 rules, S2 reconciliation, S3 quality gates, S4 dictionary, S5 every model score, SHAP and calibration figures
"""
    start = f"""# ابدأ هنا

ده كل اللي محتاجه عشان تكتب البحث. كل رقم هنا جاي من قاعدة البيانات أو من نتايج الموديلات اللي اتحفظت، ومفيش رقم مكتوب بالإيد.

## الفكرة في جملة
الساعة بتشوف الخطوات والنوم كل يوم، والكشف السنوي بيشوف الدم والبول والوزن والضغط. سألنا: الساعة تقدر تشوف قد إيه من الكشف؟

## أهم النتايج
* {tot['hidden_high_sugar']} من {tot['sugar_tested']:,} عندهم سكر في نطاق السكري ومحدش قالهم، و{tot['hidden_kidney_disease']} من {tot['kidney_tested']:,} عندهم علامة مرض كلى ومحدش قالهم.
* {"بعد ما نعرف السن والجنس والـ BMI والوسط، الساعة مازودتش التنبؤ بأي هدف من التمانية بشكل نقدر نثبته (الجدول T6)." if not shown else "بعد ما نعرف السن والجنس والـ BMI والوسط، الساعة زودت التنبؤ بشكل مثبت بس في: " + "، ".join(shown) + " (الجدول T6)."}
* لو حللنا لأعلى 20% في الخطر بس، هنلاقي {sc['found_by_model']} من {sc['hidden_cases']} حالة سكر مخفية، قصاد {sc['found_oldest_first']} لو اخترنا الأكبر سنًا.

## الملفات بالترتيب
1. `01_Summary_and_Abstract_EN.md`: العنوان والـ abstract والأرقام الأساسية.
2. `02_Methods_EN.md`: الطريقة (المصادر، والـ warehouse، والموديلات).
3. `03_Results_EN.md`: النتايج بجداولها.
4. `04_Limitations_EN.md`: القيود.
5. `05_References.md`: المراجع.
6. `06_Paper_Outline.md`: ترتيب البحث، وفين كل جدول وشكل.
* `tables/`: كل الجداول CSV (T = في البحث، S = ملحق).
* `figures/`: كل الأشكال PNG.
* `reports/`: تقرير Gold، والـ lineage، ورحلة البيانات، والـ notebooks (EDA والموديلات).

## ملاحظات مهمة
* الأرقام بتوصف العينة، مش كل سكان أمريكا (مااستخدمناش أوزان المسح).
* مفيش أي علاقة سببية هنا: الساعة والتحاليل اتعملوا في نفس الوقت.
* اكتب "علامة على مرض كلى"، مش "مرض كلى"، لأن التحليل اتعمل مرة واحدة.
"""
    for name, text in (("00_ابدأ_هنا.md", start), ("01_Summary_and_Abstract_EN.md", summary), ("02_Methods_EN.md", methods), ("03_Results_EN.md", results),
                       ("04_Limitations_EN.md", limits), ("05_References.md", refs), ("06_Paper_Outline.md", outline)):
        (OUT / name).write_text(text, encoding="utf-8")
    print(f"paper kit: {OUT} ({sum(1 for p in OUT.rglob('*') if p.is_file())} files)")
    if a.zip:
        z = shutil.make_archive(str(PROJECT / "PulseBridge_Paper_Kit"), "zip", root_dir=PROJECT, base_dir=OUT.name)
        print(f"zip: {z}")


if __name__ == "__main__":
    main()
