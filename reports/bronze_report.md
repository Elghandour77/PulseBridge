# PulseBridge: Bronze

_Does your watch show what is in your blood? Generated 2026-11-29 22:35, batch 4B52F0CD-9B9B-484C-908A-BB74998C2515._

## Summary

The raw data of 5 sources, loaded exactly as it arrived. Nothing is cleaned here.

| sources | files = tables | rows | columns | CDC counts matched | loaded twice |
|---|---|---|---|---|---|
| **5** | **21** | **266,615** | **86** | **114 / 114** | **21 / 21** |

## The 5 sources

| source | source_name | publisher | page_link | license | what_we_use |
|---|---|---|---|---|---|
| CDC | NHANES 2013-2014 | CDC, National Center for Health Statistics | https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013 | US government public data | Age and sex; the check-up: 9 blood and urine tests, weight, height, waist, blood pressure; 4 doctor-told questions; one day of food (24-hour record); watch wear and sleep minutes per day |
| FITBIT | Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016 | Furberg, Brinton, Keating, Ortiz (RTI International) | https://zenodo.org/records/53894 | CC BY 4.0 | Daily steps and sleep of 35 real Fitbit users |
| GUIDELINES | Health and diet guidelines | ADA, NCEP, AHA/NHLBI, KDIGO, WHO, ACC/AHA, Paluch 2022, AASM, Dietary Guidelines, NHLBI | https://diabetesjournals.org/care/issue/47/Supplement_1 | Each row cites its source | What counts as normal for every test, steps and sleep; activity levels for calories; diet limits (salt, fiber, saturated fat) |
| NCHS | NCHS Linked Mortality File, 2019 public-use | CDC, National Center for Health Statistics | https://www.cdc.gov/nchs/data-linkage/mortality-public.htm | US government public-use data | Whether each NHANES person was alive or had died by 31 Dec 2019, and the months followed |
| PHYSIONET | Minute-level step counts for NHANES 2011-2014, v1.0.2 | PhysioNet (Koffman, Crainiceanu, Muschelli) | https://physionet.org/content/minute-level-step-count-nhanes/1.0.2/ | Open access, cite DOI 10.13026/d7sw-f662 | Steps per minute from the same wrist watch, added into steps per day |

## The 21 files

Each file becomes one Bronze table. Rows and columns are checked against the manifest written by the extract step.

| landing_file | bronze_table | source | rows | manifest_rows | columns | status | contents |
|---|---|---|---:|---:|---:|---|---|
| cdc_people.csv | bronze.cdc_people | CDC | 10,175 | 10,175 | 3 | SUCCESS | One row per NHANES person: id, sex, age |
| cdc_sugar_test.csv | bronze.cdc_sugar_test | CDC | 6,979 | 6,979 | 2 | SUCCESS | HbA1c blood sugar test (%), one row per person |
| cdc_fasting_sugar_test.csv | bronze.cdc_fasting_sugar_test | CDC | 3,329 | 3,329 | 2 | SUCCESS | Fasting blood sugar (mg/dL): people examined in the morning after fasting |
| cdc_cholesterol_test.csv | bronze.cdc_cholesterol_test | CDC | 8,291 | 8,291 | 2 | SUCCESS | Total cholesterol blood test (mg/dL) |
| cdc_hdl_test.csv | bronze.cdc_hdl_test | CDC | 8,291 | 8,291 | 2 | SUCCESS | HDL (good) cholesterol (mg/dL) |
| cdc_triglyceride_test.csv | bronze.cdc_triglyceride_test | CDC | 3,329 | 3,329 | 3 | SUCCESS | Triglycerides and LDL (bad) cholesterol (mg/dL): morning, fasting people |
| cdc_kidney_blood_test.csv | bronze.cdc_kidney_blood_test | CDC | 6,979 | 6,979 | 2 | SUCCESS | Creatinine in the blood (mg/dL), used for the kidney filtering rate |
| cdc_kidney_urine_test.csv | bronze.cdc_kidney_urine_test | CDC | 8,291 | 8,291 | 2 | SUCCESS | Albumin (protein) in the urine, as albumin/creatinine ratio (mg/g) |
| cdc_blood_count.csv | bronze.cdc_blood_count | CDC | 9,422 | 9,422 | 2 | SUCCESS | Hemoglobin (g/dL) from the complete blood count |
| cdc_body.csv | bronze.cdc_body | CDC | 9,813 | 9,813 | 5 | SUCCESS | Weight (kg), height (cm), BMI, waist (cm) |
| cdc_blood_pressure.csv | bronze.cdc_blood_pressure | CDC | 9,813 | 9,813 | 9 | SUCCESS | Up to 4 blood pressure readings (top and bottom number, mm Hg) |
| cdc_diabetes_question.csv | bronze.cdc_diabetes_question | CDC | 9,770 | 9,770 | 2 | SUCCESS | Has a doctor ever told you that you have diabetes? |
| cdc_bp_cholesterol_questions.csv | bronze.cdc_bp_cholesterol_questions | CDC | 6,464 | 6,464 | 3 | SUCCESS | Has a doctor ever told you that you have high blood pressure? ... high cholesterol? |
| cdc_kidney_question.csv | bronze.cdc_kidney_question | CDC | 5,769 | 5,769 | 2 | SUCCESS | Has a doctor ever told you that you have weak or failing kidneys? |
| cdc_food_day.csv | bronze.cdc_food_day | CDC | 9,813 | 9,813 | 10 | SUCCESS | Everything eaten in one day (24-hour record): calories and 8 nutrients |
| cdc_watch_days.csv | bronze.cdc_watch_days | CDC | 69,018 | 69,018 | 6 | SUCCESS | One row per person and day of wear: minutes worn awake, minutes of sleep, quality flags |
| physionet_daily_steps.csv | bronze.physionet_daily_steps | PHYSIONET | 69,018 | 69,018 | 5 | SUCCESS | One row per person and day of wear: steps that day |
| nchs_deaths.csv | bronze.nchs_deaths | NCHS | 10,175 | 10,175 | 4 | SUCCESS | One row per NHANES person: linked to the death records or not, died or not, months followed |
| fitbit_daily_steps.csv | bronze.fitbit_daily_steps | FITBIT | 1,397 | 1,397 | 4 | SUCCESS | One row per Fitbit user and date: steps |
| fitbit_sleep.csv | bronze.fitbit_sleep | FITBIT | 413 | 413 | 4 | SUCCESS | One row per Fitbit user and night: minutes asleep |
| guidelines.csv | bronze.guidelines | GUIDELINES | 66 | 66 | 12 | SUCCESS | Guideline levels for every test, steps, sleep, activity and diet, with the source of each |

## What every column means

Bronze keeps the publishers' own column names; this is what each one means.

| table_name | column_name | meaning |
|---|---|---|
| cdc_blood_count | SEQN | NHANES person number (CDC's id for each person) |
| cdc_blood_count | LBXHGB | Hemoglobin, g/dL (low = anemia) |
| cdc_blood_pressure | SEQN | NHANES person number (CDC's id for each person) |
| cdc_blood_pressure | BPXSY1 | Blood pressure top number (systolic), 1st reading, mm Hg |
| cdc_blood_pressure | BPXDI1 | Blood pressure bottom number (diastolic), 1st reading, mm Hg (0 = could not be heard) |
| cdc_blood_pressure | BPXSY2 | Top number, 2nd reading |
| cdc_blood_pressure | BPXDI2 | Bottom number, 2nd reading |
| cdc_blood_pressure | BPXSY3 | Top number, 3rd reading |
| cdc_blood_pressure | BPXDI3 | Bottom number, 3rd reading |
| cdc_blood_pressure | BPXSY4 | Top number, 4th reading (only when a reading was interrupted) |
| cdc_blood_pressure | BPXDI4 | Bottom number, 4th reading |
| cdc_body | SEQN | NHANES person number (CDC's id for each person) |
| cdc_body | BMXWT | Weight, kg |
| cdc_body | BMXHT | Standing height, cm |
| cdc_body | BMXBMI | Body mass index, kg/m2 (weight / height squared), calculated by CDC |
| cdc_body | BMXWAIST | Waist, cm |
| cdc_bp_cholesterol_questions | SEQN | NHANES person number (CDC's id for each person) |
| cdc_bp_cholesterol_questions | BPQ020 | Has a doctor ever told you that you have high blood pressure? 1 yes, 2 no, 7 refused, 9 don't know |
| cdc_bp_cholesterol_questions | BPQ080 | Has a doctor ever told you that your cholesterol is high? 1 yes, 2 no, 7 refused, 9 don't know |
| cdc_cholesterol_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_cholesterol_test | LBXTC | Total cholesterol blood test, in mg/dL (blank = not tested) |
| cdc_diabetes_question | SEQN | NHANES person number (CDC's id for each person) |
| cdc_diabetes_question | DIQ010 | Has a doctor ever told you that you have diabetes? 1 yes, 2 no, 3 borderline, 7 refused, 9 don't know |
| cdc_fasting_sugar_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_fasting_sugar_test | LBXGLU | Fasting blood sugar, mg/dL (morning group only; blank = not tested) |
| cdc_food_day | SEQN | NHANES person number (CDC's id for each person) |
| cdc_food_day | DR1DRSTZ | Food record status: 1 reliable, 2 not reliable, 4 breast milk, 5 not done |
| cdc_food_day | DR1TKCAL | Calories eaten that day (kcal) |
| cdc_food_day | DR1TPROT | Protein eaten, g |
| cdc_food_day | DR1TCARB | Carbohydrate eaten, g |
| cdc_food_day | DR1TSUGR | Total sugars eaten (natural and added), g |
| cdc_food_day | DR1TFIBE | Fiber eaten, g |
| cdc_food_day | DR1TTFAT | Fat eaten, g |
| cdc_food_day | DR1TSFAT | Saturated fat eaten, g |
| cdc_food_day | DR1TSODI | Sodium (salt) eaten, mg |
| cdc_hdl_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_hdl_test | LBDHDD | HDL (good) cholesterol, mg/dL |
| cdc_kidney_blood_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_kidney_blood_test | LBXSCR | Creatinine in the blood, mg/dL (a waste the kidneys remove) |
| cdc_kidney_question | SEQN | NHANES person number (CDC's id for each person) |
| cdc_kidney_question | KIQ022 | Has a doctor ever told you that you have weak or failing kidneys? 1 yes, 2 no, 7 refused, 9 don't know |
| cdc_kidney_urine_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_kidney_urine_test | URDACT | Albumin (protein) in the urine divided by urine creatinine, mg/g |
| cdc_people | SEQN | NHANES person number (CDC's id for each person) |
| cdc_people | RIAGENDR | Sex as CDC codes it: 1 = male, 2 = female |
| cdc_people | RIDAGEYR | Age in years at the interview (80 means 80 or older) |
| cdc_sugar_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_sugar_test | LBXGH | HbA1c blood sugar test, in % (blank = not tested) |
| cdc_triglyceride_test | SEQN | NHANES person number (CDC's id for each person) |
| cdc_triglyceride_test | LBXTR | Triglycerides (blood fats), mg/dL (morning, fasting group) |
| cdc_triglyceride_test | LBDLDL | LDL (bad) cholesterol, mg/dL, calculated by CDC (morning, fasting group) |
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
| guidelines | measure | What is measured (a measure of meta.measure) |
| guidelines | level | Name of the level, e.g. normal, prediabetes, diabetes |
| guidelines | severity | 0 fine, 1 borderline, 2 a problem, 3 serious |
| guidelines | sex | male or female when the limit differs by sex; empty = everyone |
| guidelines | low | The level starts at this value (empty = no lower limit) |
| guidelines | high | The level ends below this value (empty = no upper limit) |
| guidelines | unit | Unit of low and high |
| guidelines | age_from | Youngest age the level applies to (empty = all ages) |
| guidelines | age_to | Oldest age the level applies to (empty = all ages) |
| guidelines | factor | A number the level stands for: activity factor for calories, or the daily calorie change |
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

> **proof**: 114 of 114 published counts match Bronze exactly.

| cdc_file | variable | code | description | published_count | bronze_count | result |
|---|---|---|---|---:|---:|---|
| ALB_CR_H | URDACT | . | Missing | 239 | 239 | MATCH |
| ALB_CR_H | URDACT | 0.21 to 9000 | Range of Values | 8,052 | 8,052 | MATCH |
| BIOPRO_H | LBXSCR | . | Missing | 426 | 426 | MATCH |
| BIOPRO_H | LBXSCR | 0.29 to 17.41 | Range of Values | 6,553 | 6,553 | MATCH |
| BMX_H | BMXBMI | . | Missing | 758 | 758 | MATCH |
| BMX_H | BMXBMI | 12.1 to 82.9 | Range of Values | 9,055 | 9,055 | MATCH |
| BMX_H | BMXHT | . | Missing | 746 | 746 | MATCH |
| BMX_H | BMXHT | 79.7 to 202.6 | Range of Values | 9,067 | 9,067 | MATCH |
| BMX_H | BMXWAIST | . | Missing | 1,152 | 1,152 | MATCH |
| BMX_H | BMXWAIST | 40.2 to 177.9 | Range of Values | 8,661 | 8,661 | MATCH |
| BMX_H | BMXWT | . | Missing | 90 | 90 | MATCH |
| BMX_H | BMXWT | 3.1 to 222.6 | Range of Values | 9,723 | 9,723 | MATCH |
| BPQ_H | BPQ020 | . | Missing | 0 | 0 | MATCH |
| BPQ_H | BPQ020 | 1 | Yes | 2,174 | 2,174 | MATCH |
| BPQ_H | BPQ020 | 2 | No | 4,285 | 4,285 | MATCH |
| BPQ_H | BPQ020 | 7 | Refused | 0 | 0 | MATCH |
| BPQ_H | BPQ020 | 9 | Don't know | 5 | 5 | MATCH |
| BPQ_H | BPQ080 | . | Missing | 0 | 0 | MATCH |
| BPQ_H | BPQ080 | 1 | Yes | 2,037 | 2,037 | MATCH |
| BPQ_H | BPQ080 | 2 | No | 4,391 | 4,391 | MATCH |
| BPQ_H | BPQ080 | 7 | Refused | 0 | 0 | MATCH |
| BPQ_H | BPQ080 | 9 | Don't know | 36 | 36 | MATCH |
| BPX_H | BPXDI1 | . | Missing | 2,641 | 2,641 | MATCH |
| BPX_H | BPXDI1 | 0 to 122 | Range of Values | 7,172 | 7,172 | MATCH |
| BPX_H | BPXDI2 | . | Missing | 2,404 | 2,404 | MATCH |
| BPX_H | BPXDI2 | 0 to 116 | Range of Values | 7,409 | 7,409 | MATCH |
| BPX_H | BPXDI3 | . | Missing | 2,405 | 2,405 | MATCH |
| BPX_H | BPXDI3 | 0 to 118 | Range of Values | 7,408 | 7,408 | MATCH |
| BPX_H | BPXDI4 | . | Missing | 9,298 | 9,298 | MATCH |
| BPX_H | BPXDI4 | 0 to 128 | Range of Values | 515 | 515 | MATCH |
| BPX_H | BPXSY1 | . | Missing | 2,641 | 2,641 | MATCH |
| BPX_H | BPXSY1 | 66 to 228 | Range of Values | 7,172 | 7,172 | MATCH |
| BPX_H | BPXSY2 | . | Missing | 2,404 | 2,404 | MATCH |
| BPX_H | BPXSY2 | 66 to 230 | Range of Values | 7,409 | 7,409 | MATCH |
| BPX_H | BPXSY3 | . | Missing | 2,405 | 2,405 | MATCH |
| BPX_H | BPXSY3 | 62 to 228 | Range of Values | 7,408 | 7,408 | MATCH |
| BPX_H | BPXSY4 | . | Missing | 9,298 | 9,298 | MATCH |
| BPX_H | BPXSY4 | 80 to 212 | Range of Values | 515 | 515 | MATCH |
| CBC_H | LBXHGB | . | Missing | 878 | 878 | MATCH |
| CBC_H | LBXHGB | 6.4 to 19.5 | Range of Values | 8,544 | 8,544 | MATCH |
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
| DR1TOT_H | DR1DRSTZ | . | Missing | 0 | 0 | MATCH |
| DR1TOT_H | DR1DRSTZ | 1 | Reliable and met the minimum criteria | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1DRSTZ | 2 | Not reliable or not met the minimum criteria | 122 | 122 | MATCH |
| DR1TOT_H | DR1DRSTZ | 4 | Reported consuming breast-milk | 130 | 130 | MATCH |
| DR1TOT_H | DR1DRSTZ | 5 | Not done | 1,030 | 1,030 | MATCH |
| DR1TOT_H | DR1TCARB | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TCARB | 8.67 to 1423.87 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TFIBE | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TFIBE | 0 to 136.3 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TKCAL | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TKCAL | 117 to 12108 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TPROT | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TPROT | 0 to 869.49 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TSFAT | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TSFAT | 0 to 177.467 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TSODI | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TSODI | 17 to 21399 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TSUGR | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TSUGR | 0.13 to 1115.5 | Range of Values | 8,531 | 8,531 | MATCH |
| DR1TOT_H | DR1TTFAT | . | Missing | 1,282 | 1,282 | MATCH |
| DR1TOT_H | DR1TTFAT | 0 to 548.38 | Range of Values | 8,531 | 8,531 | MATCH |
| GHB_H | LBXGH | . | Missing | 336 | 336 | MATCH |
| GHB_H | LBXGH | 3.5 to 17.5 | Range of Values | 6,643 | 6,643 | MATCH |
| GLU_H | LBXGLU | . | Missing | 157 | 157 | MATCH |
| GLU_H | LBXGLU | 51 to 421 | Range of Values | 3,172 | 3,172 | MATCH |
| HDL_H | LBDHDD | . | Missing | 667 | 667 | MATCH |
| HDL_H | LBDHDD | 10 to 173 | Range of Values | 7,624 | 7,624 | MATCH |
| KIQ_U_H | KIQ022 | . | Missing | 0 | 0 | MATCH |
| KIQ_U_H | KIQ022 | 1 | Yes | 187 | 187 | MATCH |
| KIQ_U_H | KIQ022 | 2 | No | 5,574 | 5,574 | MATCH |
| KIQ_U_H | KIQ022 | 7 | Refused | 0 | 0 | MATCH |
| KIQ_U_H | KIQ022 | 9 | Don't know | 8 | 8 | MATCH |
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
| TRIGLY_H | LBDLDL | . | Missing | 224 | 224 | MATCH |
| TRIGLY_H | LBDLDL | 14 to 375 | Range of Values | 3,105 | 3,105 | MATCH |
| TRIGLY_H | LBXTR | . | Missing | 183 | 183 | MATCH |
| TRIGLY_H | LBXTR | 13 to 4233 | Range of Values | 3,146 | 3,146 | MATCH |

## Loaded twice, same result

Running the load again does not add rows: each table is emptied first.

| table_name | previous_run_rows | latest_run_rows | result |
|---|---:|---:|---|
| bronze.cdc_people | 10,175 | 10,175 | IDENTICAL |
| bronze.cdc_sugar_test | 6,979 | 6,979 | IDENTICAL |
| bronze.cdc_fasting_sugar_test | 3,329 | 3,329 | IDENTICAL |
| bronze.cdc_cholesterol_test | 8,291 | 8,291 | IDENTICAL |
| bronze.cdc_hdl_test | 8,291 | 8,291 | IDENTICAL |
| bronze.cdc_triglyceride_test | 3,329 | 3,329 | IDENTICAL |
| bronze.cdc_kidney_blood_test | 6,979 | 6,979 | IDENTICAL |
| bronze.cdc_kidney_urine_test | 8,291 | 8,291 | IDENTICAL |
| bronze.cdc_blood_count | 9,422 | 9,422 | IDENTICAL |
| bronze.cdc_body | 9,813 | 9,813 | IDENTICAL |
| bronze.cdc_blood_pressure | 9,813 | 9,813 | IDENTICAL |
| bronze.cdc_diabetes_question | 9,770 | 9,770 | IDENTICAL |
| bronze.cdc_bp_cholesterol_questions | 6,464 | 6,464 | IDENTICAL |
| bronze.cdc_kidney_question | 5,769 | 5,769 | IDENTICAL |
| bronze.cdc_food_day | 9,813 | 9,813 | IDENTICAL |
| bronze.cdc_watch_days | 69,018 | 69,018 | IDENTICAL |
| bronze.physionet_daily_steps | 69,018 | 69,018 | IDENTICAL |
| bronze.nchs_deaths | 10,175 | 10,175 | IDENTICAL |
| bronze.fitbit_daily_steps | 1,397 | 1,397 | IDENTICAL |
| bronze.fitbit_sleep | 413 | 413 | IDENTICAL |
| bronze.guidelines | 66 | 66 | IDENTICAL |

