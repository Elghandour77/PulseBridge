# PulseBridge Simple

**Does your watch show what is in your blood?** A watch sees steps and sleep every day; a blood test sees sugar and cholesterol once a year at best. This warehouse puts both side by side for the same people, to find who looks fine on the watch but not in the blood, and who should get a blood test first.

The simple version of PulseBridge: 5 sources, 11 small raw files, 43 raw columns, plain names everywhere.

## The 5 sources

| Source | What we take |
|---|---|
| CDC NHANES 2013-2014 | age, sex, sugar test (HbA1c), cholesterol test, two "did a doctor tell you?" questions, watch wear and sleep minutes per day |
| PhysioNet (NHANES minute-level steps) | steps per day from the same wrist watch |
| NCHS Linked Mortality 2019 | alive or died by 31 Dec 2019 |
| Zenodo 53894 (RTI International) | daily steps and sleep of 35 real Fitbit users |
| Health guidelines (ADA, NCEP, Paluch 2022, AASM) | what counts as normal sugar, cholesterol, steps and sleep |

## The layers

| Layer | Tables | What it is |
|---|---|---|
| Bronze | 11 | one table per file, every value as text, checked against the manifest and CDC's published counts |
| Silver | 5 + reject_log | `person`, `blood_test`, `watch_day`, `outcome`, `guideline`: clean, typed, plain names, one transaction |
| Gold | 9 | star schema: `fact_blood_test`, `fact_watch_day`, `fact_outcome` around `dim_person`, `dim_measure`, `dim_level`, `dim_weekday`, `dim_dataset`; plus `person_summary` (one row per person) |

Every column has a one-line meaning: `SELECT * FROM audit.vw_dictionary`. Every cleaning rule is in `meta.cleaning_rule` in plain words.

## Run it

```bash
run_all.bat fresh
```

Rebuilds everything from an empty database (about a minute) and saves one backup per layer. Then build the 11 items for the doctor:

```bash
python 4_deliver\submission.py --zip
```

## Folders

```
1_extract\   extract.py (raw files -> small CSV), guidelines.csv
2_sql\       00 setup  10 Bronze  20 Silver  25 rollback demo  30 Gold  40 column meanings  90/91 backup and restore
3_reports\   reports.py: Bronze, Silver, Gold reports and the data journey, English and Arabic
4_deliver\   submission.py: the 11 items in the doctor's order
5_demo\      data_journey.sql: the same journey as live queries
outputs\     the raw output of every run_all step
```
