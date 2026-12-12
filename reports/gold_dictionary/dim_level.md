# gold.dim_level

**The semantic layer: every published threshold stored as data, with its severity, sex and age limits and its source. gold.fn_level turns any value into one of these rows.**

| | |
|---|---|
| Kind | dimension |
| One row is | one guideline level of one measure (for example HbA1c 5.7 to below 6.5 % = prediabetes) |
| Rows | 66 |
| Columns | 12 |
| Primary key | level_key |
| Foreign keys | measure_key -> gold.dim_measure |
| Built from (Silver) | silver.guideline |
| Bronze tables | bronze.guidelines |
| Original files | warehouse/1_extract/guidelines.csv (typed from the published guidelines) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| L1 | GOLD | A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one) |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `level_key` | tinyint | no | PK | Number of the guideline level (gold.dim_level); empty for weight and height |
| 2 | `measure_key` | tinyint | no | FK -> gold.dim_measure | Number of what was measured (gold.dim_measure) |
| 3 | `level` | varchar(20) | no |  | Name of the level, e.g. normal, prediabetes, diabetes |
| 4 | `severity` | tinyint | no |  | 0 fine, 1 borderline, 2 a problem, 3 serious |
| 5 | `sex` | varchar(6) | yes |  | male or female when the limit differs by sex; empty = everyone |
| 6 | `low` | decimal(8,1) | yes |  | The level starts at this value |
| 7 | `high` | decimal(8,1) | yes |  | The level ends below this value |
| 8 | `age_from` | tinyint | yes |  | Youngest age the level applies to |
| 9 | `age_to` | tinyint | yes |  | Oldest age the level applies to |
| 10 | `factor` | decimal(7,3) | yes |  | Activity factor or daily calorie change |
| 11 | `meaning` | varchar(200) | no |  | The level in plain words |
| 12 | `source` | varchar(300) | no |  | The published guideline |

## Every column in detail

### 1. `level_key`

- **Meaning:** Number of the guideline level (gold.dim_level); empty for weight and height
- **Type:** tinyint, never empty, primary key
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 66 of 66 rows (100.0 %); empty in 0

### 2. `measure_key`

- **Meaning:** Number of what was measured (gold.dim_measure)
- **Type:** tinyint, never empty, refers to gold.dim_measure
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 66 of 66 rows (100.0 %); empty in 0

### 3. `level`

- **Meaning:** Name of the level, e.g. normal, prediabetes, diabetes
- **Type:** varchar(20), never empty
- **Filled:** 66 of 66 rows (100.0 %); empty in 0

### 4. `severity`

- **Meaning:** 0 fine, 1 borderline, 2 a problem, 3 serious
- **Type:** tinyint, never empty
- **Filled:** 66 of 66 rows (100.0 %); empty in 0
- **Values:** min 0, 25th percentile 0.0, median 1.0, mean 1.0, 75th percentile 2.0, max 3
- **Values:** `0` 27 (40.9 %); `1` 17 (25.8 %); `2` 16 (24.2 %); `3` 6 (9.1 %)

### 5. `sex`

- **Meaning:** male or female when the limit differs by sex; empty = everyone
- **Type:** varchar(6), may be empty
- **Filled:** 12 of 66 rows (18.2 %); empty in 54
- **Values:** `(empty)` 54 (81.8 %); `male` 6 (9.1 %); `female` 6 (9.1 %)

### 6. `low`

- **Meaning:** The level starts at this value
- **Type:** decimal(8,1), may be empty
- **Filled:** 42 of 66 rows (63.6 %); empty in 24
- **Values:** min 5.7, 25th percentile 30.0, median 100, mean 1,009.8, 75th percentile 197.5, max 10,000

### 7. `high`

- **Meaning:** The level ends below this value
- **Type:** decimal(8,1), may be empty
- **Filled:** 42 of 66 rows (63.6 %); empty in 24
- **Values:** min 5.7, 25th percentile 30.0, median 100, mean 1,009.8, 75th percentile 197.5, max 10,000

### 8. `age_from`

- **Meaning:** Youngest age the level applies to
- **Type:** tinyint, may be empty
- **Filled:** 4 of 66 rows (6.1 %); empty in 62
- **Values:** min 18.0, 25th percentile 18.0, median 39.0, mean 39.0, 75th percentile 60.0, max 60.0
- **Values:** `(empty)` 62 (93.9 %); `18.0` 2 (3.0 %); `60.0` 2 (3.0 %)

### 9. `age_to`

- **Meaning:** Oldest age the level applies to
- **Type:** tinyint, may be empty
- **Filled:** 4 of 66 rows (6.1 %); empty in 62
- **Values:** min 59.0, 25th percentile 59.0, median 89.5, mean 89.5, 75th percentile 120, max 120
- **Values:** `(empty)` 62 (93.9 %); `59.0` 2 (3.0 %); `120.0` 2 (3.0 %)

### 10. `factor`

- **Meaning:** Activity factor or daily calorie change
- **Type:** decimal(7,3), may be empty
- **Filled:** 6 of 66 rows (9.1 %); empty in 60
- **Values:** min -500, 25th percentile 0.3, median 1.3, mean -82.4, 75th percentile 1.5, max 1.7

### 11. `meaning`

- **Meaning:** The level in plain words
- **Type:** varchar(200), never empty
- **Filled:** 66 of 66 rows (100.0 %); empty in 0

### 12. `source`

- **Meaning:** The published guideline
- **Type:** varchar(300), never empty
- **Filled:** 66 of 66 rows (100.0 %); empty in 0
- **Values:** `National Cholesterol Education Program, Adult Treatment Panel III. NHLBI, 2002` 12 (18.2 %); `Grundy SM et al. Diagnosis and management of the metabolic syndrome: an AHA/NHLBI scientific statement. Circulation 2005;112:2735-2752` 8 (12.1 %); `KDIGO 2012 Clinical Practice Guideline for the Evaluation and Management of Chronic Kidney Disease. Kidney Int Suppl 2013;3(1):1-150` 7 (10.6 %); `Whelton PK et al. 2017 ACC/AHA Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults. Hypertension 2018;71:e13-e115` 7 (10.6 %); `American Diabetes Association. Standards of Care in Diabetes 2024, section 2 Diagnosis and Classification. Diabetes Care 47 (Suppl 1)` 6 (9.1 %); `U.S. Department of Agriculture and U.S. Department of Health and Human Services. Dietary Guidelines for Americans, 2020-2025. 9th edition, 2020` 6 (9.1 %); `World Health Organization. Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity. WHO/NMH/NHD/MNM/11.1, 2011` 4 (6.1 %); `World Health Organization. Obesity: preventing and managing the global epidemic. WHO Technical Report Series 894, 2000` 4 (6.1 %); `Paluch AE et al. Daily steps and all-cause mortality: a meta-analysis of 15 international cohorts. Lancet Public Health 2022;7:e219-e228` 4 (6.1 %); `Steps: Tudor-Locke C, Bassett DR. How many steps/day are enough? Sports Med 2004;34(1):1-8. Factor: the usual activity multiplier, paired with the step group by PulseBridge (our rule)` 4 (6.1 %); `Watson NF et al. Recommended amount of sleep for a healthy adult: AASM and Sleep Research Society consensus. Sleep 2015;38(6):843-844` 2 (3.0 %); `NHLBI. Clinical Guidelines on the Identification, Evaluation, and Treatment of Overweight and Obesity in Adults. NIH Publication 98-4083, 1998` 2 (3.0 %)
