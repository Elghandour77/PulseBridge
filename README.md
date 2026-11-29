# PulseBridge

**Can a wrist watch see the yearly check-up?** A watch sees steps and sleep every day; the check-up sees blood, urine, weight and blood pressure once a year at best. This warehouse links both for the same people, with one day of what they ate and whether they were alive in 2019. Then it measures how much of the check-up the watch can predict, which problems stay hidden, and which test a person should ask for first.

## The 5 sources

| Source | What we take |
|---|---|
| CDC NHANES 2013-2014 | age, sex; the check-up: HbA1c, fasting sugar, total cholesterol, HDL, LDL, triglycerides, creatinine (eGFR), urine albumin, hemoglobin, weight, height, BMI, waist, blood pressure; 4 "did a doctor tell you?" questions; one day of food; watch wear and sleep minutes per day |
| PhysioNet (NHANES minute-level steps) | steps per day from the same wrist watch |
| NCHS Linked Mortality 2019 | alive or died by 31 Dec 2019 |
| Zenodo 53894 (RTI International) | daily steps and sleep of 35 real Fitbit users |
| Health and diet guidelines | what counts as normal for every measure, each row with its source (ADA, NCEP, AHA/NHLBI, KDIGO, WHO, ACC/AHA, Paluch, AASM, Tudor-Locke, NHLBI, Dietary Guidelines) |

## The layers

| Layer | Tables | What it is |
|---|---|---|
| Bronze | 21 | one table per file, every value as text, checked against the manifest and 114 counts CDC prints in its codebooks |
| Silver | 6 + reject_log | `person`, `checkup` (one row per person and measure), `food_day`, `watch_day`, `outcome`, `guideline`: clean, typed, plain names, one transaction, reconciliation balance 0 |
| Gold | 10 | star schema: `fact_checkup`, `fact_food_day`, `fact_watch_day`, `fact_outcome` around `dim_person`, `dim_measure`, `dim_level`, `dim_weekday`, `dim_dataset`; plus `person_summary`, the flattened dataset (one row per person) |
| semantic layer | | `gold.fn_level` (a value becomes a guideline level), business rules L, K, M, H, A, D, E in `meta.cleaning_rule`, the OLAP views |
| ML | `ml.*` | `gold.vw_ml_features` feeds the notebooks; every run is saved in `ml.run`, `ml.metric`, `ml.importance`, `ml.prediction` |

Every column has a one-line meaning: `SELECT * FROM audit.vw_dictionary`. Every rule is in `meta.cleaning_rule` in plain words.

## Run it

```bash
run_all.bat fresh
```

Rebuilds everything from an empty database, saves one backup per layer, writes the reports, and runs the EDA and models notebooks. Then:

```bash
python 6_app\build_app.py          # the app, with the models inside
python 8_diagrams\diagrams.py      # the proposed system, the star schema, the ML ladder
python 4_deliver\submission.py --zip
```

## Folders

```
1_extract\    extract.py (raw files -> small CSV), guidelines.csv
2_sql\        00 setup  10 Bronze  20 Silver  25 rollback demo  30 Gold  40 column meanings  50 ML tables  90/91 backup and restore
3_reports\    reports.py: Bronze, Silver, Gold, lineage and data journey reports, English and Arabic
4_deliver\    submission.py (the deliverables in the doctor's order), data_description.py (the Data Description file)
5_demo\       data_journey.sql: the journey as live queries
6_app\        the app (one HTML file, English and Arabic)
7_ml\         eda.ipynb, models.ipynb and the script that builds and runs them
8_diagrams\   diagrams.py
diagrams\, ml_outputs\, reports\, outputs\   what the scripts write
```
