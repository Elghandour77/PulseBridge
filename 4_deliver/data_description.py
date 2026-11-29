"""PulseBridge: the Data Description file, following the course template (9 sections), for the Gold layer.

    python 4_deliver/data_description.py [--out <folder>]

Writes PulseBridge_Data_Description.docx and .md. Every number is read from the pulsebridge database.
"""
import argparse, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
sys.path.insert(0, str(HERE))
from render import DB   # noqa: E402
from docx_min import Doc   # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(WAREHOUSE / "reports"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")
    c = db.one("""SELECT (SELECT COUNT(*) FROM gold.person_summary) AS people,
        (SELECT COUNT(*) FROM gold.person_summary WHERE dataset = 'NHANES') AS nhanes, (SELECT COUNT(*) FROM gold.person_summary WHERE dataset = 'FITBIT') AS fitbit,
        (SELECT COUNT(*) FROM gold.fact_checkup) AS checkup, (SELECT COUNT(*) FROM gold.fact_food_day) AS food, (SELECT COUNT(*) FROM gold.fact_watch_day) AS days,
        (SELECT COUNT(*) FROM gold.fact_outcome) AS outcome, (SELECT SUM(CAST(died AS INT)) FROM gold.fact_outcome) AS deaths,
        (SELECT COUNT(*) FROM gold.dim_measure) AS measures, (SELECT COUNT(*) FROM gold.dim_level) AS levels,
        (SELECT COUNT(*) FROM sys.columns WHERE object_id = OBJECT_ID('gold.person_summary')) AS flat_columns,
        (SELECT COUNT(*) FROM gold.person_summary WHERE avg_steps IS NOT NULL AND dataset = 'NHANES') AS with_watch,
        (SELECT COUNT(*) FROM gold.vw_ml_features) AS model_rows""")
    tables = db.rows("""SELECT t.name AS table_name, (SELECT SUM(p.rows) FROM sys.partitions p WHERE p.object_id = t.object_id AND p.index_id IN (0, 1)) AS rows,
                        (SELECT COUNT(*) FROM sys.columns x WHERE x.object_id = t.object_id) AS columns
                        FROM sys.tables t WHERE SCHEMA_NAME(t.schema_id) = 'gold' ORDER BY CASE WHEN t.name LIKE 'fact%' THEN 1 WHEN t.name LIKE 'dim%' THEN 2 ELSE 3 END, t.name""")
    fields = db.rows("SELECT column_name, data_type, meaning FROM audit.vw_dictionary WHERE layer = 'gold' AND table_name = 'person_summary' ORDER BY column_id")
    srcs = db.rows("""SELECT source_name, publisher, link, license FROM meta.source
                      ORDER BY CASE source_id WHEN 'CDC' THEN 1 WHEN 'PHYSIONET' THEN 2 WHEN 'NCHS' THEN 3 WHEN 'FITBIT' THEN 4 ELSE 5 END""")
    fmt = lambda v: f"{v:,}"

    d, md = Doc(), []
    def H1(t): d.h1(t); md.append(f"\n## {t}\n")
    def P(t): d.p(t); md.append(t + "\n")
    def B(t): d.bullet(t); md.append(f"- {t}")
    def TB(head, rows, widths=None):
        d.table(head, rows, widths); md.append("\n| " + " | ".join(head) + " |\n|" + "---|" * len(head))
        md.extend("| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows); md.append("")

    d.title("PulseBridge: Gold Layer Data Description", "Can a wrist watch see what the yearly check-up sees? · NHANES 2013-2014, PhysioNet, NCHS, Fitbit, health guidelines")
    md.append("# PulseBridge: Gold Layer Data Description\n")

    H1("1. Description (General Overview)")
    P(f"The PulseBridge Gold layer describes {fmt(c['people'])} people: {fmt(c['nhanes'])} US adults aged 20 to 79 from the CDC National Health and Nutrition "
      f"Examination Survey (NHANES) 2013-2014 and {fmt(c['fitbit'])} real Fitbit users. It holds {fmt(c['checkup'])} check-up results (blood and urine tests, "
      f"weight, height, waist, blood pressure), {fmt(c['food'])} one-day food records, {fmt(c['days'])} days of wrist-watch wear and {fmt(c['outcome'])} "
      f"follow-ups to 31 December 2019 ({fmt(c['deaths'])} deaths). The data comes from five public sources joined in a SQL Server data warehouse "
      "(Bronze, Silver, Gold). Its purpose is to measure how much of the yearly check-up a wrist watch can see, which blood problems stay hidden, "
      "and which test a person should ask for first.")

    H1("2. Data Description")
    P("Tabular health data of four kinds, all about the same NHANES person and joined by the CDC person number (SEQN): survey answers (age, sex, "
      "what a doctor has told the person), measurements from the mobile exam centre and the laboratory, a 24-hour food record, wrist accelerometer "
      "days (steps from PhysioNet, wear and sleep minutes from CDC), and the linked death record. The Fitbit users are a separate group with steps and sleep only.")
    P("The Gold layer is a star schema (facts around dimensions) plus one flat table, gold.person_summary, with one row per person. "
      f"Each result is placed in its guideline level ({c['levels']} levels for {c['measures']} measures, each level with its published source).")
    TB(["Gold table", "Rows", "Columns"], [[t["table_name"], fmt(t["rows"]), t["columns"]] for t in tables], [4500, 2000, 2000])

    H1("3. Data Fields")
    P(f"The flattened Gold dataset gold.person_summary ({c['flat_columns']} columns). The meaning of every column of every table is also stored in the "
      "database itself (audit.vw_dictionary).")
    TB(["Column", "Type", "Meaning"], [[f["column_name"], f["data_type"], f["meaning"]] for f in fields], [2600, 1100, 5300])

    H1("4. Purpose")
    P("A wrist watch measures steps and sleep every day; a blood test is done once a year at best. PulseBridge puts both side by side for the same "
      "people to answer: (1) Which check-up problems stay hidden (a high result no doctor ever mentioned)? (2) How well can age, body measures, "
      "the watch and food predict each check-up problem and death by 2019? (3) Which test should a person ask for first, and how many calories "
      "and how much salt, fiber and saturated fat fit their guidelines? The dataset was built for the Data Mining and Data Warehousing course and "
      "for a research paper, with every step checked (reconciliation, quality gates, the CDC codebook counts).")

    H1("5. File Format")
    B("CSV, UTF-8, comma separated, header row: one file per Gold table and gold_person_summary.csv (the flattened dataset). Opens in Excel, pandas, R, Power BI.")
    B("SQL Server backup (.bak) of each layer: PulseBridge_Bronze.bak, PulseBridge_Silver.bak, PulseBridge_Gold.bak (SQL Server 2022 or newer).")
    B("SQL scripts (.sql) that rebuild every layer from the raw files; one command: run_all.bat fresh.")
    B("Jupyter notebooks (.ipynb, with HTML copies) for the EDA and the models.")
    B("Missing values are empty cells (CSV) or NULL (SQL); they mean not tested, not measured or not asked, never zero.")

    H1("6. Ethical Considerations")
    B("NHANES participants gave written informed consent; the survey protocol is approved by the NCHS Research Ethics Review Board. "
      "The public-use files carry no names or addresses; people are identified only by the number SEQN.")
    B("The public-use NCHS Linked Mortality File is released by NCHS for public use with protections against re-identification described by NCHS; "
      "PulseBridge uses only alive or dead and the months followed.")
    B("The PhysioNet step counts are an open-access derivative of the same NHANES data, cited by its DOI.")
    B("The Fitbit data are crowd-sourced exports that users agreed to share (Zenodo record 53894, CC BY 4.0), identified only by a number.")
    B("PulseBridge never tries to identify anyone, links sources only by the publishers' own numbers, and publishes results as counts of groups. "
      "The app is a study tool, not a diagnosis.")

    H1("7. Potential Use Cases")
    for t in ["Screening: rank who should get a blood test first (hidden diabetes, kidney disease, high blood pressure).",
              "Teaching data warehousing: Bronze/Silver/Gold, star schema, semantic layer, lineage, reconciliation and quality gates on real data.",
              "Machine learning: predicting check-up problems and death from wearable, body and food data, with honest out-of-fold evaluation.",
              "Public health: how many high results stay hidden, by age and sex; diet against the Dietary Guidelines.",
              "Wearable research: what step counts can and cannot tell about blood, kidneys and survival."]:
        B(t)

    H1("8. Keywords")
    P("wearable devices; step count; accelerometry; NHANES; HbA1c; diabetes; cholesterol; blood pressure; kidney disease; eGFR; "
      "metabolic syndrome; mortality; dietary intake; data warehouse; medallion architecture; star schema; semantic layer; data lineage; "
      "machine learning; screening")

    H1("9. Acknowledgment")
    for s in srcs:
        B(f"{s['source_name']}: {s['publisher']}. {s['link']} ({s['license']}).")
    B("Guideline sources are cited on every row of silver.guideline (ADA 2024, NCEP ATP III, AHA/NHLBI 2005, KDIGO 2012, WHO, ACC/AHA 2017, "
      "Paluch 2022, AASM/SRS 2015, Tudor-Locke 2004, NHLBI 1998, Dietary Guidelines 2020-2025, CKD-EPI 2021, Mifflin-St Jeor 1990).")

    d.save(out / "PulseBridge_Data_Description.docx")
    (out / "PulseBridge_Data_Description.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {out / 'PulseBridge_Data_Description.docx'} and .md ({len(fields)} fields)")


if __name__ == "__main__":
    main()
