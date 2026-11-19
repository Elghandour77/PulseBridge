# PulseBridge Simple: Bronze

_Does your watch show what is in your blood? Generated 2026-11-19 23:06, batch 121629F1-49D7-42E9-BAA5-85CCE104187E._

## Summary

The raw data of 5 sources, loaded exactly as it arrived. Nothing is cleaned here.

| sources | files = tables | rows | columns | CDC counts matched | loaded twice |
|---|---|---|---|---|---|
| **5** | **11** | **191,712** | **43** | **45 / 45** | **11 / 11** |

## The 5 sources

| source | source_name | publisher | page_link | license | what_we_use |
|---|---|---|---|---|---|
| CDC | NHANES 2013-2014 | CDC, National Center for Health Statistics | https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013 | US government public data | Age, sex, the sugar (HbA1c) and cholesterol blood tests, two doctor-told questions, watch wear and sleep minutes per day |
| FITBIT | Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016 | Furberg, Brinton, Keating, Ortiz (RTI International) | https://zenodo.org/records/53894 | CC BY 4.0 | Daily steps and sleep of 35 real Fitbit users |
| GUIDELINES | Health guidelines | ADA 2024, NCEP ATP III, Paluch et al. 2022, AASM/SRS 2015 | https://diabetesjournals.org/care/issue/47/Supplement_1 | Each row cites its source | What counts as normal: sugar, cholesterol, daily steps, sleep hours |
| NCHS | NCHS Linked Mortality File, 2019 public-use | CDC, National Center for Health Statistics | https://www.cdc.gov/nchs/data-linkage/mortality-public.htm | US government public-use data | Whether each NHANES person was alive or had died by 31 Dec 2019, and the months followed |
| PHYSIONET | Minute-level step counts for NHANES 2011-2014, v1.0.2 | PhysioNet (Koffman, Crainiceanu, Muschelli) | https://physionet.org/content/minute-level-step-count-nhanes/1.0.2/ | Open access, cite DOI 10.13026/d7sw-f662 | Steps per minute from the same wrist watch, added into steps per day |

## The 11 files

Each file becomes one Bronze table. Rows and columns are checked against the manifest written by the extract step.

| landing_file | bronze_table | source | rows | manifest_rows | columns | status | contents |
|---|---|---|---:|---:|---:|---|---|
| cdc_people.csv | bronze.cdc_people | CDC | 10,175 | 10,175 | 3 | SUCCESS | One row per NHANES person: id, sex, age |
| cdc_sugar_test.csv | bronze.cdc_sugar_test | CDC | 6,979 | 6,979 | 2 | SUCCESS | HbA1c blood sugar test (%), one row per person |
| cdc_cholesterol_test.csv | bronze.cdc_cholesterol_test | CDC | 8,291 | 8,291 | 2 | SUCCESS | Total cholesterol blood test (mg/dL), one row per person |
| cdc_diabetes_question.csv | bronze.cdc_diabetes_question | CDC | 9,770 | 9,770 | 2 | SUCCESS | Has a doctor ever told you that you have diabetes? |
| cdc_cholesterol_question.csv | bronze.cdc_cholesterol_question | CDC | 6,464 | 6,464 | 2 | SUCCESS | Has a doctor ever told you that your cholesterol is high? |
| cdc_watch_days.csv | bronze.cdc_watch_days | CDC | 69,018 | 69,018 | 6 | SUCCESS | One row per person and day of wear: minutes worn awake, minutes of sleep, quality flags |
| physionet_daily_steps.csv | bronze.physionet_daily_steps | PHYSIONET | 69,018 | 69,018 | 5 | SUCCESS | One row per person and day of wear: steps that day |
| nchs_deaths.csv | bronze.nchs_deaths | NCHS | 10,175 | 10,175 | 4 | SUCCESS | One row per NHANES person: linked to the death records or not, died or not, months followed |
| fitbit_daily_steps.csv | bronze.fitbit_daily_steps | FITBIT | 1,397 | 1,397 | 4 | SUCCESS | One row per Fitbit user and date: steps |
| fitbit_sleep.csv | bronze.fitbit_sleep | FITBIT | 413 | 413 | 4 | SUCCESS | One row per Fitbit user and night: minutes asleep |
| guidelines.csv | bronze.guidelines | GUIDELINES | 12 | 12 | 9 | SUCCESS | Normal and high levels of sugar, cholesterol, steps and sleep, with the source of each |

## What every column means

Bronze keeps the publishers' own column names; this is what each one means.

| table_name | column_name | meaning |
|---|---|---|
| cdc_cholesterol_question | SEQN | NHANES person number (CDC's id for each person) |
| cdc_cholesterol_question | BPQ080 | Has a doctor ever told you that your cholesterol is high? 1 yes, 2 no, 7 refused, 9 don't know |
| cdc_cholesterol_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_cholesterol_test | LBXTC | Total cholesterol blood test, in mg/dL (blank = not tested) |
| cdc_diabetes_question | SEQN | NHANES person number (CDC's id for each person) |
| cdc_diabetes_question | DIQ010 | Has a doctor ever told you that you have diabetes? 1 yes, 2 no, 3 borderline, 7 refused, 9 don't know |
| cdc_people | SEQN | NHANES person number (CDC's id for each person) |
| cdc_people | RIAGENDR | Sex as CDC codes it: 1 = male, 2 = female |
| cdc_people | RIDAGEYR | Age in years at the interview (80 means 80 or older) |
| cdc_sugar_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_sugar_test | LBXGH | HbA1c blood sugar test, in % (blank = not tested) |
| cdc_watch_days | SEQN | NHANES person number (CDC's id for each person) |
| cdc_watch_days | PAXDAYD | Day of wear: the 1st to 9th day the watch was worn |
| cdc_watch_days | PAXDAYWD | Day of the week: 1 = Sunday ... 7 = Saturday |
| cdc_watch_days | PAXWWMD | Minutes the watch was worn while awake that day |
| cdc_watch_days | PAXSWMD | Minutes the watch was worn while asleep that day |
| cdc_watch_days | PAXQFD | Number of data-quality flags that day (0 = clean) |
| fitbit_daily_steps | Id | Fitbit user number |
| fitbit_daily_steps | ActivityDate | Date, month/day/year |
| fitbit_daily_steps | TotalSteps | Steps that day |
| fitbit_daily_steps | export_file | Which of the 2 Fitbit export files the row came from |
| fitbit_sleep | Id | Fitbit user number |
| fitbit_sleep | SleepDay | Date of the night |
| fitbit_sleep | TotalMinutesAsleep | Minutes asleep that night |
| fitbit_sleep | export_file | Which of the 2 Fitbit export files the row came from |
| guidelines | measure | What is measured: sugar_hba1c, cholesterol, steps or sleep_hours |
| guidelines | level | Name of the level, e.g. normal, prediabetes, diabetes |
| guidelines | low | The level starts at this value (empty = no lower limit) |
| guidelines | high | The level ends below this value (empty = no upper limit) |
| guidelines | unit | Unit of low and high |
| guidelines | age_from | Youngest age the level applies to (empty = all ages) |
| guidelines | age_to | Oldest age the level applies to (empty = all ages) |
| guidelines | meaning | The level in plain words |
| guidelines | source | The published guideline the level comes from |
| nchs_deaths | SEQN | NHANES person number (CDC's id for each person) |
| nchs_deaths | ELIGSTAT | Linked to the death records? 1 = yes, 2 = under 18 (not linked), 3 = not enough information |
| nchs_deaths | MORTSTAT | 0 = alive, 1 = died by 31 Dec 2019 (a dot when not linked) |
| nchs_deaths | PERMTH_EXM | Months from the exam to death or to 31 Dec 2019 (a dot when there was no exam) |
| physionet_daily_steps | SEQN | NHANES person number (CDC's id for each person) |
| physionet_daily_steps | PAXDAYM | Day of wear (the same as PAXDAYD in the CDC file) |
| physionet_daily_steps | PAXDAYWM | Day of the week, 1 = Sunday (the same as PAXDAYWD in the CDC file) |
| physionet_daily_steps | steps | Steps that day: the 1,440 minute counts of PhysioNet added up by the extract step |
| physionet_daily_steps | minutes_with_data | Minutes of that day that have a step count |

## Checked against CDC

CDC prints how many people gave each answer. Our Bronze counts the same.

> **proof**: 45 of 45 published counts match Bronze exactly.

| cdc_file | variable | code | description | published_count | bronze_count | result |
|---|---|---|---|---:|---:|---|
| BPQ_H | BPQ080 | . | Missing | 0 | 0 | MATCH |
| BPQ_H | BPQ080 | 1 | Yes | 2,037 | 2,037 | MATCH |
| BPQ_H | BPQ080 | 2 | No | 4,391 | 4,391 | MATCH |
| BPQ_H | BPQ080 | 7 | Refused | 0 | 0 | MATCH |
| BPQ_H | BPQ080 | 9 | Don't know | 36 | 36 | MATCH |
| DEMO_H | RIAGENDR | . | Missing | 0 | 0 | MATCH |
| DEMO_H | RIAGENDR | 1 | Male | 5,003 | 5,003 | MATCH |
| DEMO_H | RIAGENDR | 2 | Female | 5,172 | 5,172 | MATCH |
| DEMO_H | RIDAGEYR | . | Missing | 0 | 0 | MATCH |
| DEMO_H | RIDAGEYR | 0 to 79 | Range of Values | 9,823 | 9,823 | MATCH |
| DEMO_H | RIDAGEYR | 80 | 80 years of age and over | 352 | 352 | MATCH |
| DIQ_H | DIQ010 | . | Missing | 1 | 1 | MATCH |
| DIQ_H | DIQ010 | 1 | Yes | 737 | 737 | MATCH |
| DIQ_H | DIQ010 | 2 | No | 8,841 | 8,841 | MATCH |
| DIQ_H | DIQ010 | 3 | Borderline | 185 | 185 | MATCH |
| DIQ_H | DIQ010 | 7 | Refused | 1 | 1 | MATCH |
| DIQ_H | DIQ010 | 9 | Don't know | 5 | 5 | MATCH |
| GHB_H | LBXGH | . | Missing | 336 | 336 | MATCH |
| GHB_H | LBXGH | 3.5 to 17.5 | Range of Values | 6,643 | 6,643 | MATCH |
| PAXDAY_H | PAXDAYD | < blank > | Missing | 0 | 0 | MATCH |
| PAXDAY_H | PAXDAYD | 1 | 1st day of wear | 7,776 | 7,776 | MATCH |
| PAXDAY_H | PAXDAYD | 2 | 2nd day of wear | 7,769 | 7,769 | MATCH |
| PAXDAY_H | PAXDAYD | 3 | 3rd day of wear | 7,732 | 7,732 | MATCH |
| PAXDAY_H | PAXDAYD | 4 | 4th day of wear | 7,702 | 7,702 | MATCH |
| PAXDAY_H | PAXDAYD | 5 | 5th day of wear | 7,671 | 7,671 | MATCH |
| PAXDAY_H | PAXDAYD | 6 | 6th day of wear | 7,641 | 7,641 | MATCH |
| PAXDAY_H | PAXDAYD | 7 | 7th day of wear | 7,610 | 7,610 | MATCH |
| PAXDAY_H | PAXDAYD | 8 | 8th day of wear | 7,580 | 7,580 | MATCH |
| PAXDAY_H | PAXDAYD | 9 | 9th day of wear | 7,537 | 7,537 | MATCH |
| PAXDAY_H | PAXDAYWD | < blank > | Missing | 0 | 0 | MATCH |
| PAXDAY_H | PAXDAYWD | 1 | Sunday | 11,358 | 11,358 | MATCH |
| PAXDAY_H | PAXDAYWD | 2 | Monday | 10,641 | 10,641 | MATCH |
| PAXDAY_H | PAXDAYWD | 3 | Tuesday | 9,521 | 9,521 | MATCH |
| PAXDAY_H | PAXDAYWD | 4 | Wednesday | 9,035 | 9,035 | MATCH |
| PAXDAY_H | PAXDAYWD | 5 | Thursday | 9,140 | 9,140 | MATCH |
| PAXDAY_H | PAXDAYWD | 6 | Friday | 9,029 | 9,029 | MATCH |
| PAXDAY_H | PAXDAYWD | 7 | Saturday | 10,294 | 10,294 | MATCH |
| PAXDAY_H | PAXQFD | . | Missing | 0 | 0 | MATCH |
| PAXDAY_H | PAXQFD | 0 to 3110 | Range of Values | 69,018 | 69,018 | MATCH |
| PAXDAY_H | PAXSWMD | . | Missing | 0 | 0 | MATCH |
| PAXDAY_H | PAXSWMD | 0 to 1440 | Range of Values | 69,018 | 69,018 | MATCH |
| PAXDAY_H | PAXWWMD | . | Missing | 0 | 0 | MATCH |
| PAXDAY_H | PAXWWMD | 0 to 1438 | Range of Values | 69,018 | 69,018 | MATCH |
| TCHOL_H | LBXTC | . | Missing | 667 | 667 | MATCH |
| TCHOL_H | LBXTC | 69 to 813 | Range of Values | 7,624 | 7,624 | MATCH |

## Loaded twice, same result

Running the load again does not add rows: each table is emptied first.

| table_name | previous_run_rows | latest_run_rows | result |
|---|---:|---:|---|
| bronze.cdc_people | 10,175 | 10,175 | IDENTICAL |
| bronze.cdc_sugar_test | 6,979 | 6,979 | IDENTICAL |
| bronze.cdc_cholesterol_test | 8,291 | 8,291 | IDENTICAL |
| bronze.cdc_diabetes_question | 9,770 | 9,770 | IDENTICAL |
| bronze.cdc_cholesterol_question | 6,464 | 6,464 | IDENTICAL |
| bronze.cdc_watch_days | 69,018 | 69,018 | IDENTICAL |
| bronze.physionet_daily_steps | 69,018 | 69,018 | IDENTICAL |
| bronze.nchs_deaths | 10,175 | 10,175 | IDENTICAL |
| bronze.fitbit_daily_steps | 1,397 | 1,397 | IDENTICAL |
| bronze.fitbit_sleep | 413 | 413 | IDENTICAL |
| bronze.guidelines | 12 | 12 | IDENTICAL |

