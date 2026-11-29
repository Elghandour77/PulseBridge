# PulseBridge: Silver

_Does your watch show what is in your blood? Generated 2026-11-29 22:35, batch 495CCE56-55A9-4771-A4D7-ED74B43F7C52._

## Summary

The raw data made clean and typed, with plain column names, in one transaction.

| people | check-up results | food records | watch days | rejected rows | quality gates | balance |
|---|---|---|---|---|---|---|
| **5,452** | **73,304** | **4,776** | **41,971** | **159** | **35 / 35** | **0** |

## The 6 Silver tables

- person: one row per person (NHANES adults 20-79 and the Fitbit users)
- checkup: one row per person and measure: 9 blood and urine tests, eGFR, weight, height, BMI, waist, blood pressure
- food_day: one row per person: what was eaten in one day (calories and 8 nutrients)
- watch_day: one row per person and day of wear (steps, sleep hours, hours worn, full day or not)
- outcome: alive or died by 2019, and the months followed (NHANES)
- guideline: what counts as normal for every measure, with its published source

## The rules

Every rule in plain words, and how many rows it touched in this run.

| rule_id | table_name | rule_text | action | rows_this_run |
|---|---|---|---|---|
| C1 | checkup | A blank result means the person was not tested or measured: no row | CLEAN | 11,131 |
| C2 | checkup | A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected | REJECT | 0 + 68,292 |
| C3 | checkup | Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used | DERIVE | 10,153 |
| C4 | checkup | egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal | DERIVE | 5,012 |
| F1 | food_day | Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded | SCOPE | 480 |
| F2 | food_day | Calories and nutrients must be numbers, calories above 0, else the row is rejected | REJECT | 0 + 4,776 |
| K1 | all | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study | SCOPE | 37,695 + 4,557 + 28,420 |
| O1 | outcome | Only people linked to the death records (ELIGSTAT = 1) get a row | SCOPE | 12 |
| O2 | outcome | died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected | REJECT | 159 + 5,246 |
| P1 | person | person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 | CLEAN | 5,417 + 35 |
| P2 | person | The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded | SCOPE | 4,758 |
| P3 | person | sex: 1 = male, 2 = female (CDC codes) | CLEAN | 5,417 |
| P4 | person | told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don't know) or blank = unknown | CLEAN | 3 |
| P5 | person | told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown | CLEAN | 33 |
| P6 | person | told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown | CLEAN | 6 |
| W1 | watch_day | NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear | CLEAN | 40,598 |
| W2 | watch_day | NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags | DERIVE | 17,902 |
| W3 | watch_day | Fitbit: a day with 0 steps means the watch was not worn (full_day = 0) | DERIVE | 1,373 |
| W4 | watch_day | Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day) | DEDUP | 24 |
| W5 | watch_day | Fitbit sleep: identical rows are kept once | DEDUP | 3 |
| W6 | watch_day | sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal | CLEAN | 40,598 |

## Every row accounted for

Bronze rows = Silver rows + not applicable + out of study + duplicates + rejected. The balance is 0 everywhere.

| table | silver | rejected | duplicates | other |
|---|---:|---:|---:|---:|
| cdc_people | 5,417 | 0 | 0 | 4,758 |
| cdc_blood_count (hemoglobin) | 5,073 | 0 | 0 | 4,349 |
| cdc_blood_pressure (diastolic_bp) | 5,071 | 0 | 0 | 4,742 |
| cdc_blood_pressure (systolic_bp) | 5,082 | 0 | 0 | 4,731 |
| cdc_body (bmi) | 5,203 | 0 | 0 | 4,610 |
| cdc_body (height) | 5,213 | 0 | 0 | 4,600 |
| cdc_body (waist) | 5,009 | 0 | 0 | 4,804 |
| cdc_body (weight) | 5,209 | 0 | 0 | 4,604 |
| cdc_cholesterol_test (cholesterol) | 5,026 | 0 | 0 | 3,265 |
| cdc_fasting_sugar_test (fasting_sugar) | 2,403 | 0 | 0 | 926 |
| cdc_hdl_test (hdl) | 5,026 | 0 | 0 | 3,265 |
| cdc_kidney_blood_test (creatinine) | 5,012 | 0 | 0 | 1,967 |
| cdc_kidney_urine_test (urine_acr) | 5,159 | 0 | 0 | 3,132 |
| cdc_sugar_test (sugar_hba1c) | 5,073 | 0 | 0 | 1,906 |
| cdc_triglyceride_test (ldl) | 2,347 | 0 | 0 | 982 |
| cdc_triglyceride_test (triglycerides) | 2,386 | 0 | 0 | 943 |
| cdc_bp_cholesterol_questions | 5,417 | 0 | 0 | 1,047 |
| cdc_diabetes_question | 5,417 | 0 | 0 | 4,353 |
| cdc_kidney_question | 5,417 | 0 | 0 | 352 |
| cdc_food_day | 4,776 | 0 | 0 | 5,037 |
| cdc_watch_days | 40,598 | 0 | 0 | 28,420 |
| physionet_daily_steps | 40,598 | 0 | 0 | 28,420 |
| nchs_deaths | 5,246 | 159 | 0 | 4,770 |
| fitbit_daily_steps | 1,373 | 0 | 24 | 0 |
| fitbit_sleep | 410 | 0 | 3 | 0 |
| guidelines | 66 | 0 | 0 | 0 |

| bronze_table | silver_table | bronze_rows | silver_rows | not_applicable | out_of_study | duplicates | rejected | balance | not_applicable_means |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| cdc_people | silver.person (NHANES) | 10,175 | 5,417 | 0 | 4,758 | 0 | 0 | 0 | not applicable = - |
| cdc_blood_count (hemoglobin) | silver.checkup (hemoglobin) | 9,422 | 5,073 | 878 | 3,471 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_blood_pressure (diastolic_bp) | silver.checkup (diastolic_bp) | 9,813 | 5,071 | 2,326 | 2,416 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_blood_pressure (systolic_bp) | silver.checkup (systolic_bp) | 9,813 | 5,082 | 2,282 | 2,449 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_body (bmi) | silver.checkup (bmi) | 9,813 | 5,203 | 758 | 3,852 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_body (height) | silver.checkup (height) | 9,813 | 5,213 | 746 | 3,854 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_body (waist) | silver.checkup (waist) | 9,813 | 5,009 | 1,152 | 3,652 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_body (weight) | silver.checkup (weight) | 9,813 | 5,209 | 90 | 4,514 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_cholesterol_test (cholesterol) | silver.checkup (cholesterol) | 8,291 | 5,026 | 667 | 2,598 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_fasting_sugar_test (fasting_sugar) | silver.checkup (fasting_sugar) | 3,329 | 2,403 | 157 | 769 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_hdl_test (hdl) | silver.checkup (hdl) | 8,291 | 5,026 | 667 | 2,598 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_kidney_blood_test (creatinine) | silver.checkup (creatinine) | 6,979 | 5,012 | 426 | 1,541 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_kidney_urine_test (urine_acr) | silver.checkup (urine_acr) | 8,291 | 5,159 | 239 | 2,893 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_sugar_test (sugar_hba1c) | silver.checkup (sugar_hba1c) | 6,979 | 5,073 | 336 | 1,570 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_triglyceride_test (ldl) | silver.checkup (ldl) | 3,329 | 2,347 | 224 | 758 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_triglyceride_test (triglycerides) | silver.checkup (triglycerides) | 3,329 | 2,386 | 183 | 760 | 0 | 0 | 0 | blank result = not tested or measured |
| cdc_bp_cholesterol_questions | silver.person.told_high_bp, told_high_cholesterol | 6,464 | 5,417 | 0 | 1,047 | 0 | 0 | 0 | answers of study people become told_high_bp and told_high_cholesterol |
| cdc_diabetes_question | silver.person.told_diabetes | 9,770 | 5,417 | 0 | 4,353 | 0 | 0 | 0 | answers of study people become told_diabetes |
| cdc_kidney_question | silver.person.told_kidney_disease | 5,769 | 5,417 | 0 | 352 | 0 | 0 | 0 | answers of study people become told_kidney_disease |
| cdc_food_day | silver.food_day | 9,813 | 4,776 | 480 | 4,557 | 0 | 0 | 0 | food record not reliable or not done (rule F1) |
| cdc_watch_days | silver.watch_day (NHANES) | 69,018 | 40,598 | 0 | 28,420 | 0 | 0 | 0 | day with no PhysioNet steps row |
| physionet_daily_steps | silver.watch_day (NHANES) | 69,018 | 40,598 | 0 | 28,420 | 0 | 0 | 0 | day with no CDC wear row |
| nchs_deaths | silver.outcome | 10,175 | 5,246 | 12 | 4,758 | 0 | 159 | 0 | not linked to the death records (ELIGSTAT not 1) |
| fitbit_daily_steps | silver.watch_day (Fitbit) | 1,397 | 1,373 | 0 | 0 | 24 | 0 | 0 | not applicable = - |
| fitbit_sleep | silver.watch_day.sleep_hours (Fitbit) | 413 | 410 | 0 | 0 | 3 | 0 | 0 | night with no Fitbit step day |
| guidelines | silver.guideline | 66 | 66 | 0 | 0 | 0 | 0 | 0 | not applicable = - |

## Rejected rows and duplicates

| bronze_table | rule_id | reason | rows |
|---|---|---|---:|
| nchs_deaths | O2 | no months from the exam (PERMTH_EXM = .): the person skipped the exam | 159 |

_Examples from silver.reject_log_

| bronze_table | record_key | rule_id | reason | raw_value |
|---|---|---|---|---|
| nchs_deaths | 73565 | O2 | no months from the exam (PERMTH_EXM = .): the person skipped the exam | MORTSTAT=0 PERMTH_EXM=. |
| nchs_deaths | 73634 | O2 | no months from the exam (PERMTH_EXM = .): the person skipped the exam | MORTSTAT=0 PERMTH_EXM=. |
| nchs_deaths | 73689 | O2 | no months from the exam (PERMTH_EXM = .): the person skipped the exam | MORTSTAT=0 PERMTH_EXM=. |

_A real duplicate (rule W4): the same Fitbit user and date in both exports. The older export stopped in the middle of the day, so the newer copy is kept._

| Id | ActivityDate | TotalSteps | export_file | kept |
|---|---|---:|---|---|
| 1503960366 | 4/12/2016 | 224 | mturkfitbit_export_3.12.16-4.11.16.zip | no |
| 1503960366 | 4/12/2016 | 13162 | mturkfitbit_export_4.12.16-5.12.16.zip | yes |

## Quality gates

Recomputed from the tables after the load.

| gate_id | result | check_text | expected | actual |
|---|---|---|---|---|
| S1 | PASS | no duplicate keys (person, checkup, food day, watch day, outcome) | 0 | 0 |
| S2 | PASS | every checkup, food day, watch day and outcome belongs to a person in silver.person | 0 | 0 |
| S3 | PASS | codes are words from the allowed list (dataset, sex, measure, weekday, guideline measure and sex) | 0 | 0 |
| S4 | PASS | numbers inside their ranges (age 20-79, every checkup value in its plausible range, steps >= 0, hours 0-24, calories > 0) | 0 | 0 |
| S5 | PASS | full_day recomputed from Bronze agrees with Silver (rule W2) | 0 | 0 |
| S6 | PASS | the weekday in PhysioNet equals the weekday in CDC for every NHANES day (two sources agree) | 0 | 0 |
| S7 | PASS | every rejected row has a rule and a reason | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_people | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_kidney_blood_test (creatinine) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_sugar_test (sugar_hba1c) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_blood_pressure (systolic_bp) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_body (weight) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_blood_count (hemoglobin) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_hdl_test (hdl) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_triglyceride_test (triglycerides) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_fasting_sugar_test (fasting_sugar) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_body (height) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_cholesterol_test (cholesterol) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_triglyceride_test (ldl) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_blood_pressure (diastolic_bp) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_body (bmi) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_body (waist) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_kidney_urine_test (urine_acr) | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_diabetes_question | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_bp_cholesterol_questions | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_kidney_question | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_food_day | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: physionet_daily_steps | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: cdc_watch_days | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: nchs_deaths | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: fitbit_daily_steps | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: fitbit_sleep | 0 | 0 |
| S8 | PASS | reconciliation balance = 0: guidelines | 0 | 0 |
| S9 | PASS | every Silver row carries the batch that wrote it | 0 | 0 |
| S10 | PASS | every creatinine result has its eGFR (rule C4) | 5012 | 5012 |

## Rollback demo

The load was stopped on purpose after two tables. Everything was undone; the audit still shows the steps that ran.

| step_no | table_name | action | rule_id | rows_count | status | detail |
|---|---|---|---|---:|---|---|
| 1 | silver.* | EMPTY | - | 0 | ROLLED_BACK | all Silver tables emptied (one transaction from here to COMMIT) |
| 2 | silver.person | LOAD | P1 | 5,417 | ROLLED_BACK | NHANES adults 20-79, person_id = NHANES-<SEQN> |
| 3 | silver.person | SCOPE | P2 | 4,758 | ROLLED_BACK | NHANES people younger than 20 or 80 and older: counted, not loaded |
| 4 | silver.person | CLEAN | P3 | 5,417 | ROLLED_BACK | sex codes 1/2 written as male/female |
| 5 | silver.person | CLEAN | P4 | 3 | ROLLED_BACK | told_diabetes: rows left unknown (refused, don't know or not asked); 3 borderline = no |
| 6 | silver.person | CLEAN | P5 | 33 | ROLLED_BACK | told_high_cholesterol and told_high_bp: answers left unknown (refused, don't know or not asked) |
| 7 | silver.person | CLEAN | P6 | 6 | ROLLED_BACK | told_kidney_disease: answers left unknown (refused, don't know or not asked) |
| 8 | silver.person | LOAD | P1 | 35 | ROLLED_BACK | Fitbit users, person_id = FITBIT-<Id>; age, sex, tests and doctor answers are not in this source |
| 9 | silver.checkup | REJECT | C2 | 0 | ROLLED_BACK | results that are not a number or outside the plausible range of their measure |
| 10 | silver.checkup | LOAD | C2 | 68,292 | ROLLED_BACK | test and body results of study people (15 measures) |
| 11 | silver.checkup | DERIVE | C3 | 10,153 | ROLLED_BACK | blood pressure: average of the readings taken, bottom number 0 not used |
| 12 | silver.checkup | CLEAN | C1 | 11,131 | ROLLED_BACK | blank results = not tested or not measured: no row |
| 13 | silver.checkup | SCOPE | K1 | 37,695 | ROLLED_BACK | results of people outside the study: counted, not loaded |
| 14 | silver.checkup | DERIVE | C4 | 5,012 | ROLLED_BACK | eGFR (kidney filtering) from creatinine, age and sex, CKD-EPI 2021 |
| 15 | silver.* | ROLLBACK | - | - | FAILED | Forced failure (demo): person and checkup are loaded, nothing is committed yet |

## What every column means

| table_name | column_name | data_type | meaning |
|---|---|---|---|
| checkup | person_id | varchar | Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| checkup | measure | varchar | What was tested or measured (meta.measure): sugar_hba1c, hdl, egfr, bmi, systolic_bp ... |
| checkup | value | decimal | The result |
| checkup | unit | varchar | Unit of the result |
| checkup | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| checkup | loaded_at | datetime2 | When the row was written |
| food_day | person_id | varchar | Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| food_day | kcal | decimal | Calories eaten that day |
| food_day | protein_g | decimal | Protein, g |
| food_day | carbs_g | decimal | Carbohydrate, g |
| food_day | sugar_g | decimal | Total sugars, g |
| food_day | fiber_g | decimal | Fiber, g |
| food_day | fat_g | decimal | Fat, g |
| food_day | sat_fat_g | decimal | Saturated fat, g |
| food_day | sodium_mg | decimal | Sodium (salt), mg |
| food_day | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| food_day | loaded_at | datetime2 | When the row was written |
| guideline | guideline_id | tinyint | Row number of the guideline |
| guideline | measure | varchar | What the level is for (meta.measure) |
| guideline | level | varchar | Name of the level |
| guideline | severity | tinyint | 0 fine, 1 borderline, 2 a problem, 3 serious |
| guideline | sex | varchar | male or female when the limit differs by sex; empty = everyone |
| guideline | low | decimal | The level starts at this value (empty = no lower limit) |
| guideline | high | decimal | The level ends below this value (empty = no upper limit) |
| guideline | unit | varchar | Unit of low and high |
| guideline | age_from | tinyint | Youngest age the level applies to |
| guideline | age_to | tinyint | Oldest age the level applies to |
| guideline | factor | decimal | Activity factor or daily calorie change |
| guideline | meaning | varchar | The level in plain words |
| guideline | source | varchar | The published guideline |
| guideline | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| outcome | person_id | varchar | Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| outcome | died | bit | 1 = died by 31 Dec 2019, 0 = alive |
| outcome | months_followed | smallint | Months from the exam to death or to the end of 2019 |
| outcome | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| outcome | loaded_at | datetime2 | When the row was written |
| person | person_id | varchar | Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| person | dataset | varchar | NHANES (US survey) or FITBIT (real Fitbit users) |
| person | original_id | varchar | The id in the source: SEQN for NHANES, Id for Fitbit |
| person | age | tinyint | Age in years (NHANES only; the study keeps 20 to 79) |
| person | sex | varchar | male or female (NHANES only) |
| person | told_diabetes | bit | 1 = a doctor said diabetes, 0 = no, empty = unknown (refused, don't know, not asked) |
| person | told_high_cholesterol | bit | 1 = a doctor said high cholesterol, 0 = no, empty = unknown |
| person | told_high_bp | bit | 1 = a doctor said high blood pressure, 0 = no, empty = unknown |
| person | told_kidney_disease | bit | 1 = a doctor said weak or failing kidneys, 0 = no, empty = unknown |
| person | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| person | loaded_at | datetime2 | When the row was written |
| reject_log | reject_id | int | Row number |
| reject_log | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| reject_log | bronze_table | varchar | Bronze table of the rejected row |
| reject_log | measure | varchar | The measure of the rejected value (check-up rows only) |
| reject_log | record_key | varchar | Id of the rejected row |
| reject_log | rule_id | varchar | The rule that rejected it (meta.cleaning_rule) |
| reject_log | reason | varchar | Why, in plain words |
| reject_log | raw_value | varchar | The value as it was in Bronze |
| watch_day | person_id | varchar | Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| watch_day | day_no | tinyint | 1st, 2nd ... day the watch was worn |
| watch_day | activity_date | date | The date (Fitbit only; NHANES gives no dates) |
| watch_day | weekday | varchar | Sunday ... Saturday |
| watch_day | steps | int | Steps that day |
| watch_day | sleep_hours | decimal | Hours of sleep (NHANES: hours worn while asleep; Fitbit: hours asleep) |
| watch_day | worn_hours | decimal | Hours the watch was worn that day (NHANES only) |
| watch_day | full_day | bit | 1 = a complete day the watch was really worn (rules W2 and W3) |
| watch_day | batch_id | uniqueidentifier | The load that wrote this row (audit.load_log) |
| watch_day | loaded_at | datetime2 | When the row was written |

