"""Build the PulseBridge app: one HTML file with the Gold numbers it needs inside it (no server, no database at run time).

    python 6_app/build_app.py

Reads gold.* and silver.guideline from the pulsebridge database, writes PulseBridge/app/PulseBridge.html.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
PROJECT = WAREHOUSE.parent
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
from render import DB   # noqa: E402


def num(v):
    if v is None:
        return None
    try:
        f = float(v)
        return int(f) if f.is_integer() else round(f, 4)          # 4 decimals: keeps factors such as 1.725 exact
    except (TypeError, ValueError):
        return v


def clean(rows):
    return [{k: num(v) if not isinstance(v, str) else v for k, v in r.items()} for r in rows]


def main():
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")
    cell_sql = """
        SELECT {keys}, COUNT(*) AS people,
               SUM(IIF(sugar_level IS NOT NULL, 1, 0)) AS sugar_tested, SUM(IIF(sugar_level = 'diabetes', 1, 0)) AS diabetes,
               SUM(IIF(hidden_high_sugar IS NOT NULL, 1, 0)) AS hidden_sugar_base, SUM(IIF(hidden_high_sugar = 1, 1, 0)) AS hidden_sugar,
               SUM(IIF(cholesterol_level IS NOT NULL, 1, 0)) AS chol_tested, SUM(IIF(cholesterol_level = 'high', 1, 0)) AS high_chol,
               SUM(IIF(hidden_high_cholesterol IS NOT NULL, 1, 0)) AS hidden_chol_base, SUM(IIF(hidden_high_cholesterol = 1, 1, 0)) AS hidden_chol,
               SUM(IIF(died IS NOT NULL, 1, 0)) AS linked, SUM(IIF(died = 1, 1, 0)) AS deaths, SUM(IIF(died IS NOT NULL, years_followed, 0)) AS person_years
        FROM gold.person_summary WHERE dataset = 'NHANES' AND steps_level IS NOT NULL GROUP BY {keys}"""
    data = {
        "cells": clean(db.rows(cell_sql.format(keys="age_group, sex, steps_level"))),
        "cells_both_sexes": clean(db.rows(cell_sql.format(keys="age_group, steps_level"))),
        "measures": clean(db.rows("SELECT measure, unit, plausible_low, plausible_high FROM meta.measure WHERE plausible_low IS NOT NULL")),
        "guidelines": clean(db.rows("SELECT measure, level, severity, sex, low, high, unit, age_from, age_to, factor, meaning, source FROM silver.guideline ORDER BY guideline_id")),
        "steps_vs_sugar": clean(db.rows("SELECT * FROM gold.vw_steps_vs_sugar")),
        "steps_vs_death": clean(db.rows("SELECT * FROM gold.vw_steps_vs_death")),
        "hidden_by_age": clean(db.rows("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all'")),
        "weekday": clean(db.rows("SELECT * FROM gold.vw_weekday_steps")),
        "diet_by_age": clean(db.rows("SELECT * FROM gold.vw_diet_by_age")),
        # the models: the app runs the logistic regressions of 7_ml/models.ipynb on the phone; the map shows what each step sees
        "models": json.loads((WAREHOUSE / "ml_outputs" / "app_model.json").read_text(encoding="utf-8")),
        "visibility": clean(db.rows("""SELECT m.target, m.rung, m.model, m.roc_auc, m.roc_auc_low, m.roc_auc_high, m.people, m.positives
                                       FROM ml.metric m WHERE m.run_id = (SELECT MAX(run_id) FROM ml.run)
                                         AND m.roc_auc = (SELECT MAX(x.roc_auc) FROM ml.metric x WHERE x.run_id = m.run_id AND x.target = m.target AND x.rung = m.rung)""")),
        "sources": db.rows("SELECT source_id, source_name, publisher, link, license, what_we_use FROM meta.source ORDER BY CASE source_id WHEN 'CDC' THEN 1 WHEN 'PHYSIONET' THEN 2 WHEN 'NCHS' THEN 3 WHEN 'FITBIT' THEN 4 ELSE 5 END"),
        "examples": clean(db.rows("""SELECT s.person_id, s.age, s.sex, s.avg_steps, s.avg_sleep_hours, s.weight_kg, s.height_cm, s.waist_cm,
                                            s.told_diabetes, s.told_high_cholesterol, s.told_high_bp, s.told_kidney_disease, s.sugar_hba1c, s.cholesterol
                                     FROM gold.person_summary s WHERE s.person_id IN ('NHANES-73595', 'FITBIT-1503960366')""")),
        "counts": clean([db.one("""SELECT
            (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'bronze') AS bronze_tables,
            (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'silver') AS silver_tables,
            (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'gold') AS gold_tables,
            (SELECT SUM(row_count) FROM audit.extract_manifest) AS raw_rows,
            (SELECT COUNT(*) FROM silver.person WHERE dataset = 'NHANES') AS adults,
            (SELECT COUNT(*) FROM silver.person WHERE dataset = 'FITBIT') AS fitbit_users,
            (SELECT COUNT(*) FROM silver.watch_day) AS watch_days,
            (SELECT COUNT(*) FROM silver.checkup) AS checkup_results,
            (SELECT COUNT(*) FROM silver.food_day) AS food_records,
            (SELECT COUNT(*) FROM ml.metric WHERE run_id = (SELECT MAX(run_id) FROM ml.run)) AS models_scored,
            (SELECT COUNT(*) FROM silver.outcome) AS linked,
            (SELECT SUM(CAST(died AS INT)) FROM silver.outcome) AS deaths,
            (SELECT COUNT(*) FROM audit.quality_gate WHERE passed = 1 AND batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC)) AS gates_passed,
            (SELECT COUNT(*) FROM audit.quality_gate WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC)) AS gates""")])[0],
    }
    sug = {r["steps_level"]: r for r in data["steps_vs_sugar"]}
    data["hidden_walkers"] = {"walk_enough": sug["at_target"]["hidden_high_sugar"],
                              "all": sug["at_target"]["hidden_high_sugar"] + sug["below_target"]["hidden_high_sugar"]}
    html = (HERE / "app.html").read_text(encoding="utf-8").replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    out = PROJECT / "app"
    out.mkdir(exist_ok=True)
    (out / "PulseBridge.html").write_text(html, encoding="utf-8")
    print(f"wrote {out / 'PulseBridge.html'} ({len(html) / 1024:.0f} KB), {len(data['cells'])} groups")


if __name__ == "__main__":
    main()
