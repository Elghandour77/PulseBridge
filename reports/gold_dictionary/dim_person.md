# gold.dim_person

**Who each person is: age, sex, and whether a doctor ever told them they have diabetes, high cholesterol, high blood pressure or weak kidneys.**

| | |
|---|---|
| Kind | dimension |
| One row is | one person of the study (an NHANES adult aged 20-79 or a Fitbit user) |
| Rows | 5,452 |
| Columns | 10 |
| Primary key | person_key |
| Foreign keys | - |
| Built from (Silver) | silver.person |
| Bronze tables | bronze.cdc_people, bronze.cdc_diabetes_question, bronze.cdc_bp_cholesterol_questions, bronze.cdc_kidney_question, bronze.fitbit_daily_steps |
| Original files | DEMO_H.XPT, DIQ_H.XPT, BPQ_H.XPT, KIQ_U_H.XPT (CDC NHANES 2013-2014); the Fitbit export (Zenodo 53894) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| P1 | SILVER | person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| P2 | SILVER | The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded |
| P3 | SILVER | sex: 1 = male, 2 = female (CDC codes) |
| P4 | SILVER | told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don't know) or blank = unknown |
| P5 | SILVER | told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown |
| P6 | SILVER | told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown |
| K1 | SILVER | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK | Short number for the person (gold.dim_person) |
| 2 | `person_id` | varchar(20) | no |  | Person id, e.g. NHANES-73557 |
| 3 | `dataset` | varchar(10) | no |  | NHANES or FITBIT |
| 4 | `age` | tinyint | yes |  | Age in years (NHANES only) |
| 5 | `age_group` | varchar(8) | no |  | 20-39, 40-59, 60-79 or unknown |
| 6 | `sex` | varchar(7) | no |  | male, female or unknown |
| 7 | `told_diabetes` | varchar(7) | no |  | Did a doctor say diabetes? yes, no or unknown |
| 8 | `told_high_cholesterol` | varchar(7) | no |  | Did a doctor say high cholesterol? yes, no or unknown |
| 9 | `told_high_bp` | varchar(7) | no |  | Did a doctor say high blood pressure? yes, no or unknown |
| 10 | `told_kidney_disease` | varchar(7) | no |  | Did a doctor say weak or failing kidneys? yes, no or unknown |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0

### 2. `person_id`

- **Meaning:** Person id, e.g. NHANES-73557
- **Type:** varchar(20), never empty
- **How it is made:** from silver.person.person_id; Bronze: cdc_people.SEQN; fitbit_daily_steps.Id
- **Rules:** P1: person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0

### 3. `dataset`

- **Meaning:** NHANES or FITBIT
- **Type:** varchar(10), never empty
- **How it is made:** from silver.person.dataset; Bronze: -
- **Rules:** P1: person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `NHANES` 5,417 (99.4 %); `FITBIT` 35 (0.6 %)

### 4. `age`

- **Meaning:** Age in years (NHANES only)
- **Type:** tinyint, may be empty
- **How it is made:** from silver.person.age; Bronze: cdc_people.RIDAGEYR
- **Rules:** P2: The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded
- **Filled:** 5,417 of 5,452 rows (99.4 %); empty in 35
- **Values:** min 20.0, 25th percentile 33.0, median 47.0, mean 47.1, 75th percentile 61.0, max 79.0

### 5. `age_group`

- **Meaning:** 20-39, 40-59, 60-79 or unknown
- **Type:** varchar(8), never empty
- **How it is made:** from from age; Bronze: cdc_people.RIDAGEYR
- **Rules:** P2: The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `40-59` 1,974 (36.2 %); `20-39` 1,954 (35.8 %); `60-79` 1,489 (27.3 %); `unknown` 35 (0.6 %)

### 6. `sex`

- **Meaning:** male, female or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.sex; Bronze: cdc_people.RIAGENDR
- **Rules:** P3: sex: 1 = male, 2 = female (CDC codes)
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `female` 2,820 (51.7 %); `male` 2,597 (47.6 %); `unknow` 35 (0.6 %)

### 7. `told_diabetes`

- **Meaning:** Did a doctor say diabetes? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_diabetes; Bronze: cdc_diabetes_question.DIQ010
- **Rules:** P4: told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don't know) or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 4,763 (87.4 %); `yes` 651 (11.9 %); `unknown` 38 (0.7 %)

### 8. `told_high_cholesterol`

- **Meaning:** Did a doctor say high cholesterol? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_high_cholesterol; Bronze: cdc_bp_cholesterol_questions.BPQ080
- **Rules:** P5: told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 3,571 (65.5 %); `yes` 1,817 (33.3 %); `unknown` 64 (1.2 %)

### 9. `told_high_bp`

- **Meaning:** Did a doctor say high blood pressure? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_high_bp; Bronze: cdc_bp_cholesterol_questions.BPQ020
- **Rules:** P5: told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 3,517 (64.5 %); `yes` 1,896 (34.8 %); `unknown` 39 (0.7 %)

### 10. `told_kidney_disease`

- **Meaning:** Did a doctor say weak or failing kidneys? yes, no or unknown
- **Type:** varchar(7), never empty
- **How it is made:** from silver.person.told_kidney_disease; Bronze: cdc_kidney_question.KIQ022
- **Rules:** P6: told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown
- **Filled:** 5,452 of 5,452 rows (100.0 %); empty in 0
- **Values:** `no` 5,243 (96.2 %); `yes` 168 (3.1 %); `unknown` 41 (0.8 %)
