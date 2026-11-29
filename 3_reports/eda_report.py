"""PulseBridge EDA report: the exploratory data analysis as a readable page, English (.html, .md) and Arabic (_ar.html).

    python 3_reports/eda_report.py          (after 7_ml/build_notebooks.py: it uses the figures the EDA notebook saved)

Each section is a question, a figure or a table, and the finding in one sentence. Every number is computed here from the
pulsebridge database; the code behind each figure is in 7_ml/eda.ipynb (same section numbers).
"""
import datetime as dt, sys, warnings
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
sys.path.insert(0, str(HERE))
import render as R   # noqa: E402
from render import DB, H, P, T, TILES, NOTE, UL, FIG, to_html, to_md, n   # noqa: E402

warnings.filterwarnings("ignore")
L = R.L
FIGS = WAREHOUSE / "ml_outputs"
OUT = WAREHOUSE / "reports"
R.COL_AR.update({"part": "الجزء", "people": "الأشخاص", "share": "% من البالغين", "variable": "المتغير", "median": "الوسيط", "q1": "الربع الأول",
                 "q3": "الربع التالت", "min": "أقل قيمة", "max": "أعلى قيمة", "missing_pct": "% ناقص", "outliers": "قيم شاذة", "outliers_pct": "% شاذ",
                 "target": "الهدف", "yes": "أيوه", "yes_pct": "% أيوه", "feature_group": "مجموعة الخصائص", "check_up_targets": "لأهداف الكشف",
                 "death": "للوفاة", "pair": "الزوج", "rho": "الارتباط", "measure_name": "التحليل", "problem_pct_below_target": "% مشكلة (تحت الهدف)",
                 "problem_pct_at_target": "% مشكلة (عند الهدف)", "gap": "الفرق"})

TARGETS = {"t_diabetes": ("sugar in the diabetes range", "سكر في نطاق السكري"), "t_high_cholesterol": ("high cholesterol", "كوليسترول عالي"),
           "t_low_hdl": ("low HDL", "HDL قليل"), "t_high_bp": ("blood pressure stage 2", "ضغط مرحلة 2"),
           "t_kidney_disease": ("a sign of kidney disease", "علامة مرض كلى"), "t_anemia": ("anemia", "أنيميا"),
           "t_metabolic_syndrome": ("metabolic syndrome", "متلازمة الأيض"), "t_died": ("died by 2019", "وفاة لحد 2019")}
NUM = ["age", "avg_steps", "avg_sleep_hours", "bmi", "waist_cm", "systolic_bp", "diastolic_bp", "sugar_hba1c", "fasting_sugar", "cholesterol",
       "hdl", "ldl", "triglycerides", "egfr", "urine_acr", "hemoglobin", "kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct"]


def build(db):
    q = lambda sql: pd.read_sql(sql, db.cn)
    ps = q("SELECT * FROM gold.person_summary WHERE dataset = 'NHANES'")
    fx = q("SELECT * FROM gold.vw_ml_features")
    N = len(ps)
    pc = lambda a, b=N: round(100 * a / b, 1) if b else 0

    # 1 coverage
    cover = [("watch week (3+ full days)", "أسبوع ساعة (3 أيام كاملة أو أكتر)", ps.avg_steps.notna().sum()), ("HbA1c", "السكر التراكمي", ps.sugar_hba1c.notna().sum()),
             ("total cholesterol and HDL", "الكوليسترول والـ HDL", ps.cholesterol.notna().sum()), ("eGFR and urine albumin", "الكلى (eGFR والزلال)", ps.egfr.notna().sum()),
             ("blood pressure (both numbers)", "الضغط (الرقمين)", ps.bp_level.notna().sum()), ("BMI and waist", "الـ BMI والوسط", ps.waist_cm.notna().sum()),
             ("fasting sugar, triglycerides, LDL", "التحاليل الصايمة", ps.fasting_sugar.notna().sum()), ("one-day food record", "تسجيل أكل يوم", ps.kcal_eaten.notna().sum()),
             ("death record to 2019", "سجل الوفاة لحد 2019", ps.died.notna().sum())]
    cov_rows = [{"part": L(e, a), "people": int(v), "share": pc(v)} for e, a, v in cover]
    fasting = pc(ps.fasting_sugar.notna().sum())

    # 2 values
    desc = []
    for c in NUM:
        s = ps[c].dropna().astype(float)
        desc.append({"variable": c, "people": len(s), "median": round(s.median(), 1), "q1": round(s.quantile(.25), 1), "q3": round(s.quantile(.75), 1),
                     "min": round(s.min(), 1), "max": round(s.max(), 1), "missing_pct": pc(N - len(s))})
    below = pc((ps.steps_level == "below_target").sum(), ps.steps_level.notna().sum())
    over = pc(ps.bmi_level.isin(["overweight", "obese"]).sum(), ps.bmi_level.notna().sum())

    # 3 outliers
    def iqr_out(s):
        s = s.dropna().astype(float); q1, q3 = s.quantile(.25), s.quantile(.75); w = 1.5 * (q3 - q1)
        return int(((s < q1 - w) | (s > q3 + w)).sum())
    outl = sorted([{"variable": c, "people": int(ps[c].notna().sum()), "outliers": iqr_out(ps[c])} for c in NUM], key=lambda r: -r["outliers"] / max(r["people"], 1))
    for r in outl:
        r["outliers_pct"] = pc(r["outliers"], r["people"])
    n_out = sum(r["outliers"] for r in outl)
    rejected = int(db.val("SELECT COUNT(*) FROM silver.reject_log WHERE rule_id = 'C2'"))

    # 4 levels
    lv = q("""SELECT m.measure_name, SUM(IIF(l.severity >= 2, 1, 0)) AS problem, COUNT(*) AS n FROM gold.fact_checkup f
              JOIN gold.dim_measure m ON m.measure_key = f.measure_key JOIN gold.dim_level l ON l.level_key = f.level_key
              JOIN gold.dim_person p ON p.person_key = f.person_key WHERE p.dataset = 'NHANES' GROUP BY m.measure_name""")
    lv["pct"] = (100 * lv.problem / lv.n).round(1)
    lv = lv.sort_values("pct", ascending=False)
    top_lv, low_lv = lv.iloc[0], lv.iloc[-1]

    # 5 targets
    tg = [{"target": L(*TARGETS[t]), "people": int(fx[t].notna().sum()), "yes": int(fx[t].sum()), "yes_pct": pc(fx[t].sum(), fx[t].notna().sum())} for t in TARGETS]
    rare = min(tg, key=lambda r: r["yes_pct"])

    # 6 correlations (Spearman) between features and targets
    feat = ["age", "male", "bmi", "waist_cm", "avg_steps", "avg_sleep_hours", "steps_sd", "weekend_ratio", "min_steps", "kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct"]
    cm = fx[feat + list(TARGETS)].astype(float).corr(method="spearman")
    pairs = sorted([(f, t, cm.loc[f, t]) for f in feat for t in TARGETS if not np.isnan(cm.loc[f, t])], key=lambda x: -abs(x[2]))
    corr_rows = [{"pair": f"{f} ~ {t}", "rho": round(r, 2)} for f, t, r in pairs[:10]]
    watch_best = max([p for p in pairs if p[0] in ("avg_steps", "steps_sd", "min_steps", "avg_sleep_hours", "weekend_ratio")], key=lambda x: abs(x[2]))
    age_steps = cm.loc["age", "avg_steps"]

    # 7 watch against the check-up, and the age behind it
    cs = q("SELECT measure_name, problem_pct_below_target, problem_pct_at_target FROM gold.vw_checkup_by_steps")
    cs["gap"] = (cs.problem_pct_below_target - cs.problem_pct_at_target).round(1)
    cs = cs.sort_values("gap", ascending=False)
    grp = ps[ps.steps_level.notna()].groupby("steps_level")
    ages, bmis = grp.age.mean().round(1), grp.bmi.median().round(1)
    no_gap = cs[cs.gap.abs() < 1].measure_name.tolist()

    # 8 hidden, week, food
    hid = q("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all' ORDER BY age_group")
    allh = hid[hid.age_group == "all ages"].iloc[0]
    old = hid[hid.age_group == "60-79"].iloc[0]
    diet = q("SELECT * FROM gold.vw_diet_by_age ORDER BY age_group")
    dall = diet[diet.age_group == "all ages"].iloc[0]
    wk = q("SELECT * FROM gold.vw_weekday_steps")
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    nh = wk[wk.dataset == "NHANES"].iloc[0]
    low_day = min(days, key=lambda d: nh[d])
    ratio_med = round(float(fx.weekend_ratio.median()), 2)

    f = lambda v: n(int(v)) if float(v).is_integer() else f"{float(v):,.1f}"
    blocks = [
        H("summary", L("Summary", "الملخص"), L("What the data looks like before any model: who has which data, the values, the outliers, the guideline levels, the targets, "
                                              "the relations, and the checks that decide how the models are built.",
                                              "شكل الداتا قبل أي موديل: مين عنده أنهي داتا، والقيم، والقيم الشاذة، ومستويات الإرشادات، والأهداف، "
                                              "والعلاقات، والفحوص اللي بتحدد الموديلات هتتبني إزاي.")),
        TILES([(L("adults 20-79", "بالغ من 20 لـ 79"), n(N), "NHANES 2013-2014"), (L("in the model table", "في جدول الموديلات"), n(len(fx)), L("full watch week", "أسبوع ساعة كامل")),
               (L("columns", "عمود"), str(ps.shape[1]), "gold.person_summary"), (L("outlying values kept", "قيمة شاذة محتفظين بيها"), n(n_out), L(f"{rejected} rejected", f"{rejected} مرفوض")),
               (L("rarest target", "أندر هدف"), f"{rare['yes_pct']} %", rare["target"]), (L("fasting group", "مجموعة الصيام"), f"{fasting} %", L("of the adults", "من البالغين"))]),

        H("coverage", L("1. Who has which data", "1. مين عنده أنهي داتا")),
        FIG(FIGS / "eda_01_coverage.png", L("How many of the adults have each part. Orange: done only for the morning, fasting group.", "كام بالغ عنده كل جزء. البرتقالي: اتعمل لمجموعة الصبح الصايمة بس.")),
        T(["part", "people", "share"], cov_rows, numeric={"people", "share"}),
        NOTE("finding", L(f"Most tests cover about 9 in 10 adults, but the fasting tests only {fasting} %: the metabolic syndrome, which needs them, is known for fewer people. "
                          f"The watch week covers {pc(ps.avg_steps.notna().sum())} %, so the models learn from {n(len(fx))} adults.",
                          f"معظم التحاليل بتغطي حوالي 9 من كل 10 بالغين، بس التحاليل الصايمة {fasting}% بس: فالـ metabolic syndrome اللي محتاجها معروف لناس أقل. "
                          f"وأسبوع الساعة بيغطي {pc(ps.avg_steps.notna().sum())}%، فالموديلات بتتعلم من {n(len(fx))} بالغ.")),

        H("values", L("2. What the values look like", "2. القيم شكلها إيه")),
        FIG(FIGS / "eda_02_distributions.png", L("Histograms of the main numbers; the dashed lines are the guideline limits from gold.dim_level.", "توزيع أهم الأرقام؛ والخطوط المتقطعة هي حدود الإرشادات من gold.dim_level.")),
        T(["variable", "people", "median", "q1", "q3", "min", "max", "missing_pct"], desc, numeric={"people", "median", "q1", "q3", "min", "max", "missing_pct"}, mono={"variable"}),
        NOTE("finding", L(f"{below} % of the adults with a watch week walk below their step target, and {over} % are overweight or obese. "
                          f"Urine albumin is very skewed (median {f(desc[14]['median'])}, max {f(desc[14]['max'])} mg/g), which is why its chart uses a log scale.",
                          f"{below}% من اللي عندهم أسبوع ساعة بيمشوا أقل من هدفهم، و{over}% عندهم وزن زيادة أو سمنة. "
                          f"والزلال في البول ملتوي جدًا (الوسيط {f(desc[14]['median'])} والأعلى {f(desc[14]['max'])} mg/g)، عشان كده رسمته على مقياس لوغاريتمي.")),

        H("outliers", L("3. Outliers", "3. القيم الشاذة")),
        T(["variable", "people", "outliers", "outliers_pct"], outl, numeric={"people", "outliers", "outliers_pct"}, mono={"variable"},
          caption=L("Values beyond 1.5 times the middle half (IQR rule)", "القيم اللي برا 1.5 مرة من النص اللي في النص (قاعدة الـ IQR)")),
        NOTE("finding", L(f"{n(n_out)} values are outliers by the IQR rule, most in {outl[0]['variable']} ({outl[0]['outliers_pct']} %). They are kept: every value passed its plausible range "
                          f"in Silver ({rejected} rejected), and high values are real illness. Tree models are not disturbed by them; the others see standardized values.",
                          f"{n(n_out)} قيمة شاذة حسب قاعدة الـ IQR، أكترها في {outl[0]['variable']} ({outl[0]['outliers_pct']}%). احتفظنا بيهم: كل قيمة عدّت المدى المعقول بتاعها "
                          f"في Silver ({rejected} مرفوض)، والقيم العالية دي مرض حقيقي. موديلات الشجر مابتتأثرش بيها، والباقيين بيشوفوا القيم بعد التوحيد (standardized).")),

        H("levels", L("4. Guideline levels", "4. مستويات الإرشادات")),
        FIG(FIGS / "eda_03_levels.png", L("Every check-up result in its guideline level: green fine, amber borderline, orange a problem, red serious.", "كل نتيجة في الكشف في مستواها: الأخضر تمام، والأصفر على الحد، والبرتقالي مشكلة، والأحمر خطير.")),
        NOTE("finding", L(f"The most common problem is {top_lv.measure_name} ({top_lv.pct} % with a problem); the rarest is {low_lv.measure_name} ({low_lv.pct} %).",
                          f"أكتر مشكلة منتشرة {top_lv.measure_name} ({top_lv.pct}% عندهم مشكلة)؛ وأندر واحدة {low_lv.measure_name} ({low_lv.pct}%).")),

        H("targets", L("5. The targets", "5. الأهداف")),
        T(["target", "people", "yes", "yes_pct"], tg, numeric={"people", "yes", "yes_pct"}),
        NOTE("finding", L(f"Every target is unbalanced; the rarest is {rare['target']} ({rare['yes_pct']} % yes). A model that always says no would look accurate, "
                          "so the models are judged with ROC-AUC and PR-AUC, not accuracy.",
                          f"كل الأهداف مش متوازنة؛ أندرها {rare['target']} ({rare['yes_pct']}% أيوه). موديل بيقول لأ على طول هيبان دقيق، "
                          "عشان كده الموديلات بتتقيّم بالـ ROC-AUC والـ PR-AUC، مش بالـ accuracy.")),

        H("relations", L("6. How the features relate", "6. الخصائص مرتبطة ببعض إزاي")),
        FIG(FIGS / "eda_04_correlation.png", L("Spearman correlation between the features and the targets (numbers shown from 0.3).", "ارتباط Spearman بين الخصائص والأهداف (الأرقام بتظهر من 0.3).")),
        T(["pair", "rho"], corr_rows, numeric={"rho"}, mono={"pair"}, caption=L("The 10 strongest feature-target pairs", "أقوى 10 أزواج خاصية-هدف")),
        NOTE("finding", L(f"Age and the body measures carry the strongest links to the targets. The strongest watch link is {watch_best[0]} ~ {watch_best[1]} ({watch_best[2]:.2f}), "
                          f"and steps fall with age ({age_steps:.2f}): part of what the watch shows is age.",
                          f"السن وقياسات الجسم ليهم أقوى ارتباط بالأهداف. أقوى ارتباط للساعة هو {watch_best[0]} ~ {watch_best[1]} ({watch_best[2]:.2f})، "
                          f"والخطوات بتقل مع السن ({age_steps:.2f}): يعني جزء من اللي الساعة بتوضحه هو السن.")),

        H("watch", L("7. First look: the watch against the check-up", "7. أول نظرة: الساعة قصاد الكشف")),
        FIG(FIGS / "eda_05_steps_vs_checkup.png", L("Share with a problem below and at the step target (gold.vw_checkup_by_steps).", "نسبة اللي عندهم مشكلة تحت هدف الخطوات وعنده (gold.vw_checkup_by_steps).")),
        T(["measure_name", "problem_pct_below_target", "problem_pct_at_target", "gap"], cs.to_dict("records"),
          numeric={"problem_pct_below_target", "problem_pct_at_target", "gap"}),
        NOTE("attention", L(f"The biggest gap is in {cs.iloc[0].measure_name} ({cs.iloc[0].gap:+.1f} points); there is almost none in {', '.join(no_gap) or 'none'}. "
                            f"The two groups have about the same age ({ages.get('below_target', 0)} against {ages.get('at_target', 0)} years, because the step target is lower from 60), "
                            f"but people below the target are heavier (median BMI {bmis.get('below_target', 0)} against {bmis.get('at_target', 0)}). "
                            "So a gap may come from weight rather than walking: a hint, not a proof. The models, which know age and body in every step, decide.",
                            f"أكبر فرق في {cs.iloc[0].measure_name} ({cs.iloc[0].gap:+.1f} نقطة)؛ وتقريبًا مفيش فرق في {'، '.join(no_gap) or 'ولا حاجة'}. "
                            f"المجموعتين تقريبًا نفس السن ({ages.get('below_target', 0)} قصاد {ages.get('at_target', 0)} سنة، لأن هدف الخطوات بيقل من 60)، "
                            f"بس اللي تحت الهدف وزنهم أعلى (وسيط الـ BMI {bmis.get('below_target', 0)} قصاد {bmis.get('at_target', 0)}). "
                            "فالفرق ممكن يكون جاي من الوزن مش من المشي: إشارة مش إثبات. والموديلات، اللي بتعرف السن والجسم في كل خطوة، هي اللي بتحسم.")),

        H("hidden", L("8. Hidden problems", "8. المشاكل المخفية")),
        FIG(FIGS / "eda_06_hidden_by_age.png", L("The result is high and no doctor ever said so, by age group.", "النتيجة عالية ومحدش قال للشخص، حسب السن.")),
        NOTE("finding", L(f"A sign of kidney disease is the most hidden problem: {n(allh.hidden_kidney_disease)} of {n(allh.kidney_tested)} tested ({allh.hidden_kidney_pct} %), "
                          f"{old.hidden_kidney_pct} % at 60-79. Hidden diabetes-range sugar: {n(allh.hidden_high_sugar)} ({allh.hidden_sugar_pct} %).",
                          f"علامة مرض الكلى أكتر مشكلة مخفية: {n(allh.hidden_kidney_disease)} من {n(allh.kidney_tested)} اتحللوا ({allh.hidden_kidney_pct}%)، "
                          f"و{old.hidden_kidney_pct}% من 60 لـ 79. والسكر المخفي في نطاق السكري: {n(allh.hidden_high_sugar)} ({allh.hidden_sugar_pct}%).")),

        H("week", L("9. The week and the food", "9. الأسبوع والأكل")),
        FIG(FIGS / "eda_07_week_features.png", L("Three week-shape features made from the watch days: day-to-day spread, weekend/weekday, the quietest day.", "تلات خصائص من شكل الأسبوع: تذبذب الخطوات، والويك إند قصاد باقي الأيام، وأهدى يوم.")),
        FIG(FIGS / "eda_08_kcal.png", L("Calories eaten in one day against calories needed (Mifflin-St Jeor x steps).", "السعرات المأكولة في يوم قصاد المطلوبة (Mifflin-St Jeor مضروبة في عامل الخطوات).")),
        T(list(diet.columns), diet.to_dict("records"), numeric=set(diet.columns) - {"age_group"}),
        NOTE("finding", L(f"NHANES adults walk least on {low_day}; the median weekend/weekday ratio is {ratio_med}. "
                          f"In one recorded day, {dall.too_much_salt_pct} % ate too much salt, {dall.low_fiber_pct} % too little fiber and {dall.too_much_sat_fat_pct} % too much saturated fat.",
                          f"بالغين NHANES بيمشوا أقل حاجة يوم {low_day}؛ ووسيط نسبة الويك إند لباقي الأيام {ratio_med}. "
                          f"وفي يوم واحد متسجل، {dall.too_much_salt_pct}% أكلوا ملح زيادة، و{dall.low_fiber_pct}% ألياف قليلة، و{dall.too_much_sat_fat_pct}% دهون مشبعة زيادة.")),

        H("models", L("10. What the EDA changed in the models", "10. الـ EDA غيّر إيه في الموديلات")),
        T(["feature_group", "check_up_targets", "death"], [
            {"feature_group": L("age, sex", "السن والجنس"), "check_up_targets": L("yes", "أيوه"), "death": L("yes", "أيوه")},
            {"feature_group": L("body: BMI, waist", "الجسم: الـ BMI والوسط"), "check_up_targets": L("yes", "أيوه"), "death": L("yes", "أيوه")},
            {"feature_group": L("watch: steps, sleep, week shape", "الساعة: الخطوات والنوم وشكل الأسبوع"), "check_up_targets": L("yes", "أيوه"), "death": L("yes", "أيوه")},
            {"feature_group": L("food: one day", "الأكل: يوم واحد"), "check_up_targets": L("yes", "أيوه"), "death": L("no", "لأ")},
            {"feature_group": L("check-up results", "نتايج الكشف"), "check_up_targets": L("no (they are the targets)", "لأ (هي الأهداف نفسها)"), "death": L("yes", "أيوه")},
            {"feature_group": L("what a doctor told", "اللي الدكتور قاله"), "check_up_targets": L("never", "أبدًا"), "death": L("never", "أبدًا")}],
          caption=L("Leakage check: which features each model may see", "فحص التسريب: كل موديل مسموحله يشوف أنهي خصائص")),
        UL([L("Unbalanced targets (5): score with ROC-AUC and PR-AUC, not accuracy.", "الأهداف مش متوازنة (5): التقييم بالـ ROC-AUC والـ PR-AUC، مش بالـ accuracy."),
            L("Missing parts (1): a missing value gets the median and a 'was missing' flag, learned inside each fold.", "الأجزاء الناقصة (1): القيمة الناقصة بتاخد الوسيط ومعاها علامة 'كانت ناقصة'، وده بيتعلم جوه كل fold."),
            L("Outliers (3): kept; trees are robust, the linear models and the neural network see standardized values.", "القيم الشاذة (3): متحفوظة؛ الشجر مابيتأثرش، والموديلات الخطية والشبكة العصبية بتشوف القيم بعد التوحيد."),
            L("Age and weight behind the watch (6, 7): both are in the ladder before the watch, so the watch is judged on what it adds beyond them.", "السن والوزن ورا الساعة (6، 7): الاتنين موجودين في السلّم قبل الساعة، فالساعة بتتقيّم على اللي بتضيفه فوقهم."),
            L("Waist is one of the 5 metabolic syndrome signs: the body step helps that target partly by definition.", "الوسط واحد من 5 علامات للـ metabolic syndrome: فخطوة الجسم بتساعد الهدف ده جزئيًا بالتعريف.")]),
        P(L("The code behind every figure and number is in 7_ml/eda.ipynb (and its HTML copy), section by section with the same numbers.",
            "الكود ورا كل رسمة ورقم موجود في 7_ml/eda.ipynb (ونسخته الـ HTML)، جزء جزء بنفس الأرقام.")),
    ]
    return blocks


def main():
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for lang in ("en", "ar"):
        R.LANG = lang
        blocks = build(db)
        title = L("PulseBridge: Exploratory Data Analysis", "PulseBridge: التحليل الاستكشافي للبيانات (EDA)")
        sub = L(f"Before any model: what the data looks like and what it decides. Generated {stamp}.", f"قبل أي موديل: الداتا شكلها إيه وبتحدد إيه. أُنشئ في {stamp}.")
        eyebrow = L("PulseBridge · the flattened Gold table · NHANES 2013-2014", "PulseBridge · الجدول المسطح في Gold · NHANES 2013-2014")
        footer = L("Generated by warehouse/3_reports/eda_report.py from the pulsebridge database. Every number is computed; the figures come from 7_ml/eda.ipynb.",
                   "أنشأها warehouse/3_reports/eda_report.py من قاعدة البيانات pulsebridge. كل رقم محسوب؛ والرسومات من 7_ml/eda.ipynb.")
        suffix = "" if lang == "en" else "_ar"
        (OUT / f"eda_report{suffix}.html").write_text(to_html(title, sub, eyebrow, "gold", blocks, True, footer=footer), encoding="utf-8")
        if lang == "en":
            (OUT / "eda_report.md").write_text(to_md(title, sub, blocks), encoding="utf-8")
        print(f"wrote reports/eda_report{suffix}.html ({sum(1 for b in blocks if b[0] == 'h2')} sections)")
    R.LANG = "en"


if __name__ == "__main__":
    main()
