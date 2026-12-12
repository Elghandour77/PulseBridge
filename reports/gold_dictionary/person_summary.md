# gold.person_summary

**The flattened Gold dataset used for analysis and machine learning: the watch averages, body measures, every test with its level, the business rules (kidney disease, metabolic syndrome, unrecognized conditions), one day of food, energy needs and death.**

| | |
|---|---|
| Kind | flat table |
| One row is | one person, with every feature and outcome side by side |
| Rows | 5,452 |
| Columns | 65 |
| Primary key | person_key |
| Foreign keys | person_key -> gold.dim_person |
| Built from (Silver) | all Silver tables, through the Gold facts and dimensions |
| Bronze tables | all |
| Original files | all original files |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| A1 | GOLD | Average steps and sleep use full days only, and only for people with at least 3 full days |
| L1 | GOLD | A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one) |
| L2 | GOLD | bp_level = the worse of the two blood pressure numbers (normal, elevated, stage_1, stage_2); needs both numbers |
| K2 | GOLD | kidney_disease = 1 when eGFR is below 60 or urine albumin is 30 mg/g or more (KDIGO); 0 when both are measured and normal; else unknown |
| M1 | GOLD | metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it |
| H1 | GOLD | hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no |
| H2 | GOLD | hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no |
| H3 | GOLD | hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no |
| H4 | GOLD | hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no |
| D1 | GOLD | Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000 |
| E1 | GOLD | kcal_need = resting calories (Mifflin-St Jeor 1990: 10 x kg + 6.25 x cm - 5 x age, +5 men, -161 women) x the activity factor of the average steps |
| E2 | GOLD | kcal_target = kcal_need + the calorie change of the BMI level (0, or -500 kcal when BMI is 25 or more) |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK, FK -> gold.dim_person | Short number for the person (gold.dim_person) |
| 2 | `person_id` | varchar(20) | no |  | Person id, e.g. NHANES-73557 |
| 3 | `dataset` | varchar(10) | no |  | NHANES or FITBIT |
| 4 | `age` | tinyint | yes |  | Age in years (NHANES only) |
| 5 | `age_group` | varchar(8) | no |  | 20-39, 40-59, 60-79 or unknown |
| 6 | `sex` | varchar(7) | no |  | male, female or unknown |
| 7 | `full_days` | tinyint | no |  | Number of complete days the watch was worn |
| 8 | `avg_steps` | int | yes |  | Average steps per full day (needs 3 or more full days) |
| 9 | `steps_level` | varchar(20) | yes |  | below_target or at_target (8,000 steps under 60, 6,000 from 60) |
| 10 | `avg_sleep_hours` | decimal(4,1) | yes |  | Average hours of sleep per full day |
| 11 | `sleep_level` | varchar(20) | yes |  | short (under 7 hours) or enough |
| 12 | `activity_level` | varchar(20) | yes |  | sedentary, low_active, somewhat_active or active, from the average steps (used for calories) |
| 13 | `weight_kg` | decimal(5,1) | yes |  | Weight, kg |
| 14 | `height_cm` | decimal(5,1) | yes |  | Height, cm |
| 15 | `bmi` | decimal(5,1) | yes |  | Body mass index, kg/m2 |
| 16 | `bmi_level` | varchar(20) | yes |  | underweight, normal, overweight or obese (WHO) |
| 17 | `waist_cm` | decimal(5,1) | yes |  | Waist, cm |
| 18 | `waist_level` | varchar(20) | yes |  | normal or high (102 cm men, 88 cm women) |
| 19 | `systolic_bp` | decimal(5,1) | yes |  | Blood pressure top number, average of the readings, mm Hg |
| 20 | `diastolic_bp` | decimal(5,1) | yes |  | Blood pressure bottom number, average of the readings, mm Hg |
| 21 | `bp_level` | varchar(20) | yes |  | normal, elevated, stage_1 or stage_2 (ACC/AHA 2017), the worse of the two numbers |
| 22 | `sugar_hba1c` | decimal(4,1) | yes |  | HbA1c result, % |
| 23 | `sugar_level` | varchar(20) | yes |  | normal, prediabetes or diabetes (ADA) |
| 24 | `fasting_sugar` | decimal(5,1) | yes |  | Fasting blood sugar, mg/dL (morning group only) |
| 25 | `fasting_sugar_level` | varchar(20) | yes |  | normal, prediabetes or diabetes (ADA) |
| 26 | `cholesterol` | decimal(5,1) | yes |  | Total cholesterol, mg/dL |
| 27 | `cholesterol_level` | varchar(20) | yes |  | desirable, borderline_high or high (NCEP) |
| 28 | `hdl` | decimal(5,1) | yes |  | HDL (good) cholesterol, mg/dL |
| 29 | `hdl_level` | varchar(20) | yes |  | low or normal (40 men, 50 women) |
| 30 | `ldl` | decimal(5,1) | yes |  | LDL (bad) cholesterol, mg/dL (morning group only) |
| 31 | `ldl_level` | varchar(20) | yes |  | optimal ... very_high (NCEP) |
| 32 | `triglycerides` | decimal(6,1) | yes |  | Triglycerides (blood fats), mg/dL (morning group only) |
| 33 | `triglycerides_level` | varchar(20) | yes |  | normal ... very_high (NCEP) |
| 34 | `egfr` | decimal(5,1) | yes |  | Kidney filtering rate, mL/min/1.73m2 (CKD-EPI 2021 from creatinine, age, sex) |
| 35 | `egfr_level` | varchar(20) | yes |  | normal, mildly_decreased, decreased or severely_decreased (KDIGO) |
| 36 | `urine_acr` | decimal(8,2) | yes |  | Albumin in the urine, mg/g |
| 37 | `urine_acr_level` | varchar(20) | yes |  | normal, moderately_increased or severely_increased (KDIGO) |
| 38 | `hemoglobin` | decimal(4,1) | yes |  | Hemoglobin, g/dL |
| 39 | `hemoglobin_level` | varchar(20) | yes |  | anemia or normal (WHO: 13 men, 12 women) |
| 40 | `kidney_disease` | bit | yes |  | 1 = a sign of kidney disease (eGFR below 60 or urine albumin 30+), 0 = none, empty = not enough tests |
| 41 | `metabolic_signs` | tinyint | yes |  | How many of the 5 metabolic syndrome signs were found (among the tests done) |
| 42 | `metabolic_syndrome` | bit | yes |  | 1 = 3 or more signs, 0 = cannot reach 3, empty = the missing tests could decide it |
| 43 | `told_diabetes` | varchar(7) | no |  | Did a doctor say diabetes? yes, no or unknown |
| 44 | `told_high_cholesterol` | varchar(7) | no |  | Did a doctor say high cholesterol? yes, no or unknown |
| 45 | `told_high_bp` | varchar(7) | no |  | Did a doctor say high blood pressure? yes, no or unknown |
| 46 | `told_kidney_disease` | varchar(7) | no |  | Did a doctor say weak or failing kidneys? yes, no or unknown |
| 47 | `hidden_high_sugar` | bit | yes |  | 1 = sugar in the diabetes range and no doctor ever said diabetes |
| 48 | `hidden_high_cholesterol` | bit | yes |  | 1 = high cholesterol and no doctor ever said so |
| 49 | `hidden_high_bp` | bit | yes |  | 1 = blood pressure stage 2 and no doctor ever said high blood pressure |
| 50 | `hidden_kidney_disease` | bit | yes |  | 1 = a sign of kidney disease and no doctor ever said weak or failing kidneys |
| 51 | `kcal_eaten` | int | yes |  | Calories eaten in the one recorded day |
| 52 | `protein_pct` | decimal(4,1) | yes |  | Share of the calories from protein, % |
| 53 | `carbs_pct` | decimal(4,1) | yes |  | Share of the calories from carbohydrate, % |
| 54 | `fat_pct` | decimal(4,1) | yes |  | Share of the calories from fat, % |
| 55 | `sat_fat_pct` | decimal(4,1) | yes |  | Share of the calories from saturated fat, % |
| 56 | `sat_fat_level` | varchar(20) | yes |  | within (under 10 %) or above |
| 57 | `fiber_per_1000kcal` | decimal(5,1) | yes |  | Grams of fiber for every 1,000 kcal |
| 58 | `fiber_level` | varchar(20) | yes |  | low (under 14 g per 1,000 kcal) or enough |
| 59 | `sodium_mg` | int | yes |  | Sodium (salt) eaten, mg |
| 60 | `sodium_level` | varchar(20) | yes |  | within (under 2,300 mg) or above |
| 61 | `sugar_g` | decimal(6,1) | yes |  | Total sugars eaten, g |
| 62 | `kcal_need` | int | yes |  | Calories needed a day: Mifflin-St Jeor resting calories x activity factor from the steps |
| 63 | `kcal_target` | int | yes |  | Calorie target: the need, or 500 less when BMI is 25 or more |
| 64 | `died` | bit | yes |  | 1 = died by 31 Dec 2019, 0 = alive |
| 65 | `years_followed` | decimal(4,1) | yes |  | Years from the exam to death or to the end of 2019 |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key, refers to gold.dim_person
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0

### 2. `person_id`

- **Meaning:** Person id, e.g. NHANES-73557
- **Type:** varchar(20), never empty
- **How it is made:** from silver.person.person_id; Bronze: cdc_people.SEQN, fitbit_daily_steps.Id (DEMO_H, Fitbit zip)
- **Rules:** P1: person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0

### 3. `dataset`

- **Meaning:** NHANES or FITBIT
- **Type:** varchar(10), never empty
- **How it is made:** from silver.person.person_id; Bronze: cdc_people.SEQN, fitbit_daily_steps.Id (DEMO_H, Fitbit zip)
- **Rules:** P1: person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `NHANES` 5,417 (99.4 %); `FITBIT` 35 (0.6 %)

### 4. `age`

- **Meaning:** Age in years (NHANES only)
- **Type:** tinyint, may be empty
- **How it is made:** from silver.person.age; Bronze: cdc_people.RIDAGEYR (DEMO_H)
- **Rules:** P2: The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded
- **Filled:** 5,417 of 5,452 rows (99.4 %); empty in 35
- **Values:** min 20.0, 25th percentile 33.0, median 47.0, mean 47.1, 75th percentile 61.0, max 79.0

### 5. `age_group`

- **Meaning:** 20-39, 40-59, 60-79 or unknown
- **Type:** varchar(8), never empty
- **How it is made:** from silver.person.age; Bronze: cdc_people.RIDAGEYR (DEMO_H)
- **Rules:** P2: The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `40-59` 1,974 (36.2 %); `20-39` 1,954 (35.8 %); `60-79` 1,489 (27.3 %); `unknown` 35 (0.6 %)

### 6. `sex`

- **Meaning:** male, female or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.sex; Bronze: cdc_people.RIAGENDR (DEMO_H)
- **Rules:** P3: sex: 1 = male, 2 = female (CDC codes)
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `female` 2,820 (51.7 %); `male` 2,597 (47.6 %); `unknow` 35 (0.6 %)

### 7. `full_days`

- **Meaning:** Number of complete days the watch was worn
- **Type:** tinyint, never empty
- **How it is made:** from silver.watch_day.steps, full_day; Bronze: physionet_daily_steps.steps; cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD (PhysioNet csv.xz, PAXDAY_H)
- **Rules:** W1: NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear; W2: NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags; A1: Average steps and sleep use full days only, and only for people with at least 3 full days; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** min 0, 25th percentile 0.0, median 3.0, mean 3.5, 75th percentile 6.0, max 49

### 8. `avg_steps`

- **Meaning:** Average steps per full day (needs 3 or more full days)
- **Type:** int, may be empty
- **How it is made:** from silver.watch_day.steps, full_day; Bronze: physionet_daily_steps.steps; cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD (PhysioNet csv.xz, PAXDAY_H)
- **Rules:** W1: NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear; W2: NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags; A1: Average steps and sleep use full days only, and only for people with at least 3 full days; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 3,122 of 5,452 rows (57.3 %); empty in 2,330
- **Values:** min 0.0, 25th percentile 6,806.2, median 9,488, mean 10,022.7, 75th percentile 12,522, max 34,740

### 9. `steps_level`

- **Meaning:** below_target or at_target (8,000 steps under 60, 6,000 from 60)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.watch_day.steps, full_day; Bronze: physionet_daily_steps.steps; cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD (PhysioNet csv.xz, PAXDAY_H)
- **Rules:** W1: NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear; W2: NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags; A1: Average steps and sleep use full days only, and only for people with at least 3 full days; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 3,088 of 5,452 rows (56.6 %); empty in 2,364
- **Values:** `(empty)` 2,364 (43.4 %); `at_target` 2,146 (39.4 %); `below_target` 942 (17.3 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | steps (steps per day) | below_target | 1 | both |  | 8,000.0 | 18-59 | Paluch AE et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228 |
  | steps (steps per day) | at_target | 0 | both | 8,000.0 |  | 18-59 | Paluch AE et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228 |
  | steps (steps per day) | below_target | 1 | both |  | 6,000.0 | 60-120 | Paluch AE et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228 |
  | steps (steps per day) | at_target | 0 | both | 6,000.0 |  | 60-120 | Paluch AE et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228 |

### 10. `avg_sleep_hours`

- **Meaning:** Average hours of sleep per full day
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.watch_day.sleep_hours; Bronze: cdc_watch_days.PAXSWMD (PAXDAY_H)
- **Rules:** W6: sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal; A1: Average steps and sleep use full days only, and only for people with at least 3 full days; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 3,112 of 5,452 rows (57.1 %); empty in 2,340
- **Values:** min 1.0, 25th percentile 6.7, median 7.4, mean 7.5, 75th percentile 8.3, max 12.1

### 11. `sleep_level`

- **Meaning:** short (under 7 hours) or enough
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.watch_day.sleep_hours; Bronze: cdc_watch_days.PAXSWMD (PAXDAY_H)
- **Rules:** W6: sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal; A1: Average steps and sleep use full days only, and only for people with at least 3 full days; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 3,112 of 5,452 rows (57.1 %); empty in 2,340
- **Values:** `(empty)` 2,340 (42.9 %); `enough` 2,049 (37.6 %); `short` 1,063 (19.5 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | sleep_hours (hours) | short | 1 | both |  | 7.0 | all | Watson NF et al. Recommended amount of sleep for a healthy adult: AASM and Sleep Research Society consensus. Sleep 2015;38(6):843-844 |
  | sleep_hours (hours) | enough | 0 | both | 7.0 |  | all | Watson NF et al. Recommended amount of sleep for a healthy adult: AASM and Sleep Research Society consensus. Sleep 2015;38(6):843-844 |

### 12. `activity_level`

- **Meaning:** sedentary, low_active, somewhat_active or active, from the average steps (used for calories)
- **Type:** varchar(20), may be empty
- **How it is made:** from gold avg_steps; Bronze: -
- **Rules:** L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 3,122 of 5,452 rows (57.3 %); empty in 2,330
- **Values:** `(empty)` 2,330 (42.7 %); `active` 1,416 (26.0 %); `somewhat_active` 721 (13.2 %); `low_active` 622 (11.4 %); `sedentary` 363 (6.7 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | activity (steps per day) | sedentary | 1 | both |  | 5,000.0 | all | Steps: Tudor-Locke C, Bassett DR. How many steps/day are enough? Sports Med 2004;34(1):1-8. Factor: the usual activity multiplier, paired with the step group by PulseBridge (our rule) |
  | activity (steps per day) | low_active | 0 | both | 5,000.0 | 7,500.0 | all | Steps: Tudor-Locke C, Bassett DR. How many steps/day are enough? Sports Med 2004;34(1):1-8. Factor: the usual activity multiplier, paired with the step group by PulseBridge (our rule) |
  | activity (steps per day) | somewhat_active | 0 | both | 7,500.0 | 10,000.0 | all | Steps: Tudor-Locke C, Bassett DR. How many steps/day are enough? Sports Med 2004;34(1):1-8. Factor: the usual activity multiplier, paired with the step group by PulseBridge (our rule) |
  | activity (steps per day) | active | 0 | both | 10,000.0 |  | all | Steps: Tudor-Locke C, Bassett DR. How many steps/day are enough? Sports Med 2004;34(1):1-8. Factor: the usual activity multiplier, paired with the step group by PulseBridge (our rule) |

### 13. `weight_kg`

- **Meaning:** Weight, kg
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (weight); Bronze: cdc_body.BMXWT (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,209 of 5,452 rows (95.5 %); empty in 243
- **Values (kg):** min 32.3, 25th percentile 66.4, median 78.6, mean 82.0, 75th percentile 93.3, max 222.6

### 14. `height_cm`

- **Meaning:** Height, cm
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (height); Bronze: cdc_body.BMXHT (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,213 of 5,452 rows (95.6 %); empty in 239
- **Values (cm):** min 135.4, 25th percentile 160, median 167, mean 167.3, 75th percentile 174.5, max 202.6

### 15. `bmi`

- **Meaning:** Body mass index, kg/m2
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (bmi); Bronze: cdc_body.BMXBMI (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,203 of 5,452 rows (95.4 %); empty in 249
- **Values (kg/m2):** min 14.1, 25th percentile 24.1, median 27.9, mean 29.2, 75th percentile 32.7, max 82.9

### 16. `bmi_level`

- **Meaning:** underweight, normal, overweight or obese (WHO)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (bmi); Bronze: cdc_body.BMXBMI (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,203 of 5,452 rows (95.4 %); empty in 249
- **Values:** `obese` 1,999 (36.7 %); `overweight` 1,639 (30.1 %); `normal` 1,479 (27.1 %); `(empty)` 249 (4.6 %); `underweight` 86 (1.6 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | bmi (kg/m2) | underweight | 1 | both |  | 18.5 | all | World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000 |
  | bmi (kg/m2) | normal | 0 | both | 18.5 | 25.0 | all | World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000 |
  | bmi (kg/m2) | overweight | 1 | both | 25.0 | 30.0 | all | World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000 |
  | bmi (kg/m2) | obese | 2 | both | 30.0 |  | all | World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000 |

### 17. `waist_cm`

- **Meaning:** Waist, cm
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (waist); Bronze: cdc_body.BMXWAIST (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,009 of 5,452 rows (91.9 %); empty in 443
- **Values (cm):** min 55.5, 25th percentile 87.0, median 97.5, mean 99.2, 75th percentile 108.8, max 177.9

### 18. `waist_level`

- **Meaning:** normal or high (102 cm men, 88 cm women)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (waist); Bronze: cdc_body.BMXWAIST (BMX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,009 of 5,452 rows (91.9 %); empty in 443
- **Values:** `high` 2,827 (51.9 %); `normal` 2,182 (40.0 %); `(empty)` 443 (8.1 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | waist (cm) | normal | 0 | male |  | 102.0 | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | waist (cm) | high | 2 | male | 102.0 |  | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | waist (cm) | normal | 0 | female |  | 88.0 | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | waist (cm) | high | 2 | female | 88.0 |  | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |

### 19. `systolic_bp`

- **Meaning:** Blood pressure top number, average of the readings, mm Hg
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (systolic_bp); Bronze: cdc_blood_pressure.BPXSY1-4 (average, rule C3) (BPX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; C3: Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,082 of 5,452 rows (93.2 %); empty in 370
- **Values (mm Hg):** min 64.7, 25th percentile 110.7, median 119.3, mean 122.6, 75th percentile 132, max 216.7

### 20. `diastolic_bp`

- **Meaning:** Blood pressure bottom number, average of the readings, mm Hg
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (diastolic_bp); Bronze: cdc_blood_pressure.BPXDI1-4 (average without zeros, rule C3) (BPX_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; C3: Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,071 of 5,452 rows (93.0 %); empty in 381
- **Values (mm Hg):** min 31.3, 25th percentile 63.6, median 70.7, mean 70.5, 75th percentile 77.3, max 128

### 21. `bp_level`

- **Meaning:** normal, elevated, stage_1 or stage_2 (ACC/AHA 2017), the worse of the two numbers
- **Type:** varchar(20), may be empty
- **How it is made:** from systolic_bp, diastolic_bp; Bronze: cdc_blood_pressure.BPXSY1-4, BPXDI1-4 (BPX_H)
- **Rules:** L2: bp_level = the worse of the two blood pressure numbers (normal, elevated, stage_1, stage_2); needs both numbers
- **Filled:** 5,071 of 5,452 rows (93.0 %); empty in 381
- **Values:** `normal` 2,449 (44.9 %); `stage_1` 984 (18.0 %); `elevated` 826 (15.2 %); `stage_2` 812 (14.9 %); `(empty)` 381 (7.0 %)
- **Guideline levels behind it** (gold.dim_level, rule L1, the worse of the two numbers, rule L2):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | diastolic_bp (mm Hg) | normal | 0 | both |  | 80.0 | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | diastolic_bp (mm Hg) | stage_1 | 2 | both | 80.0 | 90.0 | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | diastolic_bp (mm Hg) | stage_2 | 3 | both | 90.0 |  | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | systolic_bp (mm Hg) | normal | 0 | both |  | 120.0 | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | systolic_bp (mm Hg) | elevated | 1 | both | 120.0 | 130.0 | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | systolic_bp (mm Hg) | stage_1 | 2 | both | 130.0 | 140.0 | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |
  | systolic_bp (mm Hg) | stage_2 | 3 | both | 140.0 |  | all | Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115 |

### 22. `sugar_hba1c`

- **Meaning:** HbA1c result, %
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.checkup (sugar_hba1c); Bronze: cdc_sugar_test.LBXGH (GHB_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,073 of 5,452 rows (93.0 %); empty in 379
- **Values (%):** min 3.5, 25th percentile 5.2, median 5.5, mean 5.7, 75th percentile 5.8, max 17.5

### 23. `sugar_level`

- **Meaning:** normal, prediabetes or diabetes (ADA)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (sugar_hba1c); Bronze: cdc_sugar_test.LBXGH (GHB_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,073 of 5,452 rows (93.0 %); empty in 379
- **Values:** `normal` 3,239 (59.4 %); `prediabetes` 1,287 (23.6 %); `diabetes` 547 (10.0 %); `(empty)` 379 (7.0 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | sugar_hba1c (%) | normal | 0 | both |  | 5.7 | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |
  | sugar_hba1c (%) | prediabetes | 1 | both | 5.7 | 6.5 | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |
  | sugar_hba1c (%) | diabetes | 2 | both | 6.5 |  | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |

### 24. `fasting_sugar`

- **Meaning:** Fasting blood sugar, mg/dL (morning group only)
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (fasting_sugar); Bronze: cdc_fasting_sugar_test.LBXGLU (GLU_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,403 of 5,452 rows (44.1 %); empty in 3,049
- **Values (mg/dL):** min 51.0, 25th percentile 92.0, median 99.0, mean 107.2, 75th percentile 108, max 421

### 25. `fasting_sugar_level`

- **Meaning:** normal, prediabetes or diabetes (ADA)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (fasting_sugar); Bronze: cdc_fasting_sugar_test.LBXGLU (GLU_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,403 of 5,452 rows (44.1 %); empty in 3,049
- **Values:** `(empty)` 3,049 (55.9 %); `normal` 1,267 (23.2 %); `prediabetes` 858 (15.7 %); `diabetes` 278 (5.1 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | fasting_sugar (mg/dL) | normal | 0 | both |  | 100.0 | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |
  | fasting_sugar (mg/dL) | prediabetes | 1 | both | 100.0 | 126.0 | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |
  | fasting_sugar (mg/dL) | diabetes | 2 | both | 126.0 |  | all | American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1) |

### 26. `cholesterol`

- **Meaning:** Total cholesterol, mg/dL
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (cholesterol); Bronze: cdc_cholesterol_test.LBXTC (TCHOL_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,026 of 5,452 rows (92.2 %); empty in 426
- **Values (mg/dL):** min 69.0, 25th percentile 161, median 187, mean 189.6, 75th percentile 214, max 813

### 27. `cholesterol_level`

- **Meaning:** desirable, borderline_high or high (NCEP)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (cholesterol); Bronze: cdc_cholesterol_test.LBXTC (TCHOL_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,026 of 5,452 rows (92.2 %); empty in 426
- **Values:** `desirable` 3,145 (57.7 %); `borderline_high` 1,320 (24.2 %); `high` 561 (10.3 %); `(empty)` 426 (7.8 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | cholesterol (mg/dL) | desirable | 0 | both |  | 200.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | cholesterol (mg/dL) | borderline_high | 1 | both | 200.0 | 240.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | cholesterol (mg/dL) | high | 2 | both | 240.0 |  | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |

### 28. `hdl`

- **Meaning:** HDL (good) cholesterol, mg/dL
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (hdl); Bronze: cdc_hdl_test.LBDHDD (HDL_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,026 of 5,452 rows (92.2 %); empty in 426
- **Values (mg/dL):** min 10.0, 25th percentile 41.0, median 50.0, mean 52.6, 75th percentile 61.0, max 173

### 29. `hdl_level`

- **Meaning:** low or normal (40 men, 50 women)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (hdl); Bronze: cdc_hdl_test.LBDHDD (HDL_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,026 of 5,452 rows (92.2 %); empty in 426
- **Values:** `normal` 3,394 (62.3 %); `low` 1,632 (29.9 %); `(empty)` 426 (7.8 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | hdl (mg/dL) | low | 2 | male |  | 40.0 | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | hdl (mg/dL) | normal | 0 | male | 40.0 |  | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | hdl (mg/dL) | low | 2 | female |  | 50.0 | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |
  | hdl (mg/dL) | normal | 0 | female | 50.0 |  | all | Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752 |

### 30. `ldl`

- **Meaning:** LDL (bad) cholesterol, mg/dL (morning group only)
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (ldl); Bronze: cdc_triglyceride_test.LBDLDL (TRIGLY_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,347 of 5,452 rows (43.0 %); empty in 3,105
- **Values (mg/dL):** min 14.0, 25th percentile 87.0, median 109, mean 111.7, 75th percentile 134, max 375

### 31. `ldl_level`

- **Meaning:** optimal ... very_high (NCEP)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (ldl); Bronze: cdc_triglyceride_test.LBDLDL (TRIGLY_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,347 of 5,452 rows (43.0 %); empty in 3,105
- **Values:** `(empty)` 3,105 (57.0 %); `optimal` 909 (16.7 %); `near_optimal` 773 (14.2 %); `borderline_high` 454 (8.3 %); `high` 161 (3.0 %); `very_high` 50 (0.9 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | ldl (mg/dL) | optimal | 0 | both |  | 100.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | ldl (mg/dL) | near_optimal | 0 | both | 100.0 | 130.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | ldl (mg/dL) | borderline_high | 1 | both | 130.0 | 160.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | ldl (mg/dL) | high | 2 | both | 160.0 | 190.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | ldl (mg/dL) | very_high | 3 | both | 190.0 |  | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |

### 32. `triglycerides`

- **Meaning:** Triglycerides (blood fats), mg/dL (morning group only)
- **Type:** decimal(6,1), may be empty
- **How it is made:** from silver.checkup (triglycerides); Bronze: cdc_triglyceride_test.LBXTR (TRIGLY_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,386 of 5,452 rows (43.8 %); empty in 3,066
- **Values (mg/dL):** min 14.0, 25th percentile 65.0, median 95.0, mean 121.4, 75th percentile 144, max 4,233

### 33. `triglycerides_level`

- **Meaning:** normal ... very_high (NCEP)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (triglycerides); Bronze: cdc_triglyceride_test.LBXTR (TRIGLY_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 2,386 of 5,452 rows (43.8 %); empty in 3,066
- **Values:** `(empty)` 3,066 (56.2 %); `normal` 1,827 (33.5 %); `high` 270 (5.0 %); `borderline_high` 269 (4.9 %); `very_high` 20 (0.4 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | triglycerides (mg/dL) | normal | 0 | both |  | 150.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | triglycerides (mg/dL) | borderline_high | 1 | both | 150.0 | 200.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | triglycerides (mg/dL) | high | 2 | both | 200.0 | 500.0 | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |
  | triglycerides (mg/dL) | very_high | 3 | both | 500.0 |  | all | National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002 |

### 34. `egfr`

- **Meaning:** Kidney filtering rate, mL/min/1.73m2 (CKD-EPI 2021 from creatinine, age, sex)
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.checkup (egfr); Bronze: creatinine, age and sex (CKD-EPI 2021 equation, rule C4) (BIOPRO_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; C4: egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,012 of 5,452 rows (91.9 %); empty in 440
- **Values (mL/min/1.73m2):** min 2.0, 25th percentile 82.4, median 98.3, mean 95.8, 75th percentile 111.6, max 148

### 35. `egfr_level`

- **Meaning:** normal, mildly_decreased, decreased or severely_decreased (KDIGO)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (egfr); Bronze: creatinine, age and sex (CKD-EPI 2021 equation, rule C4) (BIOPRO_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; C4: egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,012 of 5,452 rows (91.9 %); empty in 440
- **Values:** `normal` 3,239 (59.4 %); `mildly_decreased` 1,479 (27.1 %); `(empty)` 440 (8.1 %); `decreased` 248 (4.5 %); `severely_decreased` 46 (0.8 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | egfr (mL/min/1.73m2) | normal | 0 | both | 90.0 |  | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |
  | egfr (mL/min/1.73m2) | mildly_decreased | 1 | both | 60.0 | 90.0 | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |
  | egfr (mL/min/1.73m2) | decreased | 2 | both | 30.0 | 60.0 | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |
  | egfr (mL/min/1.73m2) | severely_decreased | 3 | both |  | 30.0 | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |

### 36. `urine_acr`

- **Meaning:** Albumin in the urine, mg/g
- **Type:** decimal(8,2), may be empty
- **How it is made:** from silver.checkup (urine_acr); Bronze: cdc_kidney_urine_test.URDACT (ALB_CR_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,159 of 5,452 rows (94.6 %); empty in 293
- **Values (mg/g):** min 0.2, 25th percentile 4.8, median 7.1, mean 43.8, 75th percentile 13.2, max 9,000

### 37. `urine_acr_level`

- **Meaning:** normal, moderately_increased or severely_increased (KDIGO)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (urine_acr); Bronze: cdc_kidney_urine_test.URDACT (ALB_CR_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,159 of 5,452 rows (94.6 %); empty in 293
- **Values:** `normal` 4,575 (83.9 %); `moderately_increased` 482 (8.8 %); `(empty)` 293 (5.4 %); `severely_increased` 102 (1.9 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | urine_acr (mg/g) | normal | 0 | both |  | 30.0 | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |
  | urine_acr (mg/g) | moderately_increased | 2 | both | 30.0 | 300.0 | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |
  | urine_acr (mg/g) | severely_increased | 3 | both | 300.0 |  | all | KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150 |

### 38. `hemoglobin`

- **Meaning:** Hemoglobin, g/dL
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.checkup (hemoglobin); Bronze: cdc_blood_count.LBXHGB (CBC_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,073 of 5,452 rows (93.0 %); empty in 379
- **Values (g/dL):** min 6.4, 25th percentile 13.1, median 14.0, mean 14.0, 75th percentile 15.0, max 19.5

### 39. `hemoglobin_level`

- **Meaning:** anemia or normal (WHO: 13 men, 12 women)
- **Type:** varchar(20), may be empty
- **How it is made:** from silver.checkup (hemoglobin); Bronze: cdc_blood_count.LBXHGB (CBC_H)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 5,073 of 5,452 rows (93.0 %); empty in 379
- **Values:** `normal` 4,568 (83.8 %); `anemia` 505 (9.3 %); `(empty)` 379 (7.0 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | hemoglobin (g/dL) | anemia | 2 | male |  | 13.0 | all | World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011 |
  | hemoglobin (g/dL) | normal | 0 | male | 13.0 |  | all | World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011 |
  | hemoglobin (g/dL) | anemia | 2 | female |  | 12.0 | all | World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011 |
  | hemoglobin (g/dL) | normal | 0 | female | 12.0 |  | all | World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011 |

### 40. `kidney_disease`

- **Meaning:** 1 = a sign of kidney disease (eGFR below 60 or urine albumin 30+), 0 = none, empty = not enough tests
- **Type:** bit, may be empty
- **How it is made:** from egfr, urine_acr; Bronze: cdc_kidney_blood_test.LBXSCR, cdc_kidney_urine_test.URDACT (BIOPRO_H, ALB_CR_H)
- **Rules:** K2: kidney_disease = 1 when eGFR is below 60 or urine albumin is 30 mg/g or more (KDIGO); 0 when both are measured and normal; else unknown
- **Filled:** 4,999 of 5,452 rows (91.7 %); empty in 453
- **Values:** `0` 4,220 (77.4 %); `1` 779 (14.3 %); `(empty)` 453 (8.3 %)

### 41. `metabolic_signs`

- **Meaning:** How many of the 5 metabolic syndrome signs were found (among the tests done)
- **Type:** tinyint, may be empty
- **How it is made:** from waist, triglycerides, hdl, blood pressure, fasting_sugar; Bronze: 5 CDC columns (BMX_H, TRIGLY_H, HDL_H, BPX_H, GLU_H)
- **Rules:** M1: metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it
- **Filled:** 5,417 of 5,452 rows (99.4 %); empty in 35
- **Values:** min 0.0, 25th percentile 0.0, median 1.0, mean 1.4, 75th percentile 2.0, max 5.0
- **Values:** `1.0` 1,635 (30.0 %); `2.0` 1,435 (26.3 %); `0.0` 1,387 (25.4 %); `3.0` 692 (12.7 %); `4.0` 204 (3.7 %); `5.0` 64 (1.2 %); `(empty)` 35 (0.6 %)

### 42. `metabolic_syndrome`

- **Meaning:** 1 = 3 or more signs, 0 = cannot reach 3, empty = the missing tests could decide it
- **Type:** bit, may be empty
- **How it is made:** from waist, triglycerides, hdl, blood pressure, fasting_sugar; Bronze: 5 CDC columns (BMX_H, TRIGLY_H, HDL_H, BPX_H, GLU_H)
- **Rules:** M1: metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it
- **Filled:** 3,198 of 5,452 rows (58.7 %); empty in 2,254
- **Values:** `(empty)` 2,254 (41.3 %); `0` 2,238 (41.0 %); `1` 960 (17.6 %)

### 43. `told_diabetes`

- **Meaning:** Did a doctor say diabetes? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_diabetes; Bronze: cdc_diabetes_question.DIQ010 (DIQ_H)
- **Rules:** P4: told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don't know) or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 4,763 (87.4 %); `yes` 651 (11.9 %); `unknown` 38 (0.7 %)

### 44. `told_high_cholesterol`

- **Meaning:** Did a doctor say high cholesterol? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person; Bronze: cdc_bp_cholesterol_questions.BPQ080, BPQ020 (BPQ_H)
- **Rules:** P5: told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 3,571 (65.5 %); `yes` 1,817 (33.3 %); `unknown` 64 (1.2 %)

### 45. `told_high_bp`

- **Meaning:** Did a doctor say high blood pressure? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person; Bronze: cdc_bp_cholesterol_questions.BPQ080, BPQ020 (BPQ_H)
- **Rules:** P5: told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 3,517 (64.5 %); `yes` 1,896 (34.8 %); `unknown` 39 (0.7 %)

### 46. `told_kidney_disease`

- **Meaning:** Did a doctor say weak or failing kidneys? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_kidney_disease; Bronze: cdc_kidney_question.KIQ022 (KIQ_U_H)
- **Rules:** P6: told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 5,243 (96.2 %); `yes` 168 (3.1 %); `unknown` 41 (0.8 %)

### 47. `hidden_high_sugar`

- **Meaning:** 1 = sugar in the diabetes range and no doctor ever said diabetes
- **Type:** bit, may be empty
- **How it is made:** from the levels above and the told_ answers; Bronze: -
- **Rules:** H1: hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no; H2: hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no; H3: hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no; H4: hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no
- **Filled:** 5,073 of 5,452 rows (93.0 %); empty in 379
- **Values:** `0` 4,939 (90.6 %); `(empty)` 379 (7.0 %); `1` 134 (2.5 %)

### 48. `hidden_high_cholesterol`

- **Meaning:** 1 = high cholesterol and no doctor ever said so
- **Type:** bit, may be empty
- **How it is made:** from the levels above and the told_ answers; Bronze: -
- **Rules:** H1: hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no; H2: hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no; H3: hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no; H4: hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no
- **Filled:** 5,023 of 5,452 rows (92.1 %); empty in 429
- **Values:** `0` 4,765 (87.4 %); `(empty)` 429 (7.9 %); `1` 258 (4.7 %)

### 49. `hidden_high_bp`

- **Meaning:** 1 = blood pressure stage 2 and no doctor ever said high blood pressure
- **Type:** bit, may be empty
- **How it is made:** from the levels above and the told_ answers; Bronze: -
- **Rules:** H1: hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no; H2: hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no; H3: hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no; H4: hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no
- **Filled:** 5,070 of 5,452 rows (93.0 %); empty in 382
- **Values:** `0` 4,801 (88.1 %); `(empty)` 382 (7.0 %); `1` 269 (4.9 %)

### 50. `hidden_kidney_disease`

- **Meaning:** 1 = a sign of kidney disease and no doctor ever said weak or failing kidneys
- **Type:** bit, may be empty
- **How it is made:** from the levels above and the told_ answers; Bronze: -
- **Rules:** H1: hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no; H2: hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no; H3: hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no; H4: hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no
- **Filled:** 4,997 of 5,452 rows (91.7 %); empty in 455
- **Values:** `0` 4,313 (79.1 %); `1` 684 (12.5 %); `(empty)` 455 (8.3 %)

### 51. `kcal_eaten`

- **Meaning:** Calories eaten in the one recorded day
- **Type:** int, may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 117, 25th percentile 1,450, median 1,957, mean 2,141.3, 75th percentile 2,614, max 12,108

### 52. `protein_pct`

- **Meaning:** Share of the calories from protein, %
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 0.0, 25th percentile 12.4, median 15.1, mean 16.0, 75th percentile 18.7, max 51.8

### 53. `carbs_pct`

- **Meaning:** Share of the calories from carbohydrate, %
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 3.9, 25th percentile 41.4, median 48.6, mean 48.4, 75th percentile 55.6, max 100.2

### 54. `fat_pct`

- **Meaning:** Share of the calories from fat, %
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 0.0, 25th percentile 28.2, median 34.0, mean 33.8, 75th percentile 39.6, max 70.2

### 55. `sat_fat_pct`

- **Meaning:** Share of the calories from saturated fat, %
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values (% of kcal):** min 0.0, 25th percentile 7.9, median 10.5, mean 10.7, 75th percentile 13.2, max 31.0

### 56. `sat_fat_level`

- **Meaning:** within (under 10 %) or above
- **Type:** varchar(20), may be empty
- **How it is made:** from from sat_fat_pct; Bronze: cdc_food_day (DR1TOT_H)
- **Rules:** L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** `above` 2,673 (49.0 %); `within` 2,103 (38.6 %); `(empty)` 676 (12.4 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | sat_fat_pct (% of kcal) | within | 0 | both |  | 10.0 | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |
  | sat_fat_pct (% of kcal) | above | 1 | both | 10.0 |  | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |

### 57. `fiber_per_1000kcal`

- **Meaning:** Grams of fiber for every 1,000 kcal
- **Type:** decimal(5,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values (g per 1000 kcal):** min 0.0, 25th percentile 5.2, median 7.4, mean 8.4, 75th percentile 10.4, max 62.9

### 58. `fiber_level`

- **Meaning:** low (under 14 g per 1,000 kcal) or enough
- **Type:** varchar(20), may be empty
- **How it is made:** from from fiber_per_1000kcal; Bronze: cdc_food_day (DR1TOT_H)
- **Rules:** L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** `low` 4,225 (77.5 %); `(empty)` 676 (12.4 %); `enough` 551 (10.1 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | fiber_per_1000kcal (g per 1000 kcal) | low | 1 | both |  | 14.0 | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |
  | fiber_per_1000kcal (g per 1000 kcal) | enough | 0 | both | 14.0 |  | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |

### 59. `sodium_mg`

- **Meaning:** Sodium (salt) eaten, mg
- **Type:** int, may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 29.0, 25th percentile 2,284, median 3,192.5, mean 3,534.4, 75th percentile 4,404.5, max 21,399

### 60. `sodium_level`

- **Meaning:** within (under 2,300 mg) or above
- **Type:** varchar(20), may be empty
- **How it is made:** from from sodium; Bronze: cdc_food_day (DR1TOT_H)
- **Rules:** L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** `above` 3,563 (65.4 %); `within` 1,213 (22.2 %); `(empty)` 676 (12.4 %)
- **Guideline levels behind it** (gold.dim_level, rule L1):

  | Measure | Level | Severity | Sex | From | Below | Ages | Source |
  |---|---|---|---|---|---|---|---|
  | sodium (mg per day) | within | 0 | both |  | 2,300.0 | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |
  | sodium (mg per day) | above | 1 | both | 2,300.0 |  | all | U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020 |

### 61. `sugar_g`

- **Meaning:** Total sugars eaten, g
- **Type:** decimal(6,1), may be empty
- **How it is made:** from silver.food_day; Bronze: cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI (DR1TOT_H)
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected; D1: Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000; L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 4,776 of 5,452 rows (87.6 %); empty in 676
- **Values:** min 0.1, 25th percentile 57.8, median 93.9, mean 111.8, 75th percentile 143.3, max 1,115.5

### 62. `kcal_need`

- **Meaning:** Calories needed a day: Mifflin-St Jeor resting calories x activity factor from the steps
- **Type:** int, may be empty
- **How it is made:** from weight, height, age, sex, avg_steps; Bronze: -
- **Rules:** E1: kcal_need = resting calories (Mifflin-St Jeor 1990: 10 x kg + 6.25 x cm - 5 x age, +5 men, -161 women) x the activity factor of the average steps
- **Filled:** 3,074 of 5,452 rows (56.4 %); empty in 2,378
- **Values:** min 897, 25th percentile 1,939, median 2,320, mean 2,356.0, 75th percentile 2,743.8, max 4,351

### 63. `kcal_target`

- **Meaning:** Calorie target: the need, or 500 less when BMI is 25 or more
- **Type:** int, may be empty
- **How it is made:** from kcal_need, bmi; Bronze: -
- **Rules:** E2: kcal_target = kcal_need + the calorie change of the BMI level (0, or -500 kcal when BMI is 25 or more)
- **Filled:** 3,074 of 5,452 rows (56.4 %); empty in 2,378
- **Values:** min 559, 25th percentile 1,616.2, median 1,986, mean 2,011.5, 75th percentile 2,392.5, max 3,851

### 64. `died`

- **Meaning:** 1 = died by 31 Dec 2019, 0 = alive
- **Type:** bit, may be empty
- **How it is made:** from silver.outcome; Bronze: nchs_deaths.ELIGSTAT, MORTSTAT, PERMTH_EXM (NHANES_2013_2014_MORT_2019_PUBLIC.dat)
- **Rules:** O1: Only people linked to the death records (ELIGSTAT = 1) get a row; O2: died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected
- **Filled:** 5,246 of 5,452 rows (96.2 %); empty in 206
- **Values:** `0` 4,969 (91.1 %); `1` 277 (5.1 %); `(empty)` 206 (3.8 %)

### 65. `years_followed`

- **Meaning:** Years from the exam to death or to the end of 2019
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.outcome; Bronze: nchs_deaths.ELIGSTAT, MORTSTAT, PERMTH_EXM (NHANES_2013_2014_MORT_2019_PUBLIC.dat)
- **Rules:** O1: Only people linked to the death records (ELIGSTAT = 1) get a row; O2: died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected
- **Filled:** 5,246 of 5,452 rows (96.2 %); empty in 206
- **Values:** min 0.0, 25th percentile 5.4, median 6.0, mean 5.9, 75th percentile 6.5, max 7.1
