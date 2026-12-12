# gold.fact_checkup

**Every blood test, urine test and exam value, cleaned, with its guideline level. Long format: one row per result, not one column per test.**

| | |
|---|---|
| Kind | fact |
| One row is | one check-up result of one person (person x measure) |
| Rows | 73,304 |
| Columns | 4 |
| Primary key | person_key, measure_key |
| Foreign keys | person_key -> gold.dim_person; measure_key -> gold.dim_measure; level_key -> gold.dim_level |
| Built from (Silver) | silver.checkup |
| Bronze tables | bronze.cdc_sugar_test, cdc_fasting_sugar_test, cdc_cholesterol_test, cdc_hdl_test, cdc_triglyceride_test, cdc_kidney_blood_test, cdc_kidney_urine_test, cdc_blood_count, cdc_body, cdc_blood_pressure |
| Original files | GHB_H, GLU_H, TCHOL_H, HDL_H, TRIGLY_H, BIOPRO_H, ALB_CR_H, CBC_H, BMX_H, BPX_H (.XPT, CDC NHANES 2013-2014) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| C1 | SILVER | A blank result means the person was not tested or measured: no row |
| C2 | SILVER | A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected |
| C3 | SILVER | Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used |
| C4 | SILVER | egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal |
| K1 | SILVER | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |
| L1 | GOLD | A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one) |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK, FK -> gold.dim_person | Short number for the person (gold.dim_person) |
| 2 | `measure_key` | tinyint | no | PK, FK -> gold.dim_measure | Number of what was measured (gold.dim_measure) |
| 3 | `level_key` | tinyint | yes | FK -> gold.dim_level | Number of the guideline level (gold.dim_level); empty for weight and height |
| 4 | `value` | decimal(10,3) | no |  | The result of the test or measure |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key, refers to gold.dim_person
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 73,304 of 73,304 rows (100.0 %); empty in 0

### 2. `measure_key`

- **Meaning:** Number of what was measured (gold.dim_measure)
- **Type:** tinyint, never empty, primary key, refers to gold.dim_measure
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 73,304 of 73,304 rows (100.0 %); empty in 0

### 3. `level_key`

- **Meaning:** Number of the guideline level (gold.dim_level); empty for weight and height
- **Type:** tinyint, may be empty, refers to gold.dim_level
- **How it is made:** from gold.fn_level(measure, value, age, sex); Bronze: -
- **Rules:** L1: A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one)
- **Filled:** 57,870 of 73,304 rows (78.9 %); empty in 15,434

### 4. `value`

- **Meaning:** The result of the test or measure
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.checkup.value; Bronze: the test column of each CDC file (see gold.dim_measure and meta.measure.comes_from)
- **Rules:** C1: A blank result means the person was not tested or measured: no row; C2: A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected; C3: Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used; C4: egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal
- **Filled:** 73,304 of 73,304 rows (100.0 %); empty in 0
- **Values:** min 0.2, 25th percentile 15.4, median 73.0, mean 78.7, 75th percentile 114.5, max 9,000
