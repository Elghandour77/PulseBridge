"""PulseBridge Simple reports: Bronze, Silver, Gold and the data journey, each in English (.html, .md) and Arabic (_ar.html).

    python 3_reports/reports.py [--server localhost\\SQLEXPRESS]

Every number is a query on pulsebridge_simple (or, in the data journey, a value read from the original file).
"""
import argparse, datetime as dt, sys, zipfile
from pathlib import Path

import pandas as pd
import pyreadstat

HERE = Path(__file__).resolve().parent
SIMPLE = HERE.parent
PROJECT = SIMPLE.parent
sys.path.insert(0, str(HERE))
import render as R   # noqa: E402
from render import DB, H, P, T, KV, TILES, NOTE, UL, PRE, BARS, n, to_html, to_md   # noqa: E402

L = R.L
LANDING = Path(r"C:\PulseBridgeData\simple_landing")
INBOX = PROJECT / "data" / "inbox"
OUT = SIMPLE / "reports"
R.COL_AR.update({
    "landing_file": "ملف الـ CSV", "source": "المصدر", "source_name": "المصدر", "publisher": "الناشر", "link": "الرابط", "page_link": "الرابط",
    "license": "الترخيص", "what_we_use": "ناخد منه إيه", "rows": "الصفوف", "manifest_rows": "صفوف الـ manifest", "columns": "الأعمدة",
    "meaning": "المعنى", "layer": "الطبقة", "silver_table": "جدول Silver", "not_applicable": "مش منطبق", "out_of_study": "برا الدراسة",
    "not_applicable_means": "مش منطبق يعني", "rule_text": "القاعدة بكلام بسيط", "check_text": "الفحص", "contents": "فيه إيه",
    "person_id": "الشخص", "test": "التحليل", "unit": "الوحدة", "record_key": "المفتاح", "steps": "الخطوات", "export_file": "ملف التصدير",
    "ActivityDate": "التاريخ", "TotalSteps": "الخطوات", "kept": "اتحفظ؟", "full_days": "أيام كاملة", "avg_steps": "متوسط الخطوات",
    "steps_level": "مستوى الخطوات", "avg_sleep_hours": "متوسط النوم", "sleep_level": "مستوى النوم", "sugar_hba1c": "السكر HbA1c",
    "sugar_level": "مستوى السكر", "cholesterol": "الكوليسترول", "cholesterol_level": "مستوى الكوليسترول", "told_diabetes": "قالوله سكر؟",
    "told_high_cholesterol": "قالوله كوليسترول عالي؟", "hidden_high_sugar": "سكر مخفي", "hidden_high_cholesterol": "كوليسترول مخفي",
    "died": "توفي", "years_followed": "سنين المتابعة", "dataset": "مجموعة البيانات", "role": "الدور", "fact_table": "جدول الحقائق",
    "measure": "المقياس", "level": "المستوى", "weekday": "يوم الأسبوع", "sugar_tested": "عملوا تحليل سكر", "hidden_sugar_pct": "% سكر مخفي",
    "cholesterol_tested": "عملوا تحليل كوليسترول", "hidden_cholesterol_pct": "% كوليسترول مخفي", "normal": "طبيعي", "prediabetes": "ما قبل السكر",
    "diabetes": "سكر", "diabetes_pct": "% سكر", "died_pct": "% توفي", "Sunday": "الأحد", "Monday": "الإثنين", "Tuesday": "الثلاثاء",
    "Wednesday": "الأربعاء", "Thursday": "الخميس", "Friday": "الجمعة", "Saturday": "السبت", "day_no": "اليوم", "sleep_hours": "ساعات النوم",
    "worn_hours": "ساعات لبس الساعة", "full_day": "يوم كامل", "value": "القيمة", "action": "الإجراء", "rows_count": "الصفوف", "step": "الخطوة",
    "stage": "المرحلة", "where": "فين", "format": "الشكل", "what_happens": "إيه اللي بيحصل", "age_group": "الفئة العمرية", "sex": "الجنس",
    "people": "الأشخاص", "deaths": "الوفيات", "item": "البند", "before_failure": "قبل الفشل", "after_failure": "بعد الفشل"})


def gate_rows(db, layer):
    b = db.val(f"SELECT TOP (1) CAST(batch_id AS VARCHAR(36)) FROM audit.quality_gate WHERE layer = '{layer}' ORDER BY gate_row DESC")
    rows = db.rows("SELECT gate_id, IIF(passed = 1, 'PASS', 'FAIL') AS result, check_text, expected, actual FROM audit.quality_gate WHERE batch_id = ? AND layer = ? ORDER BY gate_row", b, layer)
    return rows, sum(1 for r in rows if r["result"] == "PASS")


def dictionary(db, layer):
    return db.rows("SELECT table_name, column_name, data_type, meaning FROM audit.vw_dictionary WHERE layer = ? ORDER BY table_name, column_id", layer)


def latest(db, layer):
    return db.val(f"SELECT TOP (1) CAST(batch_id AS VARCHAR(36)) FROM audit.load_log WHERE layer = '{layer}' AND status = 'SUCCESS' ORDER BY load_id DESC")


# ------------------------------------------------------------------------------------------------ Bronze
def bronze(db):
    b = latest(db, "BRONZE")
    prev = db.val("""SELECT CAST(batch_id AS VARCHAR(36)) FROM (SELECT batch_id, MAX(load_id) AS m FROM audit.load_log WHERE layer = 'BRONZE' GROUP BY batch_id) x
                     ORDER BY m DESC OFFSET 1 ROWS FETCH NEXT 1 ROWS ONLY""")
    files = db.rows("""SELECT f.landing_file, f.bronze_table, f.source_id AS source, m.row_count AS manifest_rows, l.rows_loaded AS rows, m.column_count AS columns,
                       l.status, f.contents FROM meta.landing_file f JOIN audit.extract_manifest m ON m.landing_file = f.landing_file
                       JOIN audit.load_log l ON l.batch_id = ? AND l.table_name = f.bronze_table ORDER BY f.load_order""", b)
    srcs = db.rows("SELECT source_id AS source, source_name, publisher, link AS page_link, license, what_we_use FROM meta.source")
    pub = db.rows("SELECT cdc_file, variable, code, description, published_count, bronze_count, IIF(matched = 1, 'MATCH', 'MISMATCH') AS result FROM audit.publisher_check WHERE batch_id = ? ORDER BY cdc_file, variable, code", b)
    idem = db.rows("""SELECT a.table_name, p.rows_loaded AS previous_run_rows, a.rows_loaded AS latest_run_rows, IIF(a.rows_loaded = p.rows_loaded, 'IDENTICAL', 'CHANGED') AS result
                      FROM audit.load_log a LEFT JOIN audit.load_log p ON p.batch_id = ? AND p.table_name = a.table_name WHERE a.batch_id = ? ORDER BY a.load_id""", prev, b)
    total = sum(r["rows"] for r in files)
    ncols = sum(r["columns"] for r in files)
    ok = sum(1 for r in pub if r["result"] == "MATCH")
    blocks = [H("summary", L("Summary", "الملخص"), L("The raw data of 5 sources, loaded exactly as it arrived. Nothing is cleaned here.",
                                                    "البيانات الخام من 5 مصادر، متحملة زي ما وصلت بالظبط. مفيش أي تنضيف هنا.")),
              TILES([(L("sources", "مصادر"), "5", "CDC, PhysioNet, NCHS, Fitbit, guidelines"), (L("files = tables", "ملفات = جداول"), str(len(files)), L("one table per file", "جدول لكل ملف")),
                     (L("rows", "صفوف"), n(total), L("all text", "كلها نص")), (L("columns", "أعمدة"), str(ncols), L("only the ones we use", "اللي بنستخدمه بس")),
                     (L("CDC counts matched", "أرقام CDC المطابقة"), f"{ok} / {len(pub)}", L("codebook lines", "سطور الـ codebook")),
                     (L("loaded twice", "اتحمّل مرتين"), f"{sum(1 for r in idem if r['result'] == 'IDENTICAL')} / {len(idem)}", L("same counts", "نفس الأعداد"))]),
              H("sources", L("The 5 sources", "المصادر الخمسة")),
              T(["source", "source_name", "publisher", "page_link", "license", "what_we_use"], srcs, mono={"source"}),
              H("files", L("The 11 files", "الـ 11 ملف"), L("Each file becomes one Bronze table. Rows and columns are checked against the manifest written by the extract step.",
                                                            "كل ملف بقى جدول Bronze. عدد الصفوف والأعمدة متراجع على الـ manifest اللي كتبته خطوة الاستخراج.")),
              T(["landing_file", "bronze_table", "source", "rows", "manifest_rows", "columns", "status", "contents"], files,
                numeric={"rows", "manifest_rows", "columns"}, mono={"landing_file", "bronze_table"}, status={"status"}),
              H("columns", L("What every column means", "معنى كل عمود"), L("Bronze keeps the publishers' own column names; this is what each one means.",
                                                                          "Bronze بيحتفظ بأسماء الأعمدة زي ما الناشر كتبها؛ وده معنى كل واحد.")),
              T(["table_name", "column_name", "meaning"], [r for r in dictionary(db, "bronze")], mono={"column_name"}),
              H("publisher", L("Checked against CDC", "متراجع على CDC"), L("CDC prints how many people gave each answer. Our Bronze counts the same.",
                                                                          "CDC بتنشر كام شخص جاوب كل إجابة. واحنا عدّينا نفس الحاجة في Bronze.")),
              NOTE("proof", L(f"{ok} of {len(pub)} published counts match Bronze exactly.", f"{ok} من {len(pub)} رقم منشور مطابقين لـ Bronze بالظبط.")),
              T(["cdc_file", "variable", "code", "description", "published_count", "bronze_count", "result"], pub,
                numeric={"published_count", "bronze_count"}, mono={"variable", "code"}, status={"result"}),
              H("twice", L("Loaded twice, same result", "اتحمّل مرتين، نفس النتيجة"), L("Running the load again does not add rows: each table is emptied first.",
                                                                                     "تشغيل التحميل تاني مابيزوّدش صفوف: كل جدول بيتفضى الأول.")),
              T(["table_name", "previous_run_rows", "latest_run_rows", "result"], idem, numeric={"previous_run_rows", "latest_run_rows"}, mono={"table_name"}, status={"result"})]
    return blocks, b


# ------------------------------------------------------------------------------------------------ Silver
def silver(db):
    b = latest(db, "SILVER")
    counts = {r["table_name"]: r["rows_loaded"] for r in db.rows("SELECT table_name, rows_loaded FROM audit.load_log WHERE batch_id = ?", b)}
    rec = db.rows("SELECT * FROM audit.vw_reconciliation ORDER BY ord")
    gates, gok = gate_rows(db, "SILVER")
    rules = db.rows("""SELECT r.rule_id, r.table_name, r.rule_text, r.action,
                       (SELECT STRING_AGG(CAST(FORMAT(e.rows_count, 'N0') AS NVARCHAR(MAX)), ' + ') FROM audit.event_log e WHERE e.batch_id = ? AND e.rule_id = r.rule_id) AS rows_this_run
                       FROM meta.cleaning_rule r WHERE r.layer = 'SILVER' ORDER BY r.rule_id""", b)
    rej = db.rows("SELECT bronze_table, rule_id, reason, COUNT(*) AS rows FROM silver.reject_log GROUP BY bronze_table, rule_id, reason")
    rej_ex = db.rows("SELECT TOP (3) bronze_table, record_key, rule_id, reason, raw_value FROM silver.reject_log ORDER BY reject_id")
    dup_id = db.val("SELECT TOP (1) Id FROM bronze.fitbit_daily_steps GROUP BY Id, ActivityDate HAVING COUNT(*) > 1 ORDER BY Id")
    dup = db.rows(f"""SELECT b.Id, b.ActivityDate, b.TotalSteps, b.export_file,
                      IIF(EXISTS (SELECT 1 FROM silver.watch_day w WHERE w.person_id = CONCAT('FITBIT-', b.Id) AND w.activity_date = TRY_PARSE(b.ActivityDate AS DATE USING 'en-US')
                                  AND w.steps = CAST(b.TotalSteps AS INT)), 'yes', 'no') AS kept
                      FROM bronze.fitbit_daily_steps b WHERE b.Id = '{dup_id}' AND b.ActivityDate IN
                      (SELECT ActivityDate FROM bronze.fitbit_daily_steps WHERE Id = '{dup_id}' GROUP BY ActivityDate HAVING COUNT(*) > 1) ORDER BY b.export_file""")
    fb = db.val("SELECT TOP (1) CAST(batch_id AS VARCHAR(36)) FROM audit.load_log WHERE layer = 'SILVER' AND status = 'FAILED' ORDER BY load_id DESC")
    fail_ev = db.rows("SELECT step_no, table_name, action, rule_id, rows_count, status, detail FROM audit.event_log WHERE batch_id = ? ORDER BY step_no", fb) if fb else []
    people = db.one("SELECT SUM(IIF(dataset = 'NHANES', 1, 0)) AS nh, SUM(IIF(dataset = 'FITBIT', 1, 0)) AS fb FROM silver.person")
    bars = [{"table_name": r["bronze_table"], "bronze_rows": r["bronze_rows"], "silver_rows": r["silver_rows"], "rejected": r["rejected"],
             "duplicates": r["duplicates"], "other": r["not_applicable"] + r["out_of_study"]} for r in rec]
    blocks = [H("summary", L("Summary", "الملخص"), L("The raw data made clean and typed, with plain column names, in one transaction.",
                                                    "البيانات الخام بقت نضيفة وبأنواع صح وبأسماء أعمدة واضحة، في transaction واحدة.")),
              TILES([(L("people", "أشخاص"), n(counts.get("silver.person")), L(f"{n(people['nh'])} NHANES + {n(people['fb'])} Fitbit", f"{n(people['nh'])} NHANES + {n(people['fb'])} Fitbit")),
                     (L("blood tests", "تحاليل دم"), n(counts.get("silver.blood_test")), L("sugar and cholesterol", "سكر وكوليسترول")),
                     (L("watch days", "أيام ساعة"), n(counts.get("silver.watch_day")), L("steps and sleep", "خطوات ونوم")),
                     (L("rejected rows", "صفوف مرفوضة"), n(counts.get("silver.reject_log")), L("each with a reason", "كل واحد بسببه")),
                     (L("quality gates", "فحوص الجودة"), f"{gok} / {len(gates)}", L("passed", "نجحت")),
                     (L("balance", "الفرق"), "0" if all(r["balance"] == 0 for r in rec) else "NOT 0", L(f"in all {len(rec)} tables", f"في الـ {len(rec)} جداول"))]),
              H("tables", L("The 5 Silver tables", "جداول Silver الخمسة")),
              UL([L("person: one row per person (NHANES adults 20-79 and the Fitbit users)", "person: صف لكل شخص (بالغين NHANES من 20 لـ 79 ومستخدمي Fitbit)"),
                  L("blood_test: one row per person and test (sugar_hba1c, cholesterol)", "blood_test: صف لكل شخص وتحليل (السكر HbA1c والكوليسترول)"),
                  L("watch_day: one row per person and day of wear (steps, sleep hours, hours worn, full day or not)", "watch_day: صف لكل شخص ويوم لبس (الخطوات، ساعات النوم، ساعات اللبس، يوم كامل ولا لأ)"),
                  L("outcome: alive or died by 2019, and the months followed (NHANES)", "outcome: عايش ولا توفي لحد 2019، وشهور المتابعة (NHANES)"),
                  L("guideline: what counts as normal, from 4 published guidelines", "guideline: إيه اللي يعتبر طبيعي، من 4 إرشادات منشورة")]),
              H("rules", L("The rules", "القواعد"), L("Every rule in plain words, and how many rows it touched in this run.", "كل قاعدة بكلام بسيط، وكام صف لمستها في التشغيل ده.")),
              T(["rule_id", "table_name", "rule_text", "action", "rows_this_run"], rules, mono={"rule_id", "rows_this_run"}),
              H("reconciliation", L("Every row accounted for", "كل صف متحسوب"), L("Bronze rows = Silver rows + not applicable + out of study + duplicates + rejected. The balance is 0 everywhere.",
                                                                               "صفوف Bronze = صفوف Silver + مش منطبق + برا الدراسة + مكرر + مرفوض. والفرق صفر في كل جدول.")),
              BARS(bars),
              T(["bronze_table", "silver_table", "bronze_rows", "silver_rows", "not_applicable", "out_of_study", "duplicates", "rejected", "balance", "not_applicable_means"], rec,
                numeric={"bronze_rows", "silver_rows", "not_applicable", "out_of_study", "duplicates", "rejected", "balance"}, mono={"bronze_table"}),
              H("rejects", L("Rejected rows and duplicates", "الصفوف المرفوضة والمكررة")),
              T(["bronze_table", "rule_id", "reason", "rows"], rej, numeric={"rows"}, mono={"rule_id"}),
              T(["bronze_table", "record_key", "rule_id", "reason", "raw_value"], rej_ex, mono={"record_key", "raw_value"},
                caption=L("Examples from silver.reject_log", "أمثلة من silver.reject_log")),
              T(["Id", "ActivityDate", "TotalSteps", "export_file", "kept"], dup, numeric={"TotalSteps"}, status={"kept"}, mono={"Id"},
                caption=L("A real duplicate (rule W4): the same Fitbit user and date in both exports. The older export stopped in the middle of the day, so the newer copy is kept.",
                          "تكرار حقيقي (القاعدة W4): نفس مستخدم Fitbit ونفس اليوم في ملفين التصدير. ملف التصدير القديم وقف في نص اليوم، فاتحفظت النسخة الأحدث.")),
              H("gates", L("Quality gates", "فحوص الجودة"), L("Recomputed from the tables after the load.", "بتتحسب تاني من الجداول بعد التحميل.")),
              T(["gate_id", "result", "check_text", "expected", "actual"], gates, mono={"gate_id"}, status={"result"}),
              H("rollback", L("Rollback demo", "عرض التراجع (Rollback)"), L("The load was stopped on purpose after two tables. Everything was undone; the audit still shows the steps that ran.",
                                                                          "التحميل اتوقف عن قصد بعد جدولين. كل حاجة اترجعت، وبرضه السجل بيوضح الخطوات اللي اتعملت.")),
              T(["step_no", "table_name", "action", "rule_id", "rows_count", "status", "detail"], fail_ev, numeric={"rows_count"}, mono={"table_name", "rule_id"}, status={"status"}),
              H("dictionary", L("What every column means", "معنى كل عمود")),
              T(["table_name", "column_name", "data_type", "meaning"], dictionary(db, "silver"), mono={"column_name", "data_type"})]
    return blocks, b


# ------------------------------------------------------------------------------------------------ Gold
def gold(db):
    b = latest(db, "GOLD")
    gates, gok = gate_rows(db, "GOLD")
    tabs = db.rows("""SELECT t.name AS table_name, CASE WHEN t.name LIKE 'dim[_]%' THEN 'dimension' WHEN t.name LIKE 'fact[_]%' THEN 'fact' ELSE 'summary' END AS role,
                      (SELECT SUM(p.rows) FROM sys.partitions p WHERE p.object_id = t.object_id AND p.index_id IN (0, 1)) AS rows,
                      (SELECT COUNT(*) FROM sys.columns c WHERE c.object_id = t.object_id) AS columns
                      FROM sys.tables t WHERE SCHEMA_NAME(t.schema_id) = 'gold' ORDER BY CASE WHEN t.name LIKE 'fact[_]%' THEN 1 WHEN t.name LIKE 'dim[_]%' THEN 2 ELSE 3 END, t.name""")
    hid = db.rows("SELECT * FROM gold.vw_hidden_by_age_sex ORDER BY CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group, CASE sex WHEN 'all' THEN 9 ELSE 1 END, sex")
    tot = next(r for r in hid if r["age_group"] == "all ages" and r["sex"] == "all")
    sug = db.rows("SELECT * FROM gold.vw_steps_vs_sugar ORDER BY steps_level DESC")
    dea = db.rows("SELECT * FROM gold.vw_steps_vs_death ORDER BY steps_level DESC")
    wk = db.rows("SELECT * FROM gold.vw_weekday_steps ORDER BY dataset DESC")
    grp = db.rows("SELECT * FROM gold.vw_steps_by_group ORDER BY CASE dataset WHEN 'all' THEN 9 ELSE 1 END, dataset DESC, CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group")
    ex = db.one("""SELECT TOP (1) * FROM gold.person_summary WHERE hidden_high_sugar = 1 AND full_days >= 3 AND died IS NOT NULL AND cholesterol IS NOT NULL ORDER BY person_id""")
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    s_below = next((r for r in sug if r["steps_level"] == "below_target"), {})
    s_at = next((r for r in sug if r["steps_level"] == "at_target"), {})
    d_below = next((r for r in dea if r["steps_level"] == "below_target"), {})
    d_at = next((r for r in dea if r["steps_level"] == "at_target"), {})
    card = [{"item": k, "value": R.fmt(v)} for k, v in ex.items() if k not in ("person_key",)]
    blocks = [H("summary", L("Summary", "الملخص"), L("A star schema built from Silver: facts (the numbers) around dimensions (who, what, when, which data), and one summary row per person.",
                                                    "Star schema مبني من Silver: جداول حقائق (الأرقام) حوالين أبعاد (مين، إيه، إمتى، أنهي بيانات)، وصف ملخص لكل شخص.")),
              TILES([(L("people", "أشخاص"), n(db.val("SELECT COUNT(*) FROM gold.dim_person")), "dim_person"),
                     (L("fact rows", "صفوف حقائق"), n(sum(r["rows"] for r in tabs if r["role"] == "fact")), L("3 fact tables", "3 جداول حقائق")),
                     (L("dimensions", "أبعاد"), str(sum(1 for r in tabs if r["role"] == "dimension")), L("who, what, when, which data", "مين، إيه، إمتى، أنهي بيانات")),
                     (L("quality gates", "فحوص الجودة"), f"{gok} / {len(gates)}", L("Gold = Silver", "Gold = Silver")),
                     (L("hidden high sugar", "سكر مخفي"), n(tot["hidden_high_sugar"]), L(f"of {n(tot['sugar_tested'])} tested", f"من {n(tot['sugar_tested'])} عملوا التحليل")),
                     (L("hidden high cholesterol", "كوليسترول مخفي"), n(tot["hidden_high_cholesterol"]), L(f"of {n(tot['cholesterol_tested'])} tested", f"من {n(tot['cholesterol_tested'])} عملوا التحليل"))]),
              H("star", L("The star schema", "الـ Star schema"), L("Each fact table holds numbers; the dimensions around it say who, what, when and which data.",
                                                                  "كل جدول حقائق فيه أرقام؛ والأبعاد اللي حواليه بتقول مين، وإيه، وإمتى، وأنهي بيانات.")),
              T(["fact_table", "person", "measure", "level", "weekday", "dataset"], db.rows("SELECT * FROM gold.vw_bus_matrix ORDER BY fact_table"), mono={"fact_table"},
                caption=L("Bus matrix, read from the foreign keys (X = the fact uses that dimension)", "الـ Bus matrix، مقروءة من الـ foreign keys (X = جدول الحقائق بيستخدم البُعد ده)")),
              T(["table_name", "role", "rows", "columns"], tabs, numeric={"rows", "columns"}, mono={"table_name"}),
              H("gates", L("Quality gates: Gold says what Silver says", "فحوص الجودة: Gold بيقول اللي Silver بيقوله")),
              T(["gate_id", "result", "check_text", "expected", "actual"], gates, mono={"gate_id"}, status={"result"}),
              H("questions", L("The questions Gold answers", "الأسئلة اللي Gold بيجاوب عليها"), L("All numbers are counts of the study sample, not of the whole US population.",
                                                                                               "كل الأرقام عدّ لعينة الدراسة، مش لكل سكان أمريكا.")),
              T(["age_group", "sex", "sugar_tested", "hidden_high_sugar", "hidden_sugar_pct", "cholesterol_tested", "hidden_high_cholesterol", "hidden_cholesterol_pct"], hid,
                numeric={"sugar_tested", "hidden_high_sugar", "hidden_sugar_pct", "cholesterol_tested", "hidden_high_cholesterol", "hidden_cholesterol_pct"},
                caption=L("1. Who has a hidden problem? (CUBE: every age group and sex) Hidden = the blood test is high and no doctor ever said so",
                          "1. مين عنده مشكلة مخفية؟ (CUBE: كل فئة عمرية وجنس) مخفي = التحليل عالي ومفيش دكتور قاله")),
              T(["steps_level", "people", "normal", "prediabetes", "diabetes", "diabetes_pct", "hidden_high_sugar"], sug,
                numeric={"people", "normal", "prediabetes", "diabetes", "diabetes_pct", "hidden_high_sugar"},
                caption=L("2. Do people who walk less have higher sugar? (drill-across: watch facts to blood facts)", "2. اللي بيمشوا أقل السكر عندهم أعلى؟ (drill-across: من حقائق الساعة لحقائق الدم)")),
              NOTE("attention", L(f"{s_below.get('diabetes_pct')} % of people below the step target have sugar in the diabetes range, against {s_at.get('diabetes_pct')} % of people at the target.",
                                  f"{s_below.get('diabetes_pct')}% من اللي تحت هدف الخطوات السكر عندهم في نطاق السكري، قصاد {s_at.get('diabetes_pct')}% من اللي عند الهدف.")),
              T(["steps_level", "people", "deaths", "died_pct", "person_years", "deaths_per_1000_person_years"], dea,
                numeric={"people", "deaths", "died_pct", "person_years", "deaths_per_1000_person_years"},
                caption=L("3. Do people who walk less die sooner? (drill-across: watch facts to outcome facts)", "3. اللي بيمشوا أقل بيتوفوا أبدر؟ (drill-across: من حقائق الساعة لحقائق النتيجة)")),
              NOTE("attention", L(f"{d_below.get('deaths_per_1000_person_years')} deaths per 1,000 person-years below the step target, against {d_at.get('deaths_per_1000_person_years')} at the target. "
                                  "Raw counts: age, illness and other causes are not taken out.",
                                  f"{d_below.get('deaths_per_1000_person_years')} وفاة لكل 1,000 شخص-سنة تحت هدف الخطوات، قصاد {d_at.get('deaths_per_1000_person_years')} عند الهدف. "
                                  "أرقام خام: السن والمرض والأسباب التانية مش متشالة.")),
              T(["dataset"] + days, wk, numeric=set(days),
                caption=L("4. Average steps by day of the week, NHANES and real Fitbit users side by side (PIVOT)", "4. متوسط الخطوات حسب يوم الأسبوع، NHANES ومستخدمي Fitbit الحقيقيين جنب بعض (PIVOT)")),
              T(["dataset", "age_group", "people", "avg_steps", "avg_sleep_hours"], grp, numeric={"people", "avg_steps", "avg_sleep_hours"},
                caption=L("5. Steps and sleep by dataset, then age group, then all (ROLLUP)", "5. الخطوات والنوم حسب مجموعة البيانات، ثم الفئة العمرية، ثم الكل (ROLLUP)")),
              H("person", L("One person, one row", "شخص واحد في صف واحد"), L("gold.person_summary: everything about one person that the questions use.",
                                                                            "gold.person_summary: كل حاجة عن الشخص اللي الأسئلة بتستخدمها.")),
              T(["item", "value"], card, mono={"item"}),
              H("limits", L("What to keep in mind", "حاجات لازم تتاخد في الاعتبار")),
              UL([L("The numbers describe the study sample; they are not weighted to the US population.", "الأرقام بتوصف عينة الدراسة؛ مش موزونة على سكان أمريكا."),
                  L("NHANES steps come from a wrist research watch (counted by the PhysioNet stepcount method) and Fitbit steps from Fitbit's own method: compare them with care.",
                    "خطوات NHANES جاية من ساعة معصم بحثية (اتعدّت بطريقة stepcount بتاعة PhysioNet)، وخطوات Fitbit من طريقة Fitbit نفسها: قارنهم بحذر."),
                  L("Fitbit users have no age, so they get no steps level (the target depends on age).", "مستخدمي Fitbit مالهمش سن، فمالهمش مستوى خطوات (الهدف بيعتمد على السن)."),
                  L("NHANES sleep = hours the watch was worn while asleep.", "النوم في NHANES = الساعات اللي الساعة كانت ملبوسة فيها والشخص نايم."),
                  L("Death numbers are raw: age and illness are not taken out.", "أرقام الوفاة خام: السن والمرض مش متشالين.")]),
              H("dictionary", L("What every column means", "معنى كل عمود")),
              T(["table_name", "column_name", "data_type", "meaning"], dictionary(db, "gold"), mono={"column_name", "data_type"})]
    return blocks, b


# ------------------------------------------------------------------------------------------------ data journey
def xpt(name, cols, seqn):
    df, _ = pyreadstat.read_xport(str(INBOX / "cdc" / f"{name}.XPT"), usecols=cols)
    df = df[df["SEQN"] == seqn]
    return [{k: (int(v) if k == "SEQN" else (None if pd.isna(v) else v)) for k, v in r.items()} for r in df.to_dict("records")]


def csv_lines(fname, key, values):
    lines = (LANDING / fname).read_text(encoding="utf-8").splitlines()
    keep = {str(v) for v in values}
    return "\n".join([lines[0]] + [l for l in lines[1:] if l.split(",", 1)[0] in keep and (key is None or key(l))])


def journey(db):
    ex = db.one("""SELECT TOP (1) s.person_id, p.original_id FROM gold.person_summary s JOIN silver.person p ON p.person_id = s.person_id
                   WHERE s.hidden_high_sugar = 1 AND s.full_days >= 3 AND s.died IS NOT NULL AND s.cholesterol IS NOT NULL ORDER BY s.person_id""")
    pid, seqn = ex["person_id"], int(ex["original_id"])
    fid = db.val("SELECT TOP (1) Id FROM bronze.fitbit_daily_steps GROUP BY Id, ActivityDate HAVING COUNT(*) > 1 ORDER BY Id")
    fdate = db.val("SELECT TOP (1) ActivityDate FROM bronze.fitbit_daily_steps WHERE Id = ? GROUP BY ActivityDate HAVING COUNT(*) > 1", fid)
    c = db.one("""SELECT (SELECT SUM(row_count) FROM audit.extract_manifest) AS csv_rows,
                         (SELECT SUM(rows_loaded) FROM audit.load_log WHERE batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'BRONZE' ORDER BY load_id DESC)) AS bronze_rows,
                         (SELECT COUNT(*) FROM silver.person) + (SELECT COUNT(*) FROM silver.blood_test) + (SELECT COUNT(*) FROM silver.watch_day) + (SELECT COUNT(*) FROM silver.outcome) AS silver_rows,
                         (SELECT COUNT(*) FROM gold.fact_blood_test) + (SELECT COUNT(*) FROM gold.fact_watch_day) + (SELECT COUNT(*) FROM gold.fact_outcome) AS fact_rows""")
    stages = [{"step": "0", "stage": L("Raw files", "الملفات الخام"), "where": "data\\inbox",
               "what_happens": L("Downloaded from the 5 sources, never edited", "اتنزلت من المصادر الخمسة، ومحدش بيعدلها"), "rows": L("XPT, .dat, .csv.xz, .zip", "XPT و .dat و .csv.xz و .zip")},
              {"step": "1", "stage": "CSV", "where": "C:\\PulseBridgeData\\simple_landing",
               "what_happens": L("Only the columns we use, values unchanged; PhysioNet minutes added into steps per day", "الأعمدة اللي بنستخدمها بس، والقيم زي ما هي؛ ودقايق PhysioNet اتجمعت لخطوات اليوم"), "rows": n(c["csv_rows"])},
              {"step": "2", "stage": "Bronze", "where": "bronze.*", "what_happens": L("Each CSV in its own table, as text, checked against the manifest and CDC", "كل CSV في جدول لوحده كنص، ومتراجع على الـ manifest و CDC"), "rows": n(c["bronze_rows"])},
              {"step": "3", "stage": "Silver", "where": "silver.*", "what_happens": L("Clean, typed, plain names; out-of-study rows counted, bad rows rejected with a reason", "نضيف، بأنواع صح، وأسماء واضحة؛ اللي برا الدراسة اتعدّ، والغلط اترفض بسببه"), "rows": n(c["silver_rows"])},
              {"step": "4", "stage": "Gold", "where": "gold.*", "what_happens": L("Star schema: facts with keys to the dimensions, one summary row per person", "Star schema: حقائق بمفاتيح للأبعاد، وصف ملخص لكل شخص"), "rows": n(c["fact_rows"]) + L(" fact rows", " صف حقائق")}]
    zips = sorted((INBOX / "fitbit").glob("*.zip"))
    fit_raw = []
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            for m in zf.namelist():
                if m.endswith("dailyActivity_merged.csv"):
                    d = pd.read_csv(zf.open(m), dtype=str)
                    for r in d[(d.Id == str(fid)) & (d.ActivityDate == fdate)][["Id", "ActivityDate", "TotalSteps", "SedentaryMinutes"]].to_dict("records"):
                        fit_raw.append({**r, "export_file": z.name})
    blocks = [H("steps", L("The steps, in order", "الخطوات بالترتيب")),
              T(["step", "stage", "where", "what_happens", "rows"], stages, mono={"where"}),
              H("nhanes", L(f"Trace 1: one NHANES person ({pid})", f"التتبع 1: شخص واحد من NHANES ({pid})"),
                L("Their age and sex, their sugar test and their answer to the doctor question, from the original file to Gold.",
                  "سنه وجنسه، وتحليل السكر بتاعه، وإجابته على سؤال الدكتور، من الملف الأصلي لحد Gold.")),
              T(["SEQN", "RIAGENDR", "RIDAGEYR"], xpt("DEMO_H", ["SEQN", "RIAGENDR", "RIDAGEYR"], seqn), mono={"SEQN"},
                caption=L("0. data\\inbox\\cdc\\DEMO_H.XPT (CDC): numbers with CDC codes, 1 = male", "0. الملف data\\inbox\\cdc\\DEMO_H.XPT (CDC): أرقام بأكواد CDC، و 1 = ذكر")),
              T(["SEQN", "LBXGH"], xpt("GHB_H", ["SEQN", "LBXGH"], seqn), mono={"SEQN"}, caption="0. data\\inbox\\cdc\\GHB_H.XPT"),
              T(["SEQN", "DIQ010"], xpt("DIQ_H", ["SEQN", "DIQ010"], seqn), mono={"SEQN"},
                caption=L("0. data\\inbox\\cdc\\DIQ_H.XPT: 2 = a doctor never said diabetes", "0. الملف data\\inbox\\cdc\\DIQ_H.XPT: الـ 2 معناها إن مفيش دكتور قاله إن عنده سكر")),
              PRE(csv_lines("cdc_people.csv", None, [seqn]) + "\n\n" + csv_lines("cdc_sugar_test.csv", None, [seqn]) + "\n\n" + csv_lines("cdc_diabetes_question.csv", None, [seqn])),
              P(L("1. The same values in the CSV files (above) and 2. in Bronze, still text:", "1. نفس القيم في ملفات الـ CSV (فوق)، و 2. في Bronze، لسه نص:")),
              T(["SEQN", "RIAGENDR", "RIDAGEYR", "LBXGH", "DIQ010"],
                db.rows("""SELECT p.SEQN, p.RIAGENDR, p.RIDAGEYR, s.LBXGH, d.DIQ010 FROM bronze.cdc_people p LEFT JOIN bronze.cdc_sugar_test s ON s.SEQN = p.SEQN
                           LEFT JOIN bronze.cdc_diabetes_question d ON d.SEQN = p.SEQN WHERE p.SEQN = ?""", str(seqn)), mono={"SEQN", "RIAGENDR", "RIDAGEYR", "LBXGH", "DIQ010"}),
              T(["person_id", "dataset", "age", "sex", "told_diabetes", "told_high_cholesterol"],
                db.rows("SELECT person_id, dataset, age, sex, told_diabetes, told_high_cholesterol FROM silver.person WHERE person_id = ?", pid), mono={"person_id"},
                caption=L("3. Silver person: plain names, words instead of codes (rules P1, P3, P4)", "3. Silver person: أسماء واضحة، وكلمات بدل الأكواد (القواعد P1 و P3 و P4)")),
              T(["person_id", "test", "value", "unit"], db.rows("SELECT person_id, test, value, unit FROM silver.blood_test WHERE person_id = ?", pid), mono={"person_id"},
                caption=L("3. Silver blood_test: one row per test", "3. Silver blood_test: صف لكل تحليل")),
              T(["person_key", "person_id", "measure", "level", "value"],
                db.rows("""SELECT f.person_key, p.person_id, m.measure, l.level, f.value FROM gold.fact_blood_test f JOIN gold.dim_person p ON p.person_key = f.person_key
                           JOIN gold.dim_measure m ON m.measure_key = f.measure_key JOIN gold.dim_level l ON l.level_key = f.level_key WHERE p.person_id = ?""", pid),
                numeric={"person_key"}, mono={"person_id"},
                caption=L("4. Gold fact_blood_test with its dimensions: every test gets its guideline level (ADA, NCEP)", "4. Gold fact_blood_test مع أبعاده: كل تحليل خد مستواه حسب الإرشادات (ADA و NCEP)")),
              H("watch", L("Trace 2: the same person's week on the watch", "التتبع 2: أسبوع نفس الشخص على الساعة"),
                L("Steps come from PhysioNet, hours worn and sleep from CDC: two sources joined on person and day.",
                  "الخطوات جاية من PhysioNet، وساعات اللبس والنوم من CDC: مصدرين اتربطوا بالشخص واليوم.")),
              T(["SEQN", "PAXDAYM", "PAXDAYWM", "steps", "minutes_with_data"],
                db.rows("SELECT SEQN, PAXDAYM, PAXDAYWM, steps, minutes_with_data FROM bronze.physionet_daily_steps WHERE SEQN = ? ORDER BY TRY_CONVERT(INT, PAXDAYM)", str(seqn)),
                mono={"SEQN", "PAXDAYM", "PAXDAYWM", "steps", "minutes_with_data"},
                caption=L("2. Bronze physionet_daily_steps (PhysioNet): the 1,440 minute counts of each day added up by the extract step",
                          "2. Bronze physionet_daily_steps (PhysioNet): الـ 1,440 دقيقة بتوع كل يوم اتجمعوا في خطوة الاستخراج")),
              T(["SEQN", "PAXDAYD", "PAXDAYWD", "PAXWWMD", "PAXSWMD", "PAXQFD"],
                db.rows("SELECT SEQN, PAXDAYD, PAXDAYWD, PAXWWMD, PAXSWMD, PAXQFD FROM bronze.cdc_watch_days WHERE SEQN = ? ORDER BY TRY_CONVERT(INT, PAXDAYD)", str(seqn)),
                mono={"SEQN", "PAXDAYD", "PAXDAYWD", "PAXWWMD", "PAXSWMD", "PAXQFD"},
                caption=L("2. Bronze cdc_watch_days (CDC): minutes worn awake, minutes worn asleep, quality flags", "2. Bronze cdc_watch_days (CDC): دقايق اللبس وهو صاحي، ودقايق اللبس وهو نايم، وعلامات الجودة")),
              T(["day_no", "weekday", "steps", "sleep_hours", "worn_hours", "full_day"],
                db.rows("SELECT day_no, weekday, steps, sleep_hours, worn_hours, full_day FROM silver.watch_day WHERE person_id = ? ORDER BY day_no", pid), numeric={"steps"},
                caption=L("3. Silver watch_day: one row per day; full_day = a complete day really worn (rule W2)", "3. Silver watch_day: صف لكل يوم؛ و full_day = يوم كامل الساعة اتلبست فيه فعلًا (القاعدة W2)")),
              T(["person_id", "full_days", "avg_steps", "steps_level", "avg_sleep_hours", "sleep_level", "sugar_hba1c", "sugar_level", "told_diabetes", "hidden_high_sugar", "died"],
                db.rows("""SELECT person_id, full_days, avg_steps, steps_level, avg_sleep_hours, sleep_level, sugar_hba1c, sugar_level, told_diabetes, hidden_high_sugar, died
                           FROM gold.person_summary WHERE person_id = ?""", pid), numeric={"avg_steps"}, mono={"person_id"},
                caption=L("4. Gold person_summary: the watch and the blood of the same person in one row", "4. Gold person_summary: الساعة والدم لنفس الشخص في صف واحد")),
              H("fitbit", L(f"Trace 3: a real Fitbit user (FITBIT-{fid})", f"التتبع 3: مستخدم Fitbit حقيقي (FITBIT-{fid})"),
                L(f"The day {fdate} is in both Fitbit export files. Silver keeps one copy.", f"يوم {fdate} موجود في ملفين التصدير بتوع Fitbit. و Silver بيحتفظ بنسخة واحدة.")),
              T(["Id", "ActivityDate", "TotalSteps", "SedentaryMinutes", "export_file"], fit_raw, mono={"Id"},
                caption=L("0. Inside the two Zenodo zip files: the older export stopped in the middle of the day", "0. جوه ملفين الـ zip من Zenodo: ملف التصدير القديم وقف في نص اليوم")),
              T(["Id", "ActivityDate", "TotalSteps", "export_file"],
                db.rows("SELECT Id, ActivityDate, TotalSteps, export_file FROM bronze.fitbit_daily_steps WHERE Id = ? AND ActivityDate = ? ORDER BY export_file", fid, fdate), mono={"Id", "TotalSteps"},
                caption=L("2. Bronze keeps both copies, as delivered", "2. Bronze بيحتفظ بالنسختين زي ما وصلوا")),
              T(["person_id", "day_no", "activity_date", "weekday", "steps", "sleep_hours", "full_day"],
                db.rows("""SELECT person_id, day_no, activity_date, weekday, steps, sleep_hours, full_day FROM silver.watch_day
                           WHERE person_id = ? AND activity_date = TRY_PARSE(? AS DATE USING 'en-US')""", f"FITBIT-{fid}", fdate), numeric={"steps"}, mono={"person_id"},
                caption=L("3. Silver keeps the newer, complete copy (rule W4)", "3. Silver بيحتفظ بالنسخة الأحدث والكاملة (القاعدة W4)")),
              H("question", L("How the warehouse answers a question", "إزاي الـ warehouse بيجاوب على سؤال"),
                L("Do people who walk less have higher sugar? One query joins the watch summary to the blood levels:",
                  "اللي بيمشوا أقل السكر عندهم أعلى؟ query واحدة بتربط ملخص الساعة بمستويات الدم:")),
              PRE("SELECT steps_level, COUNT(*) AS people,\n       SUM(IIF(sugar_level = 'diabetes', 1, 0)) AS diabetes\nFROM gold.person_summary\n"
                  "WHERE steps_level IS NOT NULL AND sugar_level IS NOT NULL\nGROUP BY steps_level;"),
              T(["steps_level", "people", "diabetes", "diabetes_pct"], db.rows("SELECT steps_level, people, diabetes, diabetes_pct FROM gold.vw_steps_vs_sugar ORDER BY steps_level DESC"),
                numeric={"people", "diabetes", "diabetes_pct"})]
    return blocks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=r"localhost\SQLEXPRESS")
    a = ap.parse_args()
    db = DB(a.server, "pulsebridge_simple")
    OUT.mkdir(exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for lang in ("en", "ar"):
        R.LANG = lang
        pages = [("bronze_report", bronze, "bronze", L("PulseBridge Simple: Bronze", "PulseBridge Simple: طبقة Bronze")),
                 ("silver_report", silver, "silver", L("PulseBridge Simple: Silver", "PulseBridge Simple: طبقة Silver")),
                 ("gold_report", gold, "gold", L("PulseBridge Simple: Gold", "PulseBridge Simple: طبقة Gold")),
                 ("data_journey", lambda d: (journey(d), None), "silver", L("PulseBridge Simple: Data Journey", "PulseBridge Simple: رحلة البيانات"))]
        for name, builder, layer, title in pages:
            blocks, batch = builder(db)
            sub = L(f"Does your watch show what is in your blood? Generated {stamp}" + (f", batch {batch}." if batch else "."),
                    f"هل ساعتك بتوضح اللي في دمك؟ أُنشئ في {stamp}" + (f"، الدفعة {batch}." if batch else "."))
            eyebrow = L("PulseBridge Simple · 5 sources · NHANES 2013-2014 and Fitbit 2016", "PulseBridge Simple · 5 مصادر · NHANES 2013-2014 و Fitbit 2016")
            footer = L("Generated by simple/3_reports/reports.py from the pulsebridge_simple database. Every number is a query result.",
                       "أنشأها simple/3_reports/reports.py من قاعدة البيانات pulsebridge_simple. كل رقم نتيجة استعلام.")
            suffix = "" if lang == "en" else "_ar"
            (OUT / f"{name}{suffix}.html").write_text(to_html(title, sub, eyebrow, layer, blocks, True, footer=footer), encoding="utf-8")
            if lang == "en":
                (OUT / f"{name}.md").write_text(to_md(title, sub, blocks), encoding="utf-8")
            print(f"wrote reports/{name}{suffix}.html ({sum(1 for b in blocks if b[0] == 'h2')} sections)")
    R.LANG = "en"


if __name__ == "__main__":
    main()
