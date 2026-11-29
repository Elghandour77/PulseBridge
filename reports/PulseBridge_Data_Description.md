# PulseBridge: Gold Layer Data Description


## 1. Description (General Overview)

The PulseBridge Gold layer describes 5,452 people: 5,417 US adults aged 20 to 79 from the CDC National Health and Nutrition Examination Survey (NHANES) 2013-2014 and 35 real Fitbit users. It holds 73,304 check-up results (blood and urine tests, weight, height, waist, blood pressure), 4,776 one-day food records, 41,971 days of wrist-watch wear and 5,246 follow-ups to 31 December 2019 (277 deaths). The data comes from five public sources joined in a SQL Server data warehouse (Bronze, Silver, Gold). Its purpose is to measure how much of the yearly check-up a wrist watch can see, which blood problems stay hidden, and which test a person should ask for first.


## 2. Data Description

Tabular health data of four kinds, all about the same NHANES person and joined by the CDC person number (SEQN): survey answers (age, sex, what a doctor has told the person), measurements from the mobile exam centre and the laboratory, a 24-hour food record, wrist accelerometer days (steps from PhysioNet, wear and sleep minutes from CDC), and the linked death record. The Fitbit users are a separate group with steps and sleep only.

The Gold layer is a star schema (facts around dimensions) plus one flat table, gold.person_summary, with one row per person. Each result is placed in its guideline level (66 levels for 23 measures, each level with its published source).


| Gold table | Rows | Columns |
|---|---|---|
| fact_checkup | 73,304 | 4 |
| fact_food_day | 4,776 | 9 |
| fact_outcome | 5,246 | 4 |
| fact_watch_day | 41,971 | 8 |
| dim_dataset | 2 | 4 |
| dim_level | 66 | 12 |
| dim_measure | 23 | 5 |
| dim_person | 5,452 | 10 |
| dim_weekday | 7 | 3 |
| person_summary | 5,452 | 65 |


## 3. Data Fields

The flattened Gold dataset gold.person_summary (65 columns). The meaning of every column of every table is also stored in the database itself (audit.vw_dictionary).


| Column | Type | Meaning |
|---|---|---|
| person_key | int | Short number for the person (gold.dim_person) |
| person_id | varchar | Person id, e.g. NHANES-73557 |
| dataset | varchar | NHANES or FITBIT |
| age | tinyint | Age in years (NHANES only) |
| age_group | varchar | 20-39, 40-59, 60-79 or unknown |
| sex | varchar | male, female or unknown |
| full_days | tinyint | Number of complete days the watch was worn |
| avg_steps | int | Average steps per full day (needs 3 or more full days) |
| steps_level | varchar | below_target or at_target (8,000 steps under 60, 6,000 from 60) |
| avg_sleep_hours | decimal | Average hours of sleep per full day |
| sleep_level | varchar | short (under 7 hours) or enough |
| activity_level | varchar | sedentary, low_active, somewhat_active or active, from the average steps (used for calories) |
| weight_kg | decimal | Weight, kg |
| height_cm | decimal | Height, cm |
| bmi | decimal | Body mass index, kg/m2 |
| bmi_level | varchar | underweight, normal, overweight or obese (WHO) |
| waist_cm | decimal | Waist, cm |
| waist_level | varchar | normal or high (102 cm men, 88 cm women) |
| systolic_bp | decimal | Blood pressure top number, average of the readings, mm Hg |
| diastolic_bp | decimal | Blood pressure bottom number, average of the readings, mm Hg |
| bp_level | varchar | normal, elevated, stage_1 or stage_2 (ACC/AHA 2017), the worse of the two numbers |
| sugar_hba1c | decimal | HbA1c result, % |
| sugar_level | varchar | normal, prediabetes or diabetes (ADA) |
| fasting_sugar | decimal | Fasting blood sugar, mg/dL (morning group only) |
| fasting_sugar_level | varchar | normal, prediabetes or diabetes (ADA) |
| cholesterol | decimal | Total cholesterol, mg/dL |
| cholesterol_level | varchar | desirable, borderline_high or high (NCEP) |
| hdl | decimal | HDL (good) cholesterol, mg/dL |
| hdl_level | varchar | low or normal (40 men, 50 women) |
| ldl | decimal | LDL (bad) cholesterol, mg/dL (morning group only) |
| ldl_level | varchar | optimal ... very_high (NCEP) |
| triglycerides | decimal | Triglycerides (blood fats), mg/dL (morning group only) |
| triglycerides_level | varchar | normal ... very_high (NCEP) |
| egfr | decimal | Kidney filtering rate, mL/min/1.73m2 (CKD-EPI 2021 from creatinine, age, sex) |
| egfr_level | varchar | normal, mildly_decreased, decreased or severely_decreased (KDIGO) |
| urine_acr | decimal | Albumin in the urine, mg/g |
| urine_acr_level | varchar | normal, moderately_increased or severely_increased (KDIGO) |
| hemoglobin | decimal | Hemoglobin, g/dL |
| hemoglobin_level | varchar | anemia or normal (WHO: 13 men, 12 women) |
| kidney_disease | bit | 1 = a sign of kidney disease (eGFR below 60 or urine albumin 30+), 0 = none, empty = not enough tests |
| metabolic_signs | tinyint | How many of the 5 metabolic syndrome signs were found (among the tests done) |
| metabolic_syndrome | bit | 1 = 3 or more signs, 0 = cannot reach 3, empty = the missing tests could decide it |
| told_diabetes | varchar | Did a doctor say diabetes? yes, no or unknown |
| told_high_cholesterol | varchar | Did a doctor say high cholesterol? yes, no or unknown |
| told_high_bp | varchar | Did a doctor say high blood pressure? yes, no or unknown |
| told_kidney_disease | varchar | Did a doctor say weak or failing kidneys? yes, no or unknown |
| hidden_high_sugar | bit | 1 = sugar in the diabetes range and no doctor ever said diabetes |
| hidden_high_cholesterol | bit | 1 = high cholesterol and no doctor ever said so |
| hidden_high_bp | bit | 1 = blood pressure stage 2 and no doctor ever said high blood pressure |
| hidden_kidney_disease | bit | 1 = a sign of kidney disease and no doctor ever said weak or failing kidneys |
| kcal_eaten | int | Calories eaten in the one recorded day |
| protein_pct | decimal | Share of the calories from protein, % |
| carbs_pct | decimal | Share of the calories from carbohydrate, % |
| fat_pct | decimal | Share of the calories from fat, % |
| sat_fat_pct | decimal | Share of the calories from saturated fat, % |
| sat_fat_level | varchar | within (under 10 %) or above |
| fiber_per_1000kcal | decimal | Grams of fiber for every 1,000 kcal |
| fiber_level | varchar | low (under 14 g per 1,000 kcal) or enough |
| sodium_mg | int | Sodium (salt) eaten, mg |
| sodium_level | varchar | within (under 2,300 mg) or above |
| sugar_g | decimal | Total sugars eaten, g |
| kcal_need | int | Calories needed a day: Mifflin-St Jeor resting calories x activity factor from the steps |
| kcal_target | int | Calorie target: the need, or 500 less when BMI is 25 or more |
| died | bit | 1 = died by 31 Dec 2019, 0 = alive |
| years_followed | decimal | Years from the exam to death or to the end of 2019 |


## 4. Purpose

A wrist watch measures steps and sleep every day; a blood test is done once a year at best. PulseBridge puts both side by side for the same people to answer: (1) Which check-up problems stay hidden (a high result no doctor ever mentioned)? (2) How well can age, body measures, the watch and food predict each check-up problem and death by 2019? (3) Which test should a person ask for first, and how many calories and how much salt, fiber and saturated fat fit their guidelines? The dataset was built for the Data Mining and Data Warehousing course and for a research paper, with every step checked (reconciliation, quality gates, the CDC codebook counts).


## 5. File Format

- CSV, UTF-8, comma separated, header row: one file per Gold table and gold_person_summary.csv (the flattened dataset). Opens in Excel, pandas, R, Power BI.
- SQL Server backup (.bak) of each layer: PulseBridge_Bronze.bak, PulseBridge_Silver.bak, PulseBridge_Gold.bak (SQL Server 2022 or newer).
- SQL scripts (.sql) that rebuild every layer from the raw files; one command: run_all.bat fresh.
- Jupyter notebooks (.ipynb, with HTML copies) for the EDA and the models.
- Missing values are empty cells (CSV) or NULL (SQL); they mean not tested, not measured or not asked, never zero.

## 6. Ethical Considerations

- NHANES participants gave written informed consent; the survey protocol is approved by the NCHS Research Ethics Review Board. The public-use files carry no names or addresses; people are identified only by the number SEQN.
- The public-use NCHS Linked Mortality File is released by NCHS for public use with protections against re-identification described by NCHS; PulseBridge uses only alive or dead and the months followed.
- The PhysioNet step counts are an open-access derivative of the same NHANES data, cited by its DOI.
- The Fitbit data are crowd-sourced exports that users agreed to share (Zenodo record 53894, CC BY 4.0), identified only by a number.
- PulseBridge never tries to identify anyone, links sources only by the publishers' own numbers, and publishes results as counts of groups. The app is a study tool, not a diagnosis.

## 7. Potential Use Cases

- Screening: rank who should get a blood test first (hidden diabetes, kidney disease, high blood pressure).
- Teaching data warehousing: Bronze/Silver/Gold, star schema, semantic layer, lineage, reconciliation and quality gates on real data.
- Machine learning: predicting check-up problems and death from wearable, body and food data, with honest out-of-fold evaluation.
- Public health: how many high results stay hidden, by age and sex; diet against the Dietary Guidelines.
- Wearable research: what step counts can and cannot tell about blood, kidneys and survival.

## 8. Keywords

wearable devices; step count; accelerometry; NHANES; HbA1c; diabetes; cholesterol; blood pressure; kidney disease; eGFR; metabolic syndrome; mortality; dietary intake; data warehouse; medallion architecture; star schema; semantic layer; data lineage; machine learning; screening


## 9. Acknowledgment

- NHANES 2013-2014: CDC, National Center for Health Statistics. https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013 (US government public data).
- Minute-level step counts for NHANES 2011-2014, v1.0.2: PhysioNet (Koffman, Crainiceanu, Muschelli). https://physionet.org/content/minute-level-step-count-nhanes/1.0.2/ (Open access, cite DOI 10.13026/d7sw-f662).
- NCHS Linked Mortality File, 2019 public-use: CDC, National Center for Health Statistics. https://www.cdc.gov/nchs/data-linkage/mortality-public.htm (US government public-use data).
- Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016: Furberg, Brinton, Keating, Ortiz (RTI International). https://zenodo.org/records/53894 (CC BY 4.0).
- Health and diet guidelines: ADA, NCEP, AHA/NHLBI, KDIGO, WHO, ACC/AHA, Paluch 2022, AASM, Dietary Guidelines, NHLBI. https://diabetesjournals.org/care/issue/47/Supplement_1 (Each row cites its source).
- Guideline sources are cited on every row of silver.guideline (ADA 2024, NCEP ATP III, AHA/NHLBI 2005, KDIGO 2012, WHO, ACC/AHA 2017, Paluch 2022, AASM/SRS 2015, Tudor-Locke 2004, NHLBI 1998, Dietary Guidelines 2020-2025, CKD-EPI 2021, Mifflin-St Jeor 1990).
