"""PulseBridge: one descriptive file for every Gold table, explaining every column in detail.

    python 4_deliver/gold_dictionary.py [--out <folder>]

Writes <out>/gold_dictionary/<table>.md (one per Gold table), <out>/gold_dictionary/README.md (the index)
and <out>/PulseBridge_Gold_Dictionary.xlsx (one sheet per table). Default out: warehouse/reports.

For each table: what one row is, the keys, the row count, where the rows come from (original file, Bronze, Silver)
and the rules that made them. For each column: type, keys, meaning (the MS_Description stored on the column),
how it is made (rules, Silver, Bronze, original file), and its values read from the database now: count, missing,
min / quartiles / mean / max for numbers, every value with its count for categories, and the guideline levels
behind every *_level column. Nothing is typed by hand except the table-level text below.
"""
import argparse, sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
from render import DB   # noqa: E402
from reports import column_lineage   # noqa: E402

# what each table is; the rows and keys are read from the database
TABLES = {
    "dim_person": dict(
        kind="dimension", row="one person of the study (an NHANES adult aged 20-79 or a Fitbit user)",
        what="Who each person is: age, sex, and whether a doctor ever told them they have diabetes, high cholesterol, high blood pressure or weak kidneys.",
        silver="silver.person", bronze="bronze.cdc_people, bronze.cdc_diabetes_question, bronze.cdc_bp_cholesterol_questions, bronze.cdc_kidney_question, bronze.fitbit_daily_steps",
        files="DEMO_H.XPT, DIQ_H.XPT, BPQ_H.XPT, KIQ_U_H.XPT (CDC NHANES 2013-2014); the Fitbit export (Zenodo 53894)",
        rules=["P1", "P2", "P3", "P4", "P5", "P6", "K1"]),
    "dim_dataset": dict(
        kind="dimension", row="one dataset", what="The two populations in the warehouse and the sources behind each.",
        silver="silver.person (dataset)", bronze="-", files="meta.source", rules=[]),
    "dim_measure": dict(
        kind="dimension", row="one thing that is measured (a blood test, an exam value, a watch or food value, or a calculated value)",
        what="The list of measures with their names, units and how they are measured; every check-up value and every guideline level points here.",
        silver="meta.measure", bronze="-", files="written in 2_sql/00_setup.sql from the CDC codebooks", rules=[]),
    "dim_level": dict(
        kind="dimension", row="one guideline level of one measure (for example HbA1c 5.7 to below 6.5 % = prediabetes)",
        what="The semantic layer: every published threshold stored as data, with its severity, sex and age limits and its source. gold.fn_level turns any value into one of these rows.",
        silver="silver.guideline", bronze="bronze.guidelines", files="warehouse/1_extract/guidelines.csv (typed from the published guidelines)",
        rules=["L1"]),
    "dim_weekday": dict(
        kind="dimension", row="one day of the week", what="Day names and the weekend flag, to compare weekday and weekend activity.",
        silver="-", bronze="-", files="generated in 2_sql/30_gold.sql", rules=[]),
    "fact_checkup": dict(
        kind="fact", row="one check-up result of one person (person x measure)",
        what="Every blood test, urine test and exam value, cleaned, with its guideline level. Long format: one row per result, not one column per test.",
        silver="silver.checkup", bronze="bronze.cdc_sugar_test, cdc_fasting_sugar_test, cdc_cholesterol_test, cdc_hdl_test, cdc_triglyceride_test, cdc_kidney_blood_test, cdc_kidney_urine_test, cdc_blood_count, cdc_body, cdc_blood_pressure",
        files="GHB_H, GLU_H, TCHOL_H, HDL_H, TRIGLY_H, BIOPRO_H, ALB_CR_H, CBC_H, BMX_H, BPX_H (.XPT, CDC NHANES 2013-2014)",
        rules=["C1", "C2", "C3", "C4", "K1", "L1"]),
    "fact_food_day": dict(
        kind="fact", row="one person's first day of food recall (24-hour dietary interview)",
        what="Energy and nutrients eaten in one day, as recorded by NHANES interviewers.",
        silver="silver.food_day", bronze="bronze.cdc_food_day", files="DR1TOT_H.XPT (CDC NHANES 2013-2014)", rules=["F1", "F2", "K1"]),
    "fact_watch_day": dict(
        kind="fact", row="one day of wear of one person (person x day number)",
        what="Daily steps, sleep and wear time from the wrist device, with the flag that says whether the day is complete enough to use.",
        silver="silver.watch_day", bronze="bronze.physionet_daily_steps, bronze.cdc_watch_days, bronze.fitbit_daily_steps, bronze.fitbit_sleep",
        files="nhanes_1440_scsslsteps.csv.xz (PhysioNet), PAXDAY_H.XPT (CDC), the two Fitbit exports (Zenodo 53894)",
        rules=["W1", "W2", "W3", "W4", "W5", "W6", "K1"]),
    "fact_outcome": dict(
        kind="fact", row="one NHANES person linked to the death records",
        what="Whether the person died by 31 December 2019 and how long they were followed after the exam.",
        silver="silver.outcome", bronze="bronze.nchs_deaths", files="NHANES_2013_2014_MORT_2019_PUBLIC.dat (NCHS linked mortality file)",
        rules=["O1", "O2", "K1"]),
    "person_summary": dict(
        kind="flat table", row="one person, with every feature and outcome side by side",
        what="The flattened Gold dataset used for analysis and machine learning: the watch averages, body measures, every test with its level, the business rules (kidney disease, metabolic syndrome, unrecognized conditions), one day of food, energy needs and death.",
        silver="all Silver tables, through the Gold facts and dimensions", bronze="all", files="all original files",
        rules=["A1", "L1", "L2", "K2", "M1", "H1", "H2", "H3", "H4", "D1", "E1", "E2"]),
}

# the measure behind each *_level column (bp_level combines two, rule L2)
LEVEL_OF = {"steps_level": "steps", "sleep_level": "sleep_hours", "activity_level": "activity", "bmi_level": "bmi", "waist_level": "waist",
            "bp_level": ("systolic_bp", "diastolic_bp"), "sugar_level": "sugar_hba1c", "fasting_sugar_level": "fasting_sugar",
            "cholesterol_level": "cholesterol", "hdl_level": "hdl", "ldl_level": "ldl", "triglycerides_level": "triglycerides",
            "egfr_level": "egfr", "urine_acr_level": "urine_acr", "hemoglobin_level": "hemoglobin", "sat_fat_level": "sat_fat_pct",
            "fiber_level": "fiber_per_1000kcal", "sodium_level": "sodium"}
# where the columns of the star-schema tables come from (person_summary uses reports.column_lineage)
STAR = {
    ("dim_person", "person_id"): ("P1", "silver.person.person_id", "cdc_people.SEQN; fitbit_daily_steps.Id"),
    ("dim_person", "dataset"): ("P1", "silver.person.dataset", "-"),
    ("dim_person", "age"): ("P2", "silver.person.age", "cdc_people.RIDAGEYR"),
    ("dim_person", "age_group"): ("P2", "from age", "cdc_people.RIDAGEYR"),
    ("dim_person", "sex"): ("P3", "silver.person.sex", "cdc_people.RIAGENDR"),
    ("dim_person", "told_diabetes"): ("P4", "silver.person.told_diabetes", "cdc_diabetes_question.DIQ010"),
    ("dim_person", "told_high_cholesterol"): ("P5", "silver.person.told_high_cholesterol", "cdc_bp_cholesterol_questions.BPQ080"),
    ("dim_person", "told_high_bp"): ("P5", "silver.person.told_high_bp", "cdc_bp_cholesterol_questions.BPQ020"),
    ("dim_person", "told_kidney_disease"): ("P6", "silver.person.told_kidney_disease", "cdc_kidney_question.KIQ022"),
    ("fact_checkup", "value"): ("C1, C2, C3, C4", "silver.checkup.value", "the test column of each CDC file (see gold.dim_measure and meta.measure.comes_from)"),
    ("fact_checkup", "level_key"): ("L1", "gold.fn_level(measure, value, age, sex)", "-"),
    ("fact_food_day", "kcal"): ("F1, F2", "silver.food_day.kcal", "cdc_food_day.DR1TKCAL"),
    ("fact_food_day", "protein_g"): ("F1, F2", "silver.food_day.protein_g", "cdc_food_day.DR1TPROT"),
    ("fact_food_day", "carbs_g"): ("F1, F2", "silver.food_day.carbs_g", "cdc_food_day.DR1TCARB"),
    ("fact_food_day", "sugar_g"): ("F1, F2", "silver.food_day.sugar_g", "cdc_food_day.DR1TSUGR"),
    ("fact_food_day", "fiber_g"): ("F1, F2", "silver.food_day.fiber_g", "cdc_food_day.DR1TFIBE"),
    ("fact_food_day", "fat_g"): ("F1, F2", "silver.food_day.fat_g", "cdc_food_day.DR1TTFAT"),
    ("fact_food_day", "sat_fat_g"): ("F1, F2", "silver.food_day.sat_fat_g", "cdc_food_day.DR1TSFAT"),
    ("fact_food_day", "sodium_mg"): ("F1, F2", "silver.food_day.sodium_mg", "cdc_food_day.DR1TSODI"),
    ("fact_watch_day", "day_no"): ("W1", "silver.watch_day.day_no", "NHANES: physionet_daily_steps.PAXDAYM, matched to cdc_watch_days.PAXDAYD; Fitbit: 1, 2, 3 ... in date order of fitbit_daily_steps.ActivityDate"),
    ("fact_watch_day", "steps"): ("W1, W3, W4", "silver.watch_day.steps", "physionet_daily_steps.steps (the 1,440 minute columns of the PhysioNet file added into one number per day by 1_extract); fitbit_daily_steps.TotalSteps"),
    ("fact_watch_day", "sleep_hours"): ("W5, W6", "silver.watch_day.sleep_hours", "cdc_watch_days.PAXSWMD; fitbit_sleep.TotalMinutesAsleep"),
    ("fact_watch_day", "worn_hours"): ("W6", "silver.watch_day.worn_hours", "cdc_watch_days.PAXWWMD, PAXSWMD"),
    ("fact_watch_day", "full_day"): ("W2, W3", "silver.watch_day.full_day", "cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD"),
    ("fact_outcome", "died"): ("O1, O2", "silver.outcome.died", "nchs_deaths.MORTSTAT"),
    ("fact_outcome", "months_followed"): ("O2", "silver.outcome.months_followed", "nchs_deaths.PERMTH_EXM"),
    ("fact_outcome", "years_followed"): ("O2", "months_followed / 12, one decimal", "nchs_deaths.PERMTH_EXM"),
}


def fmt(v, dec=1):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, (int,)) or (isinstance(v, float) and float(v).is_integer() and abs(v) >= 100):
        return f"{int(v):,}"
    return f"{v:,.{dec}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(WAREHOUSE / "reports"))
    a = ap.parse_args()
    out = Path(a.out); folder = out / "gold_dictionary"; folder.mkdir(parents=True, exist_ok=True)
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")

    cols = pd.DataFrame(db.rows("""
        SELECT t.name AS table_name, c.column_id, c.name AS column_name, ty.name AS data_type, c.max_length, c.precision, c.scale, c.is_nullable,
               CAST(ep.value AS NVARCHAR(400)) AS meaning,
               CASE WHEN EXISTS (SELECT 1 FROM sys.index_columns ic JOIN sys.indexes i ON i.object_id = ic.object_id AND i.index_id = ic.index_id
                                 WHERE i.is_primary_key = 1 AND ic.object_id = c.object_id AND ic.column_id = c.column_id) THEN 1 ELSE 0 END AS is_pk,
               (SELECT TOP 1 OBJECT_SCHEMA_NAME(fk.referenced_object_id) + '.' + OBJECT_NAME(fk.referenced_object_id)
                FROM sys.foreign_key_columns fk WHERE fk.parent_object_id = c.object_id AND fk.parent_column_id = c.column_id) AS refers_to
        FROM sys.columns c JOIN sys.tables t ON t.object_id = c.object_id JOIN sys.types ty ON ty.user_type_id = c.user_type_id
        LEFT JOIN sys.extended_properties ep ON ep.major_id = c.object_id AND ep.minor_id = c.column_id AND ep.name = 'MS_Description'
        WHERE SCHEMA_NAME(t.schema_id) = 'gold' ORDER BY t.name, c.column_id"""))
    rules = {r["rule_id"]: r for r in db.rows("SELECT rule_id, layer, table_name, rule_text FROM meta.cleaning_rule")}
    levels = pd.DataFrame(db.rows("""SELECT m.measure, m.unit, l.level, l.severity, l.sex, l.low, l.high, l.age_from, l.age_to, l.factor, l.source
                                     FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key ORDER BY m.measure, l.level_key"""))
    units = {r["measure"]: r["unit"] for r in db.rows("SELECT measure, unit FROM gold.dim_measure")}
    lin = {}
    for gcols, rl, silver, bronze, ofile in column_lineage(db):
        for g in gcols.replace(" (+ levels)", "").split(","):
            lin[g.strip()] = (rl, silver, (bronze + (f" ({ofile})" if ofile else "")) if bronze else (ofile or "-"))
    for k in ("sat_fat_level", "fiber_level", "sodium_level"):
        lin[k] = ("L1", f"from {LEVEL_OF[k]}", "cdc_food_day (DR1TOT_H)")

    def typ(r):
        t = r.data_type
        if t in ("varchar", "nvarchar"):
            return f"{t}({r.max_length // (2 if t == 'nvarchar' else 1)})"
        if t == "decimal":
            return f"decimal({r.precision},{r.scale})"
        return t

    index_rows, sheets = [], {}
    for tname, info in TABLES.items():
        data = pd.DataFrame(db.rows(f"SELECT * FROM gold.{tname}"))
        tc = cols[cols.table_name == tname]
        n = len(data)
        pk = ", ".join(tc[tc.is_pk == 1].column_name)
        md = [f"# gold.{tname}", "", f"**{info['what']}**", "",
              "| | |", "|---|---|",
              f"| Kind | {info['kind']} |", f"| One row is | {info['row']} |", f"| Rows | {n:,} |", f"| Columns | {len(tc)} |",
              f"| Primary key | {pk or '-'} |",
              f"| Foreign keys | {'; '.join(f'{r.column_name} -> {r.refers_to}' for r in tc.itertuples() if r.refers_to) or '-'} |",
              f"| Built from (Silver) | {info['silver']} |", f"| Bronze tables | {info['bronze']} |", f"| Original files | {info['files']} |",
              f"| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |", ""]
        if info["rules"]:
            md += ["## Rules applied to this table", "", "| Rule | Layer | Rule text |", "|---|---|---|"]
            md += [f"| {k} | {rules[k]['layer']} | {rules[k]['rule_text']} |" for k in info["rules"] if k in rules] + [""]
        md += ["## Columns at a glance", "", "| # | Column | Type | Null | Key | Meaning |", "|---|---|---|---|---|---|"]
        for r in tc.itertuples():
            key = "PK" if r.is_pk else ""
            if r.refers_to:
                key = (key + ", " if key else "") + f"FK -> {r.refers_to}"
            md.append(f"| {r.column_id} | `{r.column_name}` | {typ(r)} | {'yes' if r.is_nullable else 'no'} | {key} | {r.meaning or ''} |")
        md += ["", "## Every column in detail", ""]
        sheet = []
        for r in tc.itertuples():
            s = data[r.column_name] if r.column_name in data else pd.Series(dtype=object)
            filled = int(s.notna().sum()); miss = n - filled
            md += [f"### {r.column_id}. `{r.column_name}`", "", f"- **Meaning:** {r.meaning or ''}",
                   f"- **Type:** {typ(r)}, {'may be empty' if r.is_nullable else 'never empty'}" +
                   (", primary key" if r.is_pk else "") + (f", refers to {r.refers_to}" if r.refers_to else "")]
            how = lin.get(r.column_name) if tname == "person_summary" else STAR.get((tname, r.column_name))
            if how:
                rl, silver, bronze = how
                rule_txt = "; ".join(f"{k}: {rules[k]['rule_text']}" for k in [x.strip() for x in rl.replace("H1-H4", "H1, H2, H3, H4").replace(" (activity)", "").split(",")] if k in rules)
                md += [f"- **How it is made:** from {silver}; Bronze: {bronze}", f"- **Rules:** {rule_txt or rl}"]
            elif r.refers_to or r.is_pk:
                md += ["- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to"]
            md.append(f"- **Filled:** {filled:,} of {n:,} rows ({100 * filled / n:.1f} %); empty in {miss:,}" if n else "- **Filled:** table empty")
            num = pd.to_numeric(s, errors="coerce") if r.data_type not in ("varchar", "nvarchar", "bit") else None
            stat = {}
            if num is not None and num.notna().any() and not r.is_pk and not r.refers_to:
                q = num.dropna()
                stat = dict(min=q.min(), p25=q.quantile(.25), median=q.median(), mean=q.mean(), p75=q.quantile(.75), max=q.max())
                unit = ""
                if tname == "person_summary":
                    unit = {"weight_kg": "kg", "height_cm": "cm", "waist_cm": "cm", "bmi": "kg/m2"}.get(r.column_name, units.get(r.column_name, ""))
                md.append(f"- **Values{f' ({unit})' if unit else ''}:** min {fmt(stat['min'])}, 25th percentile {fmt(stat['p25'])}, "
                          f"median {fmt(stat['median'])}, mean {fmt(stat['mean'])}, 75th percentile {fmt(stat['p75'])}, max {fmt(stat['max'])}")
            vc = None
            if r.data_type in ("varchar", "nvarchar", "bit", "tinyint") and s.nunique() <= 15 and not r.is_pk and not r.refers_to:
                vc = s.astype(object).where(s.notna(), "(empty)").map(lambda v: {True: "1", False: "0"}.get(v, v) if isinstance(v, bool) else v).value_counts()
                md.append("- **Values:** " + "; ".join(f"`{k}` {v:,} ({100 * v / n:.1f} %)" for k, v in vc.items()))
            m = LEVEL_OF.get(r.column_name)
            if m:
                ms = m if isinstance(m, tuple) else (m,)
                lv = levels[levels.measure.isin(ms)]
                md += ["- **Guideline levels behind it** (gold.dim_level, rule L1" + (", the worse of the two numbers, rule L2" if isinstance(m, tuple) else "") + "):", "",
                       "  | Measure | Level | Severity | Sex | From | Below | Ages | Source |", "  |---|---|---|---|---|---|---|---|"]
                for l in lv.itertuples():
                    ages = f"{int(l.age_from)}-{int(l.age_to)}" if pd.notna(l.age_from) else "all"
                    md.append(f"  | {l.measure} ({l.unit}) | {l.level} | {l.severity} | {l.sex or 'both'} | {fmt(l.low) if pd.notna(l.low) else ''} | "
                              f"{fmt(l.high) if pd.notna(l.high) else ''} | {ages} | {l.source} |")
            md.append("")
            sheet.append({"#": r.column_id, "column": r.column_name, "type": typ(r), "nullable": "yes" if r.is_nullable else "no",
                          "key": ("PK " if r.is_pk else "") + (f"FK -> {r.refers_to}" if r.refers_to else ""), "meaning": r.meaning,
                          "made_from_silver": how[1] if how else "", "bronze_and_file": how[2] if how else "", "rules": how[0] if how else "",
                          "filled": filled, "missing_pct": round(100 * miss / n, 1) if n else None,
                          **{k: (round(float(v), 2) if v is not None else None) for k, v in stat.items()},
                          "values": "; ".join(f"{k}: {v:,}" for k, v in vc.items()) if vc is not None else ""})
        (folder / f"{tname}.md").write_text("\n".join(md), encoding="utf-8")
        sheets[tname] = pd.DataFrame(sheet)
        index_rows.append(f"| [gold.{tname}]({tname}.md) | {info['kind']} | {info['row']} | {n:,} | {len(tc)} |")

    (folder / "README.md").write_text("\n".join([
        "# PulseBridge Gold layer: one descriptive file per table", "",
        "Generated by `4_deliver/gold_dictionary.py` from the database: the meaning of each column is the description stored on it "
        "(`audit.vw_dictionary`), the lineage and rules come from `meta.cleaning_rule` and the lineage report, and every count and statistic is computed now.", "",
        "| Table | Kind | One row is | Rows | Columns |", "|---|---|---|---|---|", *index_rows, "",
        "The same content, one sheet per table: `../PulseBridge_Gold_Dictionary.xlsx`."]), encoding="utf-8")
    with pd.ExcelWriter(out / "PulseBridge_Gold_Dictionary.xlsx") as xw:
        for t, df in sheets.items():
            df.to_excel(xw, sheet_name=t[:31], index=False)
            ws = xw.sheets[t[:31]]
            for col, w in zip("ABCDEFGHIJKLMNOPQRSTU", (4, 24, 14, 8, 26, 60, 34, 50, 14, 8, 10, 9, 9, 9, 9, 9, 9, 60)):
                ws.column_dimensions[col].width = w
            ws.freeze_panes = "C2"
    print(f"wrote {len(TABLES)} table files to {folder} and {out / 'PulseBridge_Gold_Dictionary.xlsx'}")


if __name__ == "__main__":
    main()
