"""PulseBridge: build the submission folder in the order of the doctor's list of deliverables, plus START_HERE.

    python 4_deliver/submission.py [--zip]

  00 Idea and sources      01 Bronze        02 Silver         03 Gold (datasets, flattened dataset, database)
  04 Lineage               05 Gold feature description (and the Data Description file)
  06 Gold report (sources to Gold, semantic layer, joins, rules)           07 EDA
  08 Machine learning (training, evaluation)     09 Proposed diagram      10 App      11 Paper draft
  12 Paper, latest version (docx, pdf)   13 PDFs of the cited papers   14 Zotero file of the references
  15 Zip of the PNG figures   16 Excel, one sheet per table   17 Excel of the students (name, university e-mail, mobile)
Items 12-16 come from 9_paper (build_paper.py, tools/build_refs.py); 13 from ../reference_pdfs; 17 from ../team (kept out of git).
Run after "run_all.bat fresh" (it writes the layer backups, the reports, the notebooks). Pages are in English and Arabic.
The raw files are copied byte for byte and their SHA-256 is checked against the extract manifest.
"""
import argparse, csv, datetime as dt, hashlib, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
PROJECT = WAREHOUSE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
import render as R   # noqa: E402
from render import DB, H, P, T, TILES, NOTE, UL, LINKS, to_html, n   # noqa: E402

L = R.L
R.COL_AR.update({"question": "السؤال", "answer": "الإجابة", "file": "الملف", "same_as_loaded": "نفس الملف اللي اتحمّل؟", "source": "المصدر",
                 "source_name": "المصدر", "publisher": "الناشر", "page_link": "الرابط", "license": "الترخيص", "what_we_use": "ناخد منه إيه",
                 "size_mb": "الحجم MB", "table_name": "الجدول", "column_name": "العمود", "data_type": "النوع", "meaning": "المعنى",
                 "measure": "المقياس", "measure_name": "الاسم", "unit": "الوحدة", "measured_by": "بيتقاس بـ", "level": "المستوى", "severity": "الدرجة",
                 "sex": "الجنس", "low": "من", "high": "لحد أقل من", "source_text": "المصدر", "rows": "الصفوف", "csv": "ملف CSV"})
INBOX = PROJECT / "data" / "inbox"
BACKUP = Path(r"C:\PulseBridgeData\backup\pulsebridge")
MARKER = ".pulsebridge_submission"
ITEMS = [("00_Idea_and_Sources", "Idea, question and sources", "الفكرة والسؤال والمصادر"),
         ("01_Bronze", "Bronze", "Bronze"), ("02_Silver", "Silver", "Silver"),
         ("03_Gold", "Gold: datasets, flattened dataset, database", "Gold: الجداول، والجدول المسطح، وقاعدة البيانات"),
         ("04_Lineage", "Data lineage", "نسب البيانات (Lineage)"),
         ("05_Gold_Feature_Description", "Gold feature description and Data Description file", "وصف خصائص Gold وملف وصف البيانات"),
         ("06_Gold_Report", "Gold report: sources to Gold, semantic layer, joins, rules", "تقرير Gold: من المصادر لـ Gold، والـ semantic layer، والـ joins، والقواعد"),
         ("07_EDA", "Exploratory data analysis (EDA)", "تحليل استكشافي للبيانات (EDA)"),
         ("08_Machine_Learning", "Machine learning: training models and evaluation results", "تعلم الآلة: تدريب الموديلات ونتايج التقييم"),
         ("09_Proposed_Diagram", "Proposed diagram", "الرسم المقترح للنظام"),
         ("10_App", "The app", "البرنامج"),
         ("11_Paper_Draft", "Paper draft (kit for the paper)", "مسودة البحث (ملف الكتابة)"),
         ("12_Paper_Latest", "The paper, latest version (Word and PDF)", "البحث في آخر تحديث (Word و PDF)"),
         ("13_Reference_PDFs", "PDFs of the papers used in the references", "ملفات الأبحاث اللي في المراجع (PDF)"),
         ("14_Zotero_References", "Zotero file of the references", "ملف Zotero للمراجع"),
         ("15_Figures_PNG_Zip", "Zip of the PNG figures used in the paper", "ملف Zip فيه صور البحث PNG"),
         ("16_Tables_Excel", "Excel file, one sheet per table of the paper", "ملف Excel فيه sheet لكل جدول في البحث"),
         ("17_Students_Excel", "Excel file of the students: name, university e-mail, mobile", "ملف Excel بأسماء الطلاب والإيميل الجامعي والموبايل")]
TEAM = PROJECT / "team" / "PulseBridge_Students.xlsx"
REF_PDFS = PROJECT / "reference_pdfs"
# the doctor's list of deliverables and the folder that holds each one
CHECKLIST = [("Bronze", "01_Bronze"), ("Silver", "02_Silver"), ("Gold", "03_Gold"), ("Lineage", "04_Lineage"),
             ("Gold feature description", "05_Gold_Feature_Description"),
             ("Reports about Gold: sources to Gold, semantic layer, joins, rules", "06_Gold_Report"), ("EDA", "07_EDA"),
             ("Machine learning, deep learning or AI model", "08_Machine_Learning"), ("Paper draft", "11_Paper_Draft"),
             ("The paper, latest version", "12_Paper_Latest"), ("Folder of the papers used in the references", "13_Reference_PDFs"),
             ("Zotero file of the references", "14_Zotero_References"), ("Zip of the PNG images of the paper", "15_Figures_PNG_Zip"),
             ("Excel file with a sheet for each table of the paper", "16_Tables_Excel"),
             ("Excel file of the students (first and last name in English, university e-mail, mobile)", "17_Students_Excel")]
CDC_FILES = ["DEMO_H", "GHB_H", "GLU_H", "TCHOL_H", "HDL_H", "TRIGLY_H", "BIOPRO_H", "ALB_CR_H", "CBC_H", "BMX_H", "BPX_H",
             "DIQ_H", "BPQ_H", "KIQ_U_H", "DR1TOT_H", "PAXDAY_H"]
RAW = [(f"cdc/{f}.XPT", "CDC") for f in CDC_FILES] + [
    ("mortality/NHANES_2013_2014_MORT_2019_PUBLIC.dat", "NCHS"),
    ("nhanes_steps_2011_2014/csv/nhanes_1440_scsslsteps.csv.xz", "PHYSIONET"), ("nhanes_steps_2011_2014/data_README.md", "PHYSIONET"),
    ("fitbit/mturkfitbit_export_3.12.16-4.11.16.zip", "FITBIT"), ("fitbit/mturkfitbit_export_4.12.16-5.12.16.zip", "FITBIT")]
QUERIES = {
    "Bronze": ["SELECT name AS bronze_table FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'bronze' ORDER BY name;",
               "SELECT TOP (20) * FROM bronze.cdc_people;                      -- raw: CDC codes, all text",
               "SELECT TOP (20) * FROM bronze.cdc_blood_pressure;              -- up to 4 readings, as CDC delivered them",
               "SELECT * FROM audit.publisher_check ORDER BY cdc_file, variable, code;   -- our counts against CDC's",
               "SELECT table_name, column_name, meaning FROM audit.vw_dictionary WHERE layer = 'bronze';"],
    "Silver": ["SELECT TOP (20) * FROM silver.person;",
               "SELECT * FROM silver.checkup WHERE person_id = 'NHANES-73595' ORDER BY measure;",
               "SELECT * FROM audit.vw_reconciliation ORDER BY ord;              -- every Bronze row accounted for",
               "SELECT * FROM meta.cleaning_rule WHERE layer = 'SILVER';",
               "SELECT * FROM silver.reject_log;"],
    "Gold": ["SELECT * FROM gold.vw_bus_matrix;",
             "SELECT * FROM gold.person_summary WHERE person_id = 'NHANES-73595';",
             "SELECT * FROM gold.vw_hidden_by_age_sex;",
             "SELECT * FROM gold.vw_checkup_by_steps;",
             "SELECT * FROM gold.fn_level('hdl', 45, 50, 'female');            -- the semantic layer: one value, one level"]}
RESTORE_BAT = r"""@echo off
setlocal
rem Restores PulseBridge_{layer}.bak as the database pulsebridge_{lower} (SQL Server 2022 or newer).
set "SERVER=%~1"
if "%SERVER%"=="" set "SERVER=localhost\SQLEXPRESS"
set "DIR=C:\PulseBridgeRestore"
if not exist "%DIR%" mkdir "%DIR%"
copy /y "%~dp0PulseBridge_{layer}.bak" "%DIR%\" >nul || goto :fail
icacls "%DIR%" /grant *S-1-5-80-0:(OI)(CI)RX >nul
sqlcmd -S "%SERVER%" -E -b -v layer="{layer}" backup_dir="%DIR%" -i "%~dp0restore_layer.sql" || goto :fail
echo Restored as database pulsebridge_{lower} on %SERVER%.
pause
exit /b 0
:fail
echo FAILED. In SSMS: Databases, Restore Database..., Device, choose the .bak file.
pause
exit /b 1
"""


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def page(path, title, sub, blocks, layer="gold"):
    for lang, suffix in (("en", ""), ("ar", "_AR")):
        R.LANG = lang
        b = blocks()
        path.with_name(path.stem + suffix + ".html").write_text(
            to_html(L(*title), L(*sub), L("PulseBridge", "PulseBridge"), layer, b, True,
                    footer=L("Generated by warehouse/4_deliver/submission.py from pulsebridge.", "أنشأها warehouse/4_deliver/submission.py من pulsebridge.")),
            encoding="utf-8")
    R.LANG = "en"


def concat(sequence, title):
    out = [f"-- {title}", "-- One file, in run order (also in files/). Run in SSMS or: sqlcmd -S localhost\\SQLEXPRESS -E -b -i <this file>", ""]
    for item in sequence:
        if isinstance(item, tuple):
            out += ["", "-- " + "=" * 90, "-- run", "-- " + "=" * 90] + item[1]
        else:
            text = (WAREHOUSE / item).read_text(encoding="utf-8-sig").rstrip()
            out += ["", "-- " + "=" * 90, f"-- file: warehouse/{item}", "-- " + "=" * 90, text] + ([] if text.upper().endswith("GO") else ["GO"])
    return "\n".join(out) + "\n"


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def export_csv(db, sql, path):
    cur = db.cn.cursor(); cur.execute(sql)
    cols = [c[0] for c in cur.description]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(cols); k = 0
        for row in cur:
            w.writerow(["" if v is None else v for v in row]); k += 1
    return k, len(cols)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", default=r"localhost\SQLEXPRESS")
    ap.add_argument("--out", default=str(PROJECT / "SUBMISSION"))
    ap.add_argument("--zip", action="store_true")
    a = ap.parse_args()
    db = DB(a.server, "pulsebridge")
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        if not (out / MARKER).exists():
            sys.exit(f"{out} was not made by this script: refusing to overwrite it")
        for child in out.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("made by warehouse/4_deliver/submission.py\n", encoding="utf-8")
    d = {k: out / k for k, _, _ in ITEMS}
    for p in d.values():
        p.mkdir()
    problems, stamp = [], dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    srcs = db.rows("""SELECT source_id AS source, source_name, publisher, link AS page_link, license, what_we_use FROM meta.source
                      ORDER BY CASE source_id WHEN 'CDC' THEN 1 WHEN 'PHYSIONET' THEN 2 WHEN 'NCHS' THEN 3 WHEN 'FITBIT' THEN 4 ELSE 5 END""")

    # 00 idea and sources ------------------------------------------------------------------------------------------
    hashes = set()
    for r in db.rows("SELECT original_sha256 FROM audit.extract_manifest"):
        hashes.update(r["original_sha256"].split(";"))
    ds, copied = d["00_Idea_and_Sources"] / "datasets", []
    for rel, src in RAW:
        tgt = ds / rel.split("/")[0] / Path(rel).name
        copy(INBOX / rel, tgt)
        checked = "yes" if sha256(tgt) in hashes else ("readme" if rel.endswith(".md") else "no")
        if checked == "no":
            problems.append(f"{rel}: hash not in the extract manifest")
        copied.append({"file": f"datasets/{tgt.parent.name}/{tgt.name}", "source": src, "size_mb": round(tgt.stat().st_size / 1048576, 1), "same_as_loaded": checked})
    for cb in CDC_FILES:
        copy(INBOX / "codebooks" / f"{cb}.htm", ds / "codebooks" / f"{cb}.htm")
    copy(WAREHOUSE / "1_extract" / "guidelines.csv", ds / "guidelines.csv")
    hid = db.one("SELECT * FROM gold.vw_hidden_by_age_sex WHERE age_group = 'all ages' AND sex = 'all'")
    run = db.val("SELECT MAX(run_id) FROM ml.run")
    best = {(r["target"], r["rung"]): r for r in db.rows(
        "SELECT target, rung, MAX(roc_auc) AS auc FROM ml.metric WHERE run_id = ? GROUP BY target, rung", run)} if run else {}
    auc = lambda t, r: f"{float(best[(t, r)]['auc']):.2f}" if (t, r) in best else "?"
    ex = db.one("SELECT person_id, avg_steps, sugar_hba1c, told_diabetes FROM gold.person_summary WHERE person_id = 'NHANES-73595'")

    def idea_blocks():
        return [H("idea", L("The idea", "الفكرة"),
                  L("A wrist watch sees your steps and sleep every day. The yearly check-up sees your blood, urine, weight and blood pressure, once a year at best. "
                    "PulseBridge links both for the same 5,000+ people, with what they ate and whether they were alive in 2019, and asks: how much of the check-up can the watch see? "
                    "Which problems stay hidden? Which test should a person ask for first?",
                    "الساعة بتشوف خطواتك ونومك كل يوم. والكشف السنوي بيشوف دمك وبولك ووزنك وضغطك، مرة في السنة بالكتير. "
                    "PulseBridge بيربط الاتنين لنفس الـ 5,000+ شخص، ومعاهم أكلهم، وهل كانوا عايشين في 2019، وبيسأل: الساعة شايفة قد إيه من الكشف؟ "
                    "أنهي مشاكل بتفضل مخفية؟ والشخص يطلب أنهي تحليل الأول؟")),
                H("answers", L("The questions, and what the data answers", "الأسئلة، والداتا بتجاوب بإيه")),
                T(["question", "answer"], [
                    {"question": L("1. How many high results did no doctor ever mention?", "1. كام نتيجة عالية محدش قالها للشخص؟"),
                     "answer": L(f"Diabetes-range sugar {n(hid['hidden_high_sugar'])} of {n(hid['sugar_tested'])}; high cholesterol {n(hid['hidden_high_cholesterol'])} of {n(hid['cholesterol_tested'])}; "
                                 f"blood pressure stage 2 {n(hid['hidden_high_bp'])} of {n(hid['bp_measured'])}; a sign of kidney disease {n(hid['hidden_kidney_disease'])} of {n(hid['kidney_tested'])}.",
                                 f"سكر في نطاق السكري {n(hid['hidden_high_sugar'])} من {n(hid['sugar_tested'])}؛ كوليسترول عالي {n(hid['hidden_high_cholesterol'])} من {n(hid['cholesterol_tested'])}؛ "
                                 f"ضغط مرحلة 2 {n(hid['hidden_high_bp'])} من {n(hid['bp_measured'])}؛ علامة مرض كلى {n(hid['hidden_kidney_disease'])} من {n(hid['kidney_tested'])}.")},
                    {"question": L("2. Can the watch see the check-up?", "2. الساعة شايفة الكشف؟"),
                     "answer": L(f"Not beyond what a scale and a tape already see. Sugar in the diabetes range: age and sex {auc('t_diabetes', '1 age, sex')}, + BMI and waist {auc('t_diabetes', '2 + body')}, "
                                 f"+ the watch {auc('t_diabetes', '3 + watch')} (ROC-AUC, best of 4 models, out-of-fold). The same for every target: see 08_Machine_Learning.",
                                 f"مش أكتر من اللي الميزان والمازورة شايفينه. السكر في نطاق السكري: السن والجنس {auc('t_diabetes', '1 age, sex')}، + الـ BMI والوسط {auc('t_diabetes', '2 + body')}، "
                                 f"+ الساعة {auc('t_diabetes', '3 + watch')} (ROC-AUC، أحسن 4 موديلات، out-of-fold). ونفس الكلام لكل هدف: شوف 08_Machine_Learning.")},
                    {"question": L("3. So what is the watch good for?", "3. يبقى الساعة مفيدة في إيه؟"),
                     "answer": L(f"Ranking who should be tested first, together with age and body: see the screening result in 08. Example {ex['person_id']}: {n(ex['avg_steps'])} steps a day, "
                                 f"HbA1c {ex['sugar_hba1c']} %, told diabetes: {ex['told_diabetes']}. Walking is good for you; it is not a blood test.",
                                 f"ترتيب مين يتحلل الأول، مع السن والجسم: شوف نتيجة الـ screening في 08. مثال {ex['person_id']}: {n(ex['avg_steps'])} خطوة في اليوم، "
                                 f"والسكر التراكمي {ex['sugar_hba1c']}%، ودكتور قاله سكر: {ex['told_diabetes']}. المشي مفيد، بس مش تحليل دم.")}]),
                H("sources", L("The 5 sources", "المصادر الخمسة")),
                T(["source", "source_name", "publisher", "page_link", "license", "what_we_use"], srcs, mono={"source"}),
                H("files", L("The original files", "الملفات الأصلية"), L("Copied byte for byte into datasets/; each checked against the SHA-256 taken when it was loaded.",
                                                                       "متنسخين بايت ببايت في datasets/، وكل واحد متراجع على بصمة SHA-256 اللي اتاخدت وقت التحميل.")),
                T(["file", "source", "size_mb", "same_as_loaded"], copied, numeric={"size_mb"}, mono={"file"}, status={"same_as_loaded"}),
                UL([L("datasets/codebooks: the CDC pages that explain every NHANES column we use.", "datasets/codebooks: صفحات CDC اللي بتشرح كل عمود من NHANES بنستخدمه."),
                    L("datasets/guidelines.csv: every guideline level, written by us with the source of each row.", "datasets/guidelines.csv: كل مستويات الإرشادات، كتبناها ومع كل صف مصدره.")])]
    page(d["00_Idea_and_Sources"] / "Idea_and_Sources.html", ("Can a wrist watch see the yearly check-up?", "الساعة تقدر تشوف الكشف السنوي؟"),
         (f"The idea, the questions, the sources. Built {stamp}.", f"الفكرة، والأسئلة، والمصادر. اتعمل في {stamp}."), idea_blocks, "bronze")

    # 01-03 scripts, databases, reports ---------------------------------------------------------------------------
    layers = {
        "01_Bronze": ("Bronze", "bronze_report", "PulseBridge, Bronze: database, audit, metadata, 21 raw tables, load and CDC codebook check",
                      ["2_sql/00_setup.sql", "2_sql/10_bronze.sql",
                       ("run", ["USE pulsebridge;", "GO", "-- the CSV files are written first by 1_extract/extract.py (in files/)",
                                "EXEC bronze.load_bronze @landing = N'C:\\PulseBridgeData\\csv';",
                                "EXEC bronze.load_bronze @landing = N'C:\\PulseBridgeData\\csv';   -- run 2: same counts",
                                "EXEC bronze.check_publisher;", "GO"])],
                      ["1_extract/extract.py", "1_extract/guidelines.csv", "2_sql/00_setup.sql", "2_sql/10_bronze.sql"], ("03", "04")),
        "02_Silver": ("Silver", "silver_report", "PulseBridge, Silver: 6 clean tables in one transaction, reconciliation, quality gates, rollback demo",
                      ["2_sql/20_silver.sql",
                       ("run", ["USE pulsebridge;", "GO", "EXEC silver.load_silver;", "EXEC audit.run_silver_gates;", "SELECT * FROM audit.vw_reconciliation ORDER BY ord;", "GO"]),
                       "2_sql/25_failure_demo.sql"],
                      ["2_sql/20_silver.sql", "2_sql/25_failure_demo.sql"], ("05", "06", "07", "08")),
        "03_Gold": ("Gold", "gold_report", "PulseBridge, Gold: star schema, flat person table, semantic layer, quality gates, OLAP views, column meanings",
                    ["2_sql/30_gold.sql", ("run", ["USE pulsebridge;", "GO", "EXEC gold.load_gold;", "EXEC audit.run_gold_gates;", "GO"]), "2_sql/40_dictionary.sql"],
                    ["2_sql/30_gold.sql", "2_sql/40_dictionary.sql", "2_sql/90_backup_layer.sql", "2_sql/91_restore_layer.sql", "run_all.bat"], ("09", "10", "11"))}
    for key, (layer, report, title, seq, extra, ev) in layers.items():
        (d[key] / f"PulseBridge_{layer}.sql").write_text(concat(seq, title), encoding="utf-8")
        for rel in extra:
            copy(WAREHOUSE / rel, d[key] / "files" / Path(rel).name)
        db_dir = d[key] / "database"
        bak = BACKUP / f"PulseBridge_{layer}.bak"
        if not bak.exists():
            problems.append(f"{bak} missing: run run_all.bat fresh")
        else:
            copy(bak, db_dir / bak.name)
            copy(WAREHOUSE / "2_sql" / "91_restore_layer.sql", db_dir / "restore_layer.sql")
            (db_dir / "RESTORE_THIS_DATABASE.bat").write_text(RESTORE_BAT.replace("{layer}", layer).replace("{lower}", layer.lower()).replace("\n", "\r\n"), encoding="ascii")
            (db_dir / f"QUERIES_{layer}.sql").write_text(f"-- PulseBridge, {layer} database: what to look at.\nUSE pulsebridge_{layer.lower()};\nGO\n"
                                                          + "\n".join(QUERIES[layer]) + "\nGO\n", encoding="utf-8")
            (db_dir / "HOW_TO_RESTORE.txt").write_text(
                f"PulseBridge, {layer} database\n\nFile: {bak.name} ({bak.stat().st_size / 1048576:.1f} MB), the whole database at the end of the {layer} layer.\n"
                f"Needs SQL Server 2022 or newer.\n\nOne click: RESTORE_THIS_DATABASE.bat (restores it as pulsebridge_{layer.lower()} on localhost\\SQLEXPRESS).\n"
                f"SSMS: Databases > Restore Database... > Device > choose {bak.name} > database name pulsebridge_{layer.lower()}.\n\nThen open QUERIES_{layer}.sql.\n",
                encoding="utf-8")
        for suffix in (".html", "_ar.html", ".md"):
            copy(WAREHOUSE / "reports" / f"{report}{suffix}", d[key] / (f"{layer}_Report" + suffix.replace("_ar", "_AR")))
        for f in sorted((WAREHOUSE / "outputs").glob("*.txt")):
            if f.name[:2] in ev:
                copy(f, d[key] / "evidence" / f.name)

    # 03 Gold datasets and the flattened dataset
    gold_csv = []
    for t in db.rows("SELECT name FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'gold' ORDER BY name"):
        name = t["name"]
        sub = "flattened" if name == "person_summary" else "datasets"
        k, cols = export_csv(db, f"SELECT * FROM gold.{name}", d["03_Gold"] / sub / f"gold_{name}.csv")
        gold_csv.append({"table_name": f"gold.{name}", "csv": f"{sub}/gold_{name}.csv", "rows": k, "columns": cols})
    (d["03_Gold"] / "README.txt").write_text(
        "PulseBridge Gold\n\nflattened/gold_person_summary.csv  the flattened Gold dataset: one row per person, every feature (the models read it through gold.vw_ml_features)\n"
        "datasets/                         every Gold table as CSV: 4 facts, 5 dimensions\n"
        "database/                         PulseBridge_Gold.bak and how to restore it\n"
        "PulseBridge_Gold.sql              the whole Gold layer in one script; files/ holds the separate files\n"
        "Gold_Report.html (_AR)            the Gold report\n\nCSV: UTF-8, comma, header row; an empty cell = not tested or not measured.\n", encoding="utf-8")

    # 04 lineage
    for src, dst in (("reports/lineage.html", "Lineage.html"), ("reports/lineage_ar.html", "Lineage_AR.html"), ("reports/lineage.md", "Lineage.md"),
                     ("reports/data_journey.html", "Data_Journey.html"), ("reports/data_journey_ar.html", "Data_Journey_AR.html"),
                     ("5_demo/data_journey.sql", "Data_Journey.sql"), ("diagrams/01_proposed_system.png", "Lineage_Overview.png")):
        copy(WAREHOUSE / src, d["04_Lineage"] / dst)

    # 05 Gold feature description
    fd = d["05_Gold_Feature_Description"]
    subprocess.run([sys.executable, "-X", "utf8", str(HERE / "data_description.py"), "--out", str(fd)], check=True)
    export_csv(db, "SELECT layer, table_name, column_id, column_name, data_type, meaning FROM audit.vw_dictionary WHERE layer IN ('gold', 'ml') ORDER BY layer_order, table_name, column_id",
               fd / "gold_dictionary.csv")
    export_csv(db, "SELECT measure, measure_name, unit, measured_by, in_checkup, plausible_low, plausible_high, comes_from FROM meta.measure ORDER BY measure", fd / "measures.csv")
    export_csv(db, "SELECT measure, level, severity, sex, low, high, unit, age_from, age_to, factor, meaning, source FROM silver.guideline ORDER BY guideline_id", fd / "guideline_levels.csv")
    feats = db.rows("SELECT column_name, data_type, meaning FROM audit.vw_dictionary WHERE layer = 'gold' AND table_name = 'person_summary' ORDER BY column_id")
    meas = db.rows("SELECT measure, measure_name, unit, measured_by FROM meta.measure ORDER BY measure")
    lev = db.rows("SELECT measure, level, severity, sex, low, high, source AS source_text FROM silver.guideline ORDER BY guideline_id")

    def feature_blocks():
        return [H("flat", L("The flattened Gold dataset: every feature", "الجدول المسطح في Gold: كل الخصائص"),
                  L("gold.person_summary, one row per person. Every column and its meaning (also in gold_dictionary.csv and in the database, audit.vw_dictionary).",
                    "gold.person_summary، صف لكل شخص. كل عمود ومعناه (موجود كمان في gold_dictionary.csv وفي قاعدة البيانات audit.vw_dictionary).")),
                T(["column_name", "data_type", "meaning"], feats, mono={"column_name", "data_type"}),
                H("measures", L("The measures", "المقاييس")), T(["measure", "measure_name", "unit", "measured_by"], meas, mono={"measure"}),
                H("levels", L("The guideline levels", "مستويات الإرشادات")), T(["measure", "level", "severity", "sex", "low", "high", "source_text"], lev, mono={"measure", "level"})]
    page(fd / "Gold_Feature_Description.html", ("Gold feature description", "وصف خصائص Gold"),
         ("Every feature of the flattened Gold dataset, every measure, every guideline level.", "كل خاصية في الجدول المسطح، وكل مقياس، وكل مستوى إرشادات."), feature_blocks)

    # 06 Gold report
    for suffix in (".html", "_ar.html", ".md"):
        copy(WAREHOUSE / "reports" / f"gold_report{suffix}", d["06_Gold_Report"] / ("Gold_Report" + suffix.replace("_ar", "_AR")))
    for f in ("02_star_schema.png", "02_star_schema.svg"):
        copy(WAREHOUSE / "diagrams" / f, d["06_Gold_Report"] / f)

    # 07 EDA, 08 ML
    mlo = WAREHOUSE / "ml_outputs"
    for src, dst in (("eda_report.html", "EDA_Report.html"), ("eda_report_ar.html", "EDA_Report_AR.html"), ("eda_report.md", "EDA_Report.md")):
        copy(WAREHOUSE / "reports" / src, d["07_EDA"] / dst)                          # the readable report: question, figure, finding
    md = d["07_EDA"] / "EDA_Report.md"
    md.write_text(md.read_text(encoding="utf-8").replace("../ml_outputs/", "figures/"), encoding="utf-8")   # the figures sit next to it here
    copy(WAREHOUSE / "7_ml" / "eda.ipynb", d["07_EDA"] / "notebook" / "eda.ipynb"); copy(mlo / "eda.html", d["07_EDA"] / "notebook" / "eda.html")
    for f in sorted(mlo.glob("eda_*.png")):
        copy(f, d["07_EDA"] / "figures" / f.name)
    copy(WAREHOUSE / "7_ml" / "models.ipynb", d["08_Machine_Learning"] / "models.ipynb"); copy(mlo / "models.html", d["08_Machine_Learning"] / "models.html")
    for f in ["metrics.csv", "app_model.json"] + [p.name for p in sorted(mlo.glob("ml_*.png"))]:
        copy(mlo / f, d["08_Machine_Learning"] / ("figures/" + f if f.endswith(".png") else f))
    for rel in ("2_sql/50_ml.sql", "7_ml/build_notebooks.py"):
        copy(WAREHOUSE / rel, d["08_Machine_Learning"] / "files" / Path(rel).name)

    # 09 diagrams, 10 app, 11 paper
    for f in sorted((WAREHOUSE / "diagrams").glob("*.*")):
        copy(f, d["09_Proposed_Diagram"] / f.name)
    copy(PROJECT / "app" / "PulseBridge.html", d["10_App"] / "PulseBridge.html")
    if (PROJECT / "PAPER_KIT").exists():
        shutil.copytree(PROJECT / "PAPER_KIT", d["11_Paper_Draft"] / "PAPER_KIT")

    # 12-17 the paper and its companion files
    po, todo = WAREHOUSE / "9_paper", []
    for f in ("PulseBridge_Manuscript.docx", "PulseBridge_Manuscript.pdf"):
        if (po / "out" / f).exists():
            copy(po / "out" / f, d["12_Paper_Latest"] / f)
        else:
            problems.append(f"9_paper/out/{f} is missing: run 9_paper/build_paper.py and 9_paper/make_pdf.ps1")
    for f in ("PulseBridge_Manuscript_Extended.pdf", "PulseBridge_Manuscript_Extended.docx"):   # the earlier full-length version, for reference
        if (po / "extended" / f).exists():
            copy(po / "extended" / f, d["12_Paper_Latest"] / "extended_version" / f)
    for f in ("manuscript.md", "build_paper.py", "build_docx.js", "make_pdf.ps1", "results.json"):
        copy(po / f, d["12_Paper_Latest"] / "source" / f)
    for f in sorted((po / "analysis").glob("*.py")):
        copy(f, d["12_Paper_Latest"] / "source" / "analysis" / f.name)
    refs = json.loads((po / "refs" / "ieee.json").read_text(encoding="utf8"))
    csl = {c["id"]: c for c in json.loads((po / "refs" / "references.json").read_text(encoding="utf8"))}
    ref_rows, have = [], 0
    for key in sorted(refs, key=lambda k: refs[k]["n"]):
        num, pdf = refs[key]["n"], REF_PDFS / f"{key}.pdf"
        name = f"[{num:02d}] {key}.pdf"
        if pdf.exists():
            copy(pdf, d["13_Reference_PDFs"] / name); have += 1
        ref_rows.append({"number": num, "key": key, "reference": refs[key]["text"], "doi": csl[key].get("DOI", ""),
                         "pdf": name if pdf.exists() else "not included: open https://doi.org/" + csl[key].get("DOI", "") + " in a browser (through the university library if paywalled)"})
    with open(d["13_Reference_PDFs"] / "Reference_List.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ref_rows[0])); w.writeheader(); w.writerows(ref_rows)
    if have < len(refs):
        todo.append(f"13_Reference_PDFs: {have} of {len(refs)} PDFs included; the rest are listed in Reference_List.csv")
    for ext in ("bib", "ris", "json"):
        copy(po / "refs" / f"references.{ext}", d["14_Zotero_References"] / f"PulseBridge_References.{ext}")
    (d["14_Zotero_References"] / "HOW_TO_IMPORT.txt").write_text(
        f"{len(refs)} references of the paper, checked against doi.org (Crossref / DataCite) and numbered as in the paper.\n"
        "Zotero: File > Import... > choose PulseBridge_References.ris (or .bib, or the CSL-JSON .json) > Import into a new collection.\n"
        "Each item keeps its citation key (e.g. paluch2022), DOI and link.\n", encoding="utf-8")
    copy(po / "out" / "PulseBridge_Figures_PNG.zip", d["15_Figures_PNG_Zip"] / "PulseBridge_Figures_PNG.zip")
    copy(po / "out" / "PulseBridge_Tables.xlsx", d["16_Tables_Excel"] / "PulseBridge_Tables.xlsx")
    if TEAM.exists():
        copy(TEAM, d["17_Students_Excel"] / TEAM.name)
        from openpyxl import load_workbook
        ws = load_workbook(TEAM).active
        head = [c.value for c in ws[2]]
        team = [dict(zip(head, r)) for r in ws.iter_rows(min_row=3, values_only=True) if r[1]]
        if not team:
            todo.append(f"17_Students_Excel: the names are not filled in yet ({TEAM})")
        elif any(not t.get(c) for t in team for c in ("University e-mail", "Mobile number")):
            todo.append(f"17_Students_Excel: an e-mail or mobile number is missing ({TEAM})")
    else:
        problems.append(f"{TEAM} is missing: run 9_paper/build_paper.py once to create the template")
    check = ["# PulseBridge: checklist of the deliverables", "", "| # | Deliverable | Folder | Status |", "|---|---|---|---|"]
    for i, (what, k) in enumerate(CHECKLIST, 1):
        files = [p for p in d[k].rglob("*") if p.is_file()]
        late = [t for t in todo if t.startswith(k)]
        check.append(f"| {i} | {what} | {k} | {'to finish: ' + late[0].split(': ', 1)[1] if late else (f'ready ({len(files)} files)' if files else 'EMPTY')} |")
    check += ["", "Extra folders: 00 idea and sources, 09 proposed diagram, 10 the app.", f"Built {stamp}."]
    (out / "CHECKLIST.md").write_text("\n".join(check) + "\n", encoding="utf-8")

    # START_HERE
    main_file = {"00_Idea_and_Sources": "Idea_and_Sources.html", "01_Bronze": "Bronze_Report.html", "02_Silver": "Silver_Report.html", "03_Gold": "README.txt",
                 "04_Lineage": "Lineage.html", "05_Gold_Feature_Description": "Gold_Feature_Description.html", "06_Gold_Report": "Gold_Report.html",
                 "07_EDA": "EDA_Report.html", "08_Machine_Learning": "models.html", "09_Proposed_Diagram": "01_proposed_system.png", "10_App": "PulseBridge.html",
                 "11_Paper_Draft": "PAPER_KIT", "12_Paper_Latest": "PulseBridge_Manuscript.pdf", "13_Reference_PDFs": "Reference_List.csv",
                 "14_Zotero_References": "HOW_TO_IMPORT.txt", "15_Figures_PNG_Zip": "PulseBridge_Figures_PNG.zip", "16_Tables_Excel": "PulseBridge_Tables.xlsx",
                 "17_Students_Excel": "PulseBridge_Students.xlsx"}
    gates = db.one("SELECT SUM(IIF(layer = 'SILVER', 1, 0)) AS s, SUM(IIF(layer = 'SILVER' AND passed = 1, 1, 0)) AS s_ok, SUM(IIF(layer = 'GOLD', 1, 0)) AS g, "
                   "SUM(IIF(layer = 'GOLD' AND passed = 1, 1, 0)) AS g_ok FROM audit.quality_gate "
                   "WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC)")

    def start_blocks():
        ar = R.LANG == "ar"
        def link(k):
            f = main_file[k]
            return f"{k}/{f.replace('.html', '_AR.html') if ar and f.endswith('.html') and k not in ('08_Machine_Learning', '10_App') else f}"
        return [H("items", L("The deliverables, in the order of the list", "المطلوب، بترتيب القائمة")),
                LINKS([(k[:2], L(en, ar_), link(k), "") for k, en, ar_ in ITEMS]),
                H("numbers", L("In numbers", "بالأرقام")),
                TILES([(L("sources", "مصادر"), "5", "CDC, PhysioNet, NCHS, Fitbit, guidelines"),
                       (L("Bronze tables", "جداول Bronze"), str(db.val("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'bronze'")), L("one per file", "جدول لكل ملف")),
                       (L("Silver tables", "جداول Silver"), str(db.val("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'silver'")), L("incl. reject log", "ومعاهم سجل المرفوض")),
                       (L("Gold tables", "جداول Gold"), str(db.val("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'gold'")), L("star schema + flat table", "star schema + جدول مسطح")),
                       (L("quality gates", "فحوص الجودة"), f"{gates['s_ok'] + gates['g_ok']} / {gates['s'] + gates['g']}", L("passed", "نجحت")),
                       (L("models scored", "موديلات اتقيّمت"), n(db.val("SELECT COUNT(*) FROM ml.metric WHERE run_id = ?", run) if run else 0), L("out-of-fold", "out-of-fold")),
                       (L("people", "أشخاص"), n(db.val("SELECT COUNT(*) FROM gold.dim_person")), L("NHANES + Fitbit", "NHANES + Fitbit"))]),
                T(["table_name", "csv", "rows", "columns"], gold_csv, numeric={"rows", "columns"}, mono={"table_name", "csv"},
                  caption=L("03_Gold: the Gold tables as CSV (person_summary = the flattened dataset)", "03_Gold: جداول Gold كـ CSV (person_summary = الجدول المسطح)"))]
    page(out / "START_HERE.html", ("PulseBridge", "PulseBridge"),
         (f"Can a wrist watch see the yearly check-up? Built {stamp}.", f"الساعة تقدر تشوف الكشف السنوي؟ اتعمل في {stamp}."), start_blocks)

    total = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1048576
    print(f"submission: {out} ({total:,.0f} MB)")
    for k, _, _ in ITEMS:
        files = [p for p in d[k].rglob("*") if p.is_file()]
        print(f"  {k:<30} {len(files):>3} files {sum(p.stat().st_size for p in files) / 1048576:>7.1f} MB")
    if a.zip:
        z = shutil.make_archive(str(out.parent / "PulseBridge_Submission"), "zip", root_dir=out.parent, base_dir=out.name)
        print(f"zip: {z} ({Path(z).stat().st_size / 1048576:,.0f} MB)")
    print((out / "CHECKLIST.md").read_text(encoding="utf-8"))
    if todo:
        print("TO FINISH:\n  " + "\n  ".join(todo))
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
