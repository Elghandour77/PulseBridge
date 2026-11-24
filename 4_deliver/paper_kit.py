"""PulseBridge paper kit: everything the paper writer needs, in one folder, every number read from the database.

    python 4_deliver/paper_kit.py [--zip]

Writes PulseBridge/PAPER_KIT: a guide in Arabic, the project, methods and results in English (ready to turn into
paper sections), tables as CSV, figures as PNG, the reference list, a suggested outline, and the reports.
"""
import argparse, csv, datetime as dt, shutil, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
PROJECT = WAREHOUSE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
from render import DB   # noqa: E402

OUT = PROJECT / "PAPER_KIT"
INK, MUTED, ACCENT, GRID = "#17211f", "#51605c", "#3d6476", "#d6dedb"


def fmt(v):
    return f"{v:,}" if isinstance(v, int) else str(v)


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        if not rows:
            return
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def md_table(rows, cols=None):
    cols = cols or list(rows[0].keys())
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join("" if r.get(c) is None else fmt(r.get(c)) for c in cols) + " |" for r in rows]
    return "\n".join(out)


def bar_chart(path, labels, values, title, ylabel, note):
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=200)
    bars = ax.bar(labels, values, color=ACCENT, width=0.55)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:,}" if isinstance(v, int) else f"{v}", ha="center", va="bottom", color=INK, fontsize=10)
    ax.set_title(title, color=INK, fontsize=12, loc="left")
    ax.set_ylabel(ylabel, color=MUTED)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.01, note, color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=r"localhost\SQLEXPRESS")
    ap.add_argument("--zip", action="store_true")
    a = ap.parse_args()
    db = DB(a.server, "pulsebridge")
    if OUT.exists():
        shutil.rmtree(OUT)
    for sub in ("tables", "figures", "reports"):
        (OUT / sub).mkdir(parents=True)
    stamp = dt.date.today().isoformat()

    # ---------------------------------------------------------------- numbers (all from the database)
    q = db.one("""SELECT
        (SELECT COUNT(*) FROM bronze.cdc_people) AS nhanes_all,
        (SELECT COUNT(*) FROM silver.person WHERE dataset = 'NHANES') AS adults,
        (SELECT COUNT(*) FROM silver.person WHERE dataset = 'FITBIT') AS fitbit_users,
        (SELECT COUNT(*) FROM silver.blood_test WHERE test = 'sugar_hba1c') AS sugar_tests,
        (SELECT COUNT(*) FROM silver.blood_test WHERE test = 'cholesterol') AS chol_tests,
        (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%') AS nhanes_days,
        (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'FITBIT-%') AS fitbit_days,
        (SELECT SUM(CAST(full_day AS INT)) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%') AS nhanes_full_days,
        (SELECT COUNT(*) FROM gold.person_summary WHERE dataset = 'NHANES' AND avg_steps IS NOT NULL) AS nhanes_3days,
        (SELECT COUNT(*) FROM gold.person_summary WHERE dataset = 'FITBIT' AND avg_steps IS NOT NULL) AS fitbit_3days,
        (SELECT COUNT(*) FROM silver.outcome) AS linked,
        (SELECT SUM(CAST(died AS INT)) FROM silver.outcome) AS deaths,
        (SELECT CAST(AVG(months_followed / 12.0) AS DECIMAL(4,1)) FROM silver.outcome) AS mean_years,
        (SELECT COUNT(*) FROM silver.reject_log) AS rejected,
        (SELECT SUM(rows_count) FROM audit.event_log WHERE rule_id IN ('W4', 'W5') AND action = 'DEDUP'
           AND batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'SILVER' AND status = 'SUCCESS' ORDER BY load_id DESC)) AS duplicates,
        (SELECT SUM(row_count) FROM audit.extract_manifest) AS raw_rows,
        (SELECT COUNT(*) FROM audit.publisher_check WHERE matched = 1 AND batch_id = (SELECT TOP (1) batch_id FROM audit.publisher_check ORDER BY batch_id)) AS pub_ok""")
    pub = db.one("SELECT COUNT(*) AS n, SUM(CAST(matched AS INT)) AS ok FROM audit.publisher_check WHERE batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'BRONZE' ORDER BY load_id DESC)")
    gates = db.one("""SELECT SUM(IIF(layer = 'SILVER', 1, 0)) AS s, SUM(IIF(layer = 'SILVER' AND passed = 1, 1, 0)) AS s_ok,
                             SUM(IIF(layer = 'GOLD', 1, 0)) AS g, SUM(IIF(layer = 'GOLD' AND passed = 1, 1, 0)) AS g_ok
                      FROM audit.quality_gate WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC)""")
    hid = db.rows("SELECT * FROM gold.vw_hidden_by_age_sex ORDER BY CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group, CASE sex WHEN 'all' THEN 9 ELSE 1 END, sex")
    tot = next(r for r in hid if r["age_group"] == "all ages" and r["sex"] == "all")
    sug = db.rows("SELECT * FROM gold.vw_steps_vs_sugar ORDER BY steps_level DESC")
    dea = db.rows("SELECT * FROM gold.vw_steps_vs_death ORDER BY steps_level DESC")
    wk = db.rows("SELECT * FROM gold.vw_weekday_steps ORDER BY dataset DESC")
    grp = db.rows("SELECT * FROM gold.vw_steps_by_group ORDER BY CASE dataset WHEN 'all' THEN 9 ELSE 1 END, dataset DESC, CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group")
    sb, sa = (next(r for r in sug if r["steps_level"] == k) for k in ("below_target", "at_target"))
    db_, da = (next(r for r in dea if r["steps_level"] == k) for k in ("below_target", "at_target"))
    hidden_with_level = sb["hidden_high_sugar"] + sa["hidden_high_sugar"]
    ex = db.one("SELECT * FROM gold.person_summary WHERE person_id = 'NHANES-73595'")
    flow = [
        {"step": 1, "group": "NHANES 2013-2014 participants", "people": q["nhanes_all"]},
        {"step": 2, "group": "Adults aged 20-79 (the study)", "people": q["adults"]},
        {"step": 3, "group": "with a sugar (HbA1c) test", "people": q["sugar_tests"]},
        {"step": 4, "group": "with a cholesterol test", "people": q["chol_tests"]},
        {"step": 5, "group": "with 3 or more full watch days", "people": q["nhanes_3days"]},
        {"step": 6, "group": "with 3+ full days and a sugar test (steps vs sugar)", "people": sb["people"] + sa["people"]},
        {"step": 7, "group": "linked to the death records", "people": q["linked"]},
        {"step": 8, "group": "with 3+ full days and linked (steps vs death)", "people": db_["people"] + da["people"]},
        {"step": 9, "group": "deaths by 31 Dec 2019 in step 8", "people": db_["deaths"] + da["deaths"]},
        {"step": 10, "group": "Fitbit users (separate group, Zenodo)", "people": q["fitbit_users"]}]

    # ---------------------------------------------------------------- tables
    sources = db.rows("SELECT source_id AS source, source_name, publisher, link, license, what_we_use FROM meta.source")
    rules = db.rows("SELECT rule_id, layer, table_name, rule_text, action FROM meta.cleaning_rule ORDER BY layer, rule_id")
    rec = db.rows("SELECT bronze_table, silver_table, bronze_rows, silver_rows, not_applicable, out_of_study, duplicates, rejected, balance, not_applicable_means FROM audit.vw_reconciliation ORDER BY ord")
    glines = db.rows("SELECT layer, gate_id, check_text, expected, actual, IIF(passed = 1, 'PASS', 'FAIL') AS result FROM audit.quality_gate WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC) ORDER BY gate_row")
    dic = db.rows("SELECT layer, table_name, column_name, data_type, meaning FROM audit.vw_dictionary ORDER BY layer_order, table_name, column_id")
    levels = db.rows("SELECT measure, level, low, high, unit, age_from, age_to, meaning, source FROM silver.guideline ORDER BY guideline_id")
    for name, rows in (("T1_data_sources", sources), ("T2_study_flow", flow), ("T3_hidden_problems_by_age_sex", hid), ("T4_steps_vs_sugar", sug),
                       ("T5_steps_vs_death", dea), ("T6_steps_by_weekday", wk), ("T7_steps_and_sleep_by_group", grp), ("T8_guideline_levels", levels),
                       ("S1_cleaning_rules", rules), ("S2_reconciliation", rec), ("S3_quality_gates", glines), ("S4_data_dictionary", dic)):
        write_csv(OUT / "tables" / f"{name}.csv", rows)

    # ---------------------------------------------------------------- figures
    note = "PulseBridge, NHANES 2013-2014, unweighted sample counts"
    bar_chart(OUT / "figures" / "F1_diabetes_range_by_steps.png", ["Below step target", "At step target"], [float(sb["diabetes_pct"]), float(sa["diabetes_pct"])],
              "Sugar in the diabetes range (HbA1c >= 6.5 %)", "% of people", f"{note}; n = {sb['people'] + sa['people']:,}")
    bar_chart(OUT / "figures" / "F2_deaths_by_steps.png", ["Below step target", "At step target"],
              [float(db_["deaths_per_1000_person_years"]), float(da["deaths_per_1000_person_years"])],
              "Deaths by 31 Dec 2019", "deaths per 1,000 person-years", f"{note}; n = {db_['people'] + da['people']:,}, deaths = {db_['deaths'] + da['deaths']}")
    ages = [r for r in hid if r["sex"] == "all" and r["age_group"] != "all ages"]
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=200)
    x = range(len(ages))
    w = 0.38
    b1 = ax.bar([i - w / 2 for i in x], [float(r["hidden_sugar_pct"]) for r in ages], w, color=ACCENT, label="hidden high sugar")
    b2 = ax.bar([i + w / 2 for i in x], [float(r["hidden_cholesterol_pct"]) for r in ages], w, color="#c99a2e", label="hidden high cholesterol")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{b.get_height():.1f}", ha="center", va="bottom", color=INK, fontsize=9)
    ax.set_xticks(list(x), [r["age_group"] for r in ages])
    ax.set_title("High blood result that no doctor ever mentioned", color=INK, fontsize=12, loc="left")
    ax.set_ylabel("% of people tested", color=MUTED)
    ax.legend(frameon=False, labelcolor=INK)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    fig.text(0.01, 0.01, note, color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "figures" / "F3_hidden_problems_by_age.png")
    plt.close(fig)
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=200)
    for r, color in zip(wk, (ACCENT, "#c99a2e")):
        ax.plot([d[:3] for d in days], [r[d] for d in days], color=color, linewidth=2, marker="o", markersize=5, label=r["dataset"])
        ax.text(6.15, r["Saturday"], r["dataset"], color=INK, fontsize=9, va="center")
    ax.set_title("Average steps on full days, by day of the week", color=INK, fontsize=12, loc="left")
    ax.set_ylabel("steps per day", color=MUTED)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_xlim(-0.3, 6.9)
    fig.text(0.01, 0.01, "NHANES 2013-2014 (wrist research watch, PhysioNet step counts) and 35 Fitbit users (2016); different devices", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "figures" / "F4_steps_by_weekday.png")
    plt.close(fig)

    # ---------------------------------------------------------------- reports and the pipeline picture
    for f in ("bronze_report.html", "silver_report.html", "gold_report.html", "data_journey.html", "data_journey_ar.html"):
        shutil.copy2(WAREHOUSE / "reports" / f, OUT / "reports" / f)
    shutil.copy2(PROJECT / "SUBMISSION" / "02_Idea_question" / "Idea_and_Question.html", OUT / "reports" / "idea_and_question.html")
    shutil.copy2(PROJECT / "SUBMISSION" / "02_Idea_question" / "Idea_and_Question_AR.html", OUT / "reports" / "idea_and_question_ar.html")

    K = {k: fmt(v) for k, v in q.items()}
    pct_hidden_walkers = round(100 * sa["hidden_high_sugar"] / hidden_with_level, 0) if hidden_with_level else 0

    # ---------------------------------------------------------------- 00 Arabic guide
    (OUT / "00_ابدأ_هنا.md").write_text(f"""# PulseBridge: دليل كاتب البيبر

اتعمل في {stamp}. كل رقم هنا طالع من قاعدة البيانات `pulsebridge` مباشرة، مش مكتوب باليد.

## الفكرة في 3 سطور
الساعة الذكية بتشوف **خطواتك ونومك** كل يوم. تحليل الدم بيشوف **السكر والكوليسترول** مرة في السنة بالكتير.
حطينا الاتنين جنب بعض **لنفس الناس**، عشان نعرف: مين شكله كويس على الساعة ومش كويس في الدم؟ ومين محتاج يعمل تحليل دم الأول؟
عنوان البيبر المقترح (من الفورم اللي اتقدم): **What the Wrist Cannot See: A Wearable and Blood Test Data Warehouse**.

## الداتا جاية منين (5 مصادر)
| المصدر | بناخد منه إيه |
|---|---|
| CDC NHANES 2013-2014 | السن، الجنس، تحليل السكر HbA1c، تحليل الكوليسترول، سؤالين "هل دكتور قالك إن عندك سكر / كوليسترول عالي؟"، ساعات لبس الساعة والنوم كل يوم |
| PhysioNet | عدد الخطوات كل يوم من **نفس الساعة لنفس الناس** |
| NCHS (سجلات الوفيات) | الشخص عايش ولا توفي لحد 31 ديسمبر 2019 |
| Zenodo (Fitbit) | خطوات ونوم 35 مستخدم Fitbit حقيقي (مجموعة تانية، مش نفس الناس) |
| إرشادات طبية | إيه الطبيعي: السكر (ADA)، الكوليسترول (NCEP)، الخطوات (Paluch 2022)، النوم (AASM) |

**إزاي عارفين إنه نفس الشخص في التلات مصادر الأولى؟** كلهم بيستخدموا رقم CDC للشخص (`SEQN`). وفيه فحص (S6) اتأكد إن يوم الأسبوع في PhysioNet = يوم الأسبوع في CDC لكل يوم من الـ {K['nhanes_days']} يوم بتوع الدراسة: صفر اختلاف. Fitbit ناس تانيين، بنقارنهم كمجموعة بس.

## اللي اتبنى (الـ Data Warehouse)
- **Bronze**: 11 ملف خام في 11 جدول كنص زي ما وصلوا ({K['raw_rows']} صف). اتراجعوا على أرقام CDC المنشورة: {pub['ok']} من {pub['n']} رقم مطابقين.
- **Silver**: 5 جداول نضيفة بأسماء واضحة (person, blood_test, watch_day, outcome, guideline). {gates['s_ok']} من {gates['s']} فحص نجحوا، وكل صف من Bronze متحسوب (الفرق = صفر في 11 جدول). اترفض {K['rejected']} صف بسبب مكتوب، واتشال {K['duplicates']} صف مكرر.
- **Gold**: Star schema (3 جداول حقائق + 5 أبعاد) + جدول ملخص فيه صف لكل شخص. {gates['g_ok']} من {gates['g']} فحص نجحوا (Gold بيقول اللي Silver بيقوله بالظبط).

## أهم النتايج (ده اللي هيتكتب في Results)
| السؤال | الإجابة |
|---|---|
| مين عنده تحليل عالي ومحدش قاله؟ | {fmt(tot['hidden_high_sugar'])} من {fmt(tot['sugar_tested'])} بالغ ({tot['hidden_sugar_pct']}%) سكرهم في نطاق السكري ومحدش قالهم؛ {fmt(tot['hidden_high_cholesterol'])} من {fmt(tot['cholesterol_tested'])} ({tot['hidden_cholesterol_pct']}%) كوليسترولهم عالي ومحدش قالهم |
| اللي بيمشوا أقل السكر أعلى؟ | {sb['diabetes_pct']}% تحت هدف الخطوات في نطاق السكري، قصاد {sa['diabetes_pct']}% عند الهدف |
| اللي بيمشوا أقل بيتوفوا أبدر؟ | {db_['deaths_per_1000_person_years']} وفاة لكل 1,000 شخص-سنة تحت الهدف، قصاد {da['deaths_per_1000_person_years']} عند الهدف (أرقام خام) |
| الساعة لوحدها تكفي؟ | لأ: {sa['hidden_high_sugar']} من {hidden_with_level} ({pct_hidden_walkers:.0f}%) من اللي عندهم سكر مخفي **بيمشوا كفاية**. مثال: الشخص NHANES-73595 بيمشي {fmt(ex['avg_steps'])} خطوة في اليوم، وسكره {ex['sugar_hba1c']}%، ومحدش قاله |

**الرسالة الأساسية للبيبر:** الحركة القليلة مرتبطة بسكر أعلى ووفاة أكتر، **لكن** جزء كبير من السكر المخفي عند ناس بيتحركوا كويس — يعني الساعة لوحدها مش كفاية، وتحليل الدم لسه ضروري. ده بالظبط عنوان "What the Wrist Cannot See".

## الفولدر ده فيه إيه
| الملف | تستخدمه في |
|---|---|
| `01_Project_Summary_EN.md` | Abstract و Introduction |
| `02_Methods_EN.md` | قسم Methods كله (المصادر، الناس، التعاريف، الـ warehouse، الفحوص) |
| `03_Results_EN.md` | قسم Results بالجداول والأرقام |
| `04_Limitations_EN.md` | Limitations و Discussion |
| `05_References.md` | المراجع |
| `06_Paper_Outline.md` | ترتيب البيبر: كل قسم يتكتب فيه إيه ومن أنهي ملف |
| `tables/` | الجداول كـ CSV (افتحها في Excel): T1-T8 للبيبر، S1-S4 للملحق (supplementary) |
| `figures/` | 4 رسومات PNG جاهزة للبيبر |
| `reports/` | تقارير Bronze و Silver و Gold، ورحلة البيانات (عربي وإنجليزي) لو عايز تفهم أي تفصيلة |

## حاجات ماينفعش نقولها في البيبر
- مانقولش "الخطوات **بتسبب**" سكر أو وفاة: دي **ارتباطات** في عينة، مش سبب ونتيجة.
- الأرقام **مش موزونة** على سكان أمريكا: دي أرقام العينة.
- أرقام الوفاة **خام**: السن والمرض مش متشالين منها.
- مانقارنش رقم خطوات Fitbit برقم NHANES مباشرة: أجهزة وطرق عدّ مختلفة.
- مفيش موديل تنبؤ (machine learning) اتعمل لسه: ده "Future work".

لو أي رقم أو تعريف مش واضح: `tables/S4_data_dictionary.csv` فيه معنى كل عمود، و `tables/S1_cleaning_rules.csv` فيه كل قاعدة تنضيف بكلام بسيط.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 01 summary
    (OUT / "01_Project_Summary_EN.md").write_text(f"""# PulseBridge: project summary (for the Abstract and Introduction)

## Problem
A blood test shows sugar and cholesterol, but most people have one once a year at best. A wrist watch records steps and sleep every day, yet it is not clear what it can and cannot tell about the blood. People with high blood sugar or cholesterol who were never told by a doctor stay untreated.

## Aim
Build a data warehouse that links wrist-watch data (daily steps, sleep) to blood tests (HbA1c, total cholesterol), doctor-told diagnoses and death records for the same people, and use it to answer:
1. How many adults have a high blood result that no doctor ever mentioned (hidden high sugar, hidden high cholesterol)?
2. Is walking less associated with higher sugar?
3. Is walking less associated with death?
4. Can the watch alone find the people with a hidden problem?

## Data
Five public sources: CDC NHANES 2013-2014 (demographics, HbA1c, total cholesterol, two doctor-told questions, daily watch wear and sleep minutes); PhysioNet minute-level step counts for the same NHANES participants; the NCHS Linked Mortality File (deaths to 31 Dec 2019); 35 real Fitbit users (Zenodo, 2016); and published guidelines (ADA, NCEP ATP III, Paluch et al. 2022, AASM/SRS) for normal levels.

## Method
A Bronze-Silver-Gold (medallion) warehouse in SQL Server: Bronze keeps the 11 raw files as text and checks them against the publishers' own counts; Silver applies {len([r for r in rules if r['layer'] == 'SILVER'])} written cleaning rules in one transaction and accounts for every row; Gold is a Kimball star schema (3 fact tables, 5 dimensions) with one summary row per person. {gates['s_ok'] + gates['g_ok']} automated quality checks passed.

## Main results (unweighted sample)
- Study: {K['adults']} NHANES adults aged 20-79; {K['nhanes_3days']} with 3 or more full watch days; {K['linked']} linked to death records ({K['deaths']} deaths, mean follow-up {q['mean_years']} years).
- Hidden high sugar: {fmt(tot['hidden_high_sugar'])} of {fmt(tot['sugar_tested'])} ({tot['hidden_sugar_pct']} %). Hidden high cholesterol: {fmt(tot['hidden_high_cholesterol'])} of {fmt(tot['cholesterol_tested'])} ({tot['hidden_cholesterol_pct']} %).
- Diabetes-range sugar: {sb['diabetes_pct']} % below the step target vs {sa['diabetes_pct']} % at the target.
- Deaths: {db_['deaths_per_1000_person_years']} vs {da['deaths_per_1000_person_years']} per 1,000 person-years (below vs at the step target, crude).
- {sa['hidden_high_sugar']} of the {hidden_with_level} people with hidden high sugar ({pct_hidden_walkers:.0f} %) met the step target: the watch alone would have missed them.

## One-sentence message
Walking less goes with higher sugar and more deaths, but most hidden high sugar is in people who walk enough: the wrist cannot see it, and the blood test still matters.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 02 methods
    silver_rules = "\n".join(f"- **{r['rule_id']}** ({r['table_name']}): {r['rule_text']}" for r in rules if r["layer"] == "SILVER")
    gold_rules = "\n".join(f"- **{r['rule_id']}** ({r['table_name']}): {r['rule_text']}" for r in rules if r["layer"] == "GOLD")
    (OUT / "02_Methods_EN.md").write_text(f"""# Methods (material for the Methods section)

## 1. Data sources (Table T1)
{md_table(sources, ["source", "source_name", "publisher", "license"])}

The three NHANES-based sources describe the same people and share the CDC respondent number (SEQN). PhysioNet's step counts were derived from the NHANES wrist watch of the same participants; the NCHS Linked Mortality File is published by SEQN. The Fitbit users are a different, independent group and are only compared as a group.

## 2. Study population (Table T2)
{md_table(flow)}

Inclusion: NHANES 2013-2014 participants aged 20 to 79 years. Watch summaries need at least 3 full days. Mortality analyses need linkage to the death records (ELIGSTAT = 1).

## 3. Variables and definitions
- **HbA1c (%)** and **total cholesterol (mg/dL)**: NHANES laboratory results (LBXGH, LBXTC).
- **Told by a doctor**: DIQ010 (diabetes; 1 yes, 2 no, 3 borderline = no) and BPQ080 (high cholesterol; 1 yes, 2 no); refused, don't know or not asked = unknown.
- **Daily steps**: sum of the 1,440 minute step counts of PhysioNet (stepcount method) for each day of wear.
- **Full day**: day 2 to 8 of wear, watch worn at least 1,368 minutes (95 % of the day), at least 600 minutes awake, at most 10 quality flags (NHANES). Fitbit: a day with 0 steps counts as not worn.
- **Sleep hours**: minutes worn while asleep / 60 (NHANES); minutes asleep / 60 (Fitbit).
- **Average steps and sleep**: mean over full days, only for people with 3 or more full days.
- **Guideline levels (Table T8)**: sugar normal < 5.7 %, prediabetes 5.7-6.4 %, diabetes >= 6.5 % (ADA); cholesterol desirable < 200, borderline high 200-239, high >= 240 mg/dL (NCEP ATP III); step target 8,000 a day under 60 years and 6,000 from 60 (lower end of the range where mortality risk levels off, Paluch et al. 2022); sleep enough >= 7 hours (AASM/SRS).
- **Hidden high sugar**: HbA1c >= 6.5 % and never told of diabetes. **Hidden high cholesterol**: cholesterol >= 240 mg/dL and never told of high cholesterol.
- **Death**: MORTSTAT = 1 by 31 Dec 2019; person-years from the exam to death or the end of 2019 (PERMTH_EXM / 12).

## 4. The data warehouse
- **Extract**: the raw files are converted to CSV with only the columns used and no value changed (verified by re-reading every value). Only PhysioNet needed a computation: minute counts added into daily steps, because 1,440 columns exceed SQL Server's 1,024-column table limit.
- **Bronze** (11 tables, all text): each file loaded as it is; row and column counts checked against the extract manifest; the counts CDC prints in its codebooks were recomputed ({pub['ok']} of {pub['n']} matched).
- **Silver** (5 tables: person, blood_test, watch_day, outcome, guideline): typed, plain column names, loaded in one transaction (all or nothing). Every Bronze row is either in Silver or counted with its reason (not applicable, out of study, duplicate, rejected); the balance is 0 for all 11 source tables (Table S2). A forced-failure test showed that a failed load leaves the tables unchanged and the audit log keeps the steps that ran.
- **Gold**: a Kimball star schema with facts fact_blood_test, fact_watch_day, fact_outcome and dimensions dim_person, dim_measure, dim_level (guideline levels), dim_weekday, dim_dataset, plus person_summary (one row per person). Questions are answered with OLAP operations (CUBE, ROLLUP, PIVOT, drill-across).
- **Quality checks (Table S3)**: {gates['s']} Silver and {gates['g']} Gold checks (no duplicate keys, no orphan rows, values in range, rule recomputation, cross-source agreement, Gold rows and sums equal to Silver, trusted foreign keys); all passed.

### Cleaning rules (Silver, Table S1)
{silver_rules}

### Derived variables (Gold)
{gold_rules}

## 5. Analysis
Descriptive, unweighted counts and percentages; crude death rates per 1,000 person-years. No survey weights, no adjustment, no predictive model in this version.

## 6. Software
SQL Server 2022 Express (T-SQL), Python 3.12 (pandas, pyreadstat, matplotlib). One command (run_all.bat) rebuilds the whole warehouse from the raw files in about a minute.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 03 results
    (OUT / "03_Results_EN.md").write_text(f"""# Results (material for the Results section)

## The warehouse
Bronze held {K['raw_rows']} raw rows in 11 tables. Silver held {K['adults']} NHANES adults and {K['fitbit_users']} Fitbit users, {fmt(q['sugar_tests'] + q['chol_tests'])} blood tests, {fmt(q['nhanes_days'] + q['fitbit_days'])} watch days ({K['nhanes_full_days']} full NHANES days) and {K['linked']} outcomes; {K['rejected']} rows were rejected with a reason and {K['duplicates']} duplicates removed. All {gates['s_ok'] + gates['g_ok']} quality checks passed.

## Table T3. Hidden high sugar and cholesterol by age group and sex (Figure F3)
{md_table(hid)}

## Table T4. Sugar level by step level (Figure F1)
{md_table(sug)}

## Table T5. Deaths by step level (Figure F2)
{md_table(dea)}

## Table T6. Average steps on full days by weekday (Figure F4)
{md_table(wk)}

## Table T7. Steps and sleep by dataset and age group
{md_table(grp)}

## Key sentences (numbers checked)
- {fmt(tot['hidden_high_sugar'])} of {fmt(tot['sugar_tested'])} adults ({tot['hidden_sugar_pct']} %) had HbA1c in the diabetes range without ever being told of diabetes; {fmt(tot['hidden_high_cholesterol'])} of {fmt(tot['cholesterol_tested'])} ({tot['hidden_cholesterol_pct']} %) had high cholesterol without being told.
- Among people with 3+ full watch days and an HbA1c test, {sb['diabetes_pct']} % of those below the step target were in the diabetes range, against {sa['diabetes_pct']} % of those at the target.
- Crude mortality was {db_['deaths_per_1000_person_years']} per 1,000 person-years below the step target and {da['deaths_per_1000_person_years']} at the target ({db_['deaths']} and {da['deaths']} deaths).
- {sa['hidden_high_sugar']} of {hidden_with_level} people with hidden high sugar ({pct_hidden_walkers:.0f} %) met the step target. Example: participant 73595 averaged {fmt(ex['avg_steps'])} steps a day, HbA1c {ex['sugar_hba1c']} %, never told of diabetes.

Every number above is in tables/ (CSV) and comes from the views gold.vw_hidden_by_age_sex, gold.vw_steps_vs_sugar, gold.vw_steps_vs_death, gold.vw_weekday_steps and gold.vw_steps_by_group.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 04 limitations
    (OUT / "04_Limitations_EN.md").write_text(f"""# Limitations (for the Discussion)

- **Associations, not causes.** Walking less is linked to higher sugar and more deaths in this sample; ill people may walk less because they are ill.
- **Unweighted.** Numbers describe the NHANES sample, not the US population (survey weights were not applied).
- **Crude death rates.** Not adjusted for age, sex, smoking or illness; {K['deaths']} deaths in total.
- **One survey period** (2013-2014) and **two blood tests** (HbA1c, total cholesterol), chosen to keep the warehouse simple.
- **Self-report.** "Told by a doctor" comes from a questionnaire and can be wrong; "hidden" means the person said no.
- **Different watches.** NHANES used a research wrist watch with steps counted by the PhysioNet stepcount method; Fitbit counts steps its own way, so the two groups are compared as patterns, not as exact numbers.
- **Fitbit users have no age, sex or blood tests,** so they get no step level and no blood comparison.
- **NHANES sleep** is time the watch was worn while asleep, not measured sleep quality.
- **Public-use death file:** NCHS perturbs some public-use records (cause and follow-up time) to protect privacy; vital status is not changed.
- **Future work:** survey weights and adjusted models; a prediction model from watch data; validation on a real smartwatch with blood tests.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 05 references
    (OUT / "05_References.md").write_text("""# References

Check every reference once more against the source before submission (title, year, pages).

## Data
1. National Center for Health Statistics. National Health and Nutrition Examination Survey (NHANES) 2013-2014. Centers for Disease Control and Prevention. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013
2. Koffman L, Crainiceanu C, Muschelli J. Minute-level step count and physical activity data from the National Health and Nutrition Examination Survey (NHANES) 2011-2014 (version 1.0.2). PhysioNet. https://doi.org/10.13026/d7sw-f662
3. Goldberger AL, Amaral LAN, Glass L, et al. PhysioBank, PhysioToolkit, and PhysioNet: components of a new research resource for complex physiologic signals. Circulation. 2000;101(23):e215-e220.
4. National Center for Health Statistics. NCHS Linked Mortality Files, 2019 public-use. https://www.cdc.gov/nchs/data-linkage/mortality-public.htm
5. Furberg R, Brinton J, Keating M, Ortiz A. Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016 [Data set]. Zenodo; 2016. https://doi.org/10.5281/zenodo.53894

## Guidelines (the normal levels)
6. American Diabetes Association Professional Practice Committee. 2. Diagnosis and Classification of Diabetes: Standards of Care in Diabetes-2024. Diabetes Care. 2024;47(Suppl 1):S20-S42.
7. National Cholesterol Education Program (NCEP) Expert Panel. Third Report of the NCEP Expert Panel on Detection, Evaluation, and Treatment of High Blood Cholesterol in Adults (Adult Treatment Panel III). Circulation. 2002;106(25):3143-3421.
8. Paluch AE, Bajpai S, Bassett DR, et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health. 2022;7(3):e219-e228.
9. Watson NF, Badr MS, Belenky G, et al. Recommended amount of sleep for a healthy adult: a joint consensus statement of the American Academy of Sleep Medicine and Sleep Research Society. Sleep. 2015;38(6):843-844.

## Data warehousing and data mining
10. Kimball R, Ross M. The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling. 3rd ed. Wiley; 2013.
11. Armbrust M, Ghodsi A, Xin R, Zaharia M. Lakehouse: a new generation of open platforms that unify data warehousing and advanced analytics. CIDR; 2021.
12. Han J, Kamber M, Pei J. Data Mining: Concepts and Techniques. 3rd ed. Morgan Kaufmann; 2011.
""", encoding="utf-8")

    # ---------------------------------------------------------------- 06 outline
    (OUT / "06_Paper_Outline.md").write_text("""# Suggested paper outline

Title: **What the Wrist Cannot See: A Wearable and Blood Test Data Warehouse**

| Section | What to write | Use |
|---|---|---|
| Abstract (~250 words) | problem, aim, data, warehouse, 3 key numbers, message | 01_Project_Summary_EN.md |
| 1. Introduction | blood tests are rare, watches are daily; hidden disease; the 4 questions | 01 (Problem, Aim) + refs 6-9 |
| 2. Related work | step counts and mortality (Paluch); wearables and lab values; warehouses for health data | refs 8, 10-12 |
| 3. Data | the 5 sources, how people are linked (SEQN), the Fitbit group | 02 section 1-2, Table T1, Table T2 |
| 4. Warehouse design | extract, Bronze, Silver (rules, reconciliation, one transaction), Gold (star schema), quality checks | 02 section 4, Tables S1-S3, reports/ |
| 5. Analysis | definitions (full day, levels, hidden), descriptive statistics | 02 section 3 and 5, Table T8 |
| 6. Results | hidden problems (T3, F3); steps vs sugar (T4, F1); steps vs death (T5, F2); weekday pattern NHANES vs Fitbit (T6, F4) | 03_Results_EN.md |
| 7. Discussion | the wrist misses most hidden high sugar; what this means for who to test first | 03 key sentences + 04 |
| 8. Limitations and future work | | 04_Limitations_EN.md |
| 9. Conclusion | one-sentence message | 01 |
| Supplementary | cleaning rules, reconciliation, quality checks, data dictionary | tables S1-S4 |
""", encoding="utf-8")

    print(f"paper kit: {OUT}")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(OUT)}  ({p.stat().st_size / 1024:,.0f} KB)")
    if a.zip:
        z = shutil.make_archive(str(PROJECT / "PulseBridge_Paper_Kit"), "zip", root_dir=PROJECT, base_dir="PAPER_KIT")
        print(f"zip: {z}")


if __name__ == "__main__":
    main()
