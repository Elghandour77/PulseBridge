# gold.fact_food_day

**Energy and nutrients eaten in one day, as recorded by NHANES interviewers.**

| | |
|---|---|
| Kind | fact |
| One row is | one person's first day of food recall (24-hour dietary interview) |
| Rows | 4,776 |
| Columns | 9 |
| Primary key | person_key |
| Foreign keys | person_key -> gold.dim_person |
| Built from (Silver) | silver.food_day |
| Bronze tables | bronze.cdc_food_day |
| Original files | DR1TOT_H.XPT (CDC NHANES 2013-2014) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| F1 | SILVER | Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded |
| F2 | SILVER | Calories and nutrients must be numbers, calories above 0, else the row is rejected |
| K1 | SILVER | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK, FK -> gold.dim_person | Short number for the person (gold.dim_person) |
| 2 | `kcal` | decimal(10,3) | no |  | Calories eaten that day |
| 3 | `protein_g` | decimal(10,3) | no |  | Protein, g |
| 4 | `carbs_g` | decimal(10,3) | no |  | Carbohydrate, g |
| 5 | `sugar_g` | decimal(10,3) | no |  | Total sugars, g |
| 6 | `fiber_g` | decimal(10,3) | no |  | Fiber, g |
| 7 | `fat_g` | decimal(10,3) | no |  | Fat, g |
| 8 | `sat_fat_g` | decimal(10,3) | no |  | Saturated fat, g |
| 9 | `sodium_mg` | decimal(10,3) | no |  | Sodium (salt), mg |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key, refers to gold.dim_person
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0

### 2. `kcal`

- **Meaning:** Calories eaten that day
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.kcal; Bronze: cdc_food_day.DR1TKCAL
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 117, 25th percentile 1,450, median 1,957, mean 2,141.3, 75th percentile 2,614, max 12,108

### 3. `protein_g`

- **Meaning:** Protein, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.protein_g; Bronze: cdc_food_day.DR1TPROT
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 0.0, 25th percentile 52.6, median 74.9, mean 83.5, 75th percentile 102.8, max 557.9

### 4. `carbs_g`

- **Meaning:** Carbohydrate, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.carbs_g; Bronze: cdc_food_day.DR1TCARB
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 8.7, 25th percentile 165.8, median 232.5, mean 255.5, 75th percentile 315.2, max 1,423.9

### 5. `sugar_g`

- **Meaning:** Total sugars, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.sugar_g; Bronze: cdc_food_day.DR1TSUGR
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 0.1, 25th percentile 57.7, median 93.9, mean 111.8, 75th percentile 143.3, max 1,115.5

### 6. `fiber_g`

- **Meaning:** Fiber, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.fiber_g; Bronze: cdc_food_day.DR1TFIBE
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 0.0, 25th percentile 9.5, median 14.7, mean 17.1, 75th percentile 22.0, max 136.3

### 7. `fat_g`

- **Meaning:** Fat, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.fat_g; Bronze: cdc_food_day.DR1TTFAT
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 0.0, 25th percentile 49.0, median 73.2, mean 82.0, 75th percentile 104.0, max 548.4

### 8. `sat_fat_g`

- **Meaning:** Saturated fat, g
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.sat_fat_g; Bronze: cdc_food_day.DR1TSFAT
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 0.0, 25th percentile 14.4, median 22.7, mean 26.2, 75th percentile 34.0, max 177.5

### 9. `sodium_mg`

- **Meaning:** Sodium (salt), mg
- **Type:** decimal(10,3), never empty
- **How it is made:** from silver.food_day.sodium_mg; Bronze: cdc_food_day.DR1TSODI
- **Rules:** F1: Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded; F2: Calories and nutrients must be numbers, calories above 0, else the row is rejected
- **Filled:** 4,776 of 4,776 rows (100.0 %); empty in 0
- **Values:** min 29.0, 25th percentile 2,284, median 3,192.5, mean 3,534.4, 75th percentile 4,404.5, max 21,399
