# gold.fact_outcome

**Whether the person died by 31 December 2019 and how long they were followed after the exam.**

| | |
|---|---|
| Kind | fact |
| One row is | one NHANES person linked to the death records |
| Rows | 5,246 |
| Columns | 4 |
| Primary key | person_key |
| Foreign keys | person_key -> gold.dim_person |
| Built from (Silver) | silver.outcome |
| Bronze tables | bronze.nchs_deaths |
| Original files | NHANES_2013_2014_MORT_2019_PUBLIC.dat (NCHS linked mortality file) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| O1 | SILVER | Only people linked to the death records (ELIGSTAT = 1) get a row |
| O2 | SILVER | died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected |
| K1 | SILVER | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK, FK -> gold.dim_person | Short number for the person (gold.dim_person) |
| 2 | `died` | bit | no |  | 1 = died by 31 Dec 2019, 0 = alive |
| 3 | `months_followed` | smallint | no |  | Months from the exam to death or to the end of 2019 |
| 4 | `years_followed` | decimal(4,1) | no |  | Years from the exam to death or to the end of 2019 |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key, refers to gold.dim_person
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 5,246 of 5,246 rows (100.0 %); empty in 0

### 2. `died`

- **Meaning:** 1 = died by 31 Dec 2019, 0 = alive
- **Type:** bit, never empty
- **How it is made:** from silver.outcome.died; Bronze: nchs_deaths.MORTSTAT
- **Rules:** O1: Only people linked to the death records (ELIGSTAT = 1) get a row; O2: died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected
- **Filled:** 5,246 of 5,246 rows (100.0 %); empty in 0
- **Values:** `0` 4,969 (94.7 %); `1` 277 (5.3 %)

### 3. `months_followed`

- **Meaning:** Months from the exam to death or to the end of 2019
- **Type:** smallint, never empty
- **How it is made:** from silver.outcome.months_followed; Bronze: nchs_deaths.PERMTH_EXM
- **Rules:** O2: died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected
- **Filled:** 5,246 of 5,246 rows (100.0 %); empty in 0
- **Values:** min 0, 25th percentile 65.0, median 72.0, mean 70.2, 75th percentile 78.0, max 85

### 4. `years_followed`

- **Meaning:** Years from the exam to death or to the end of 2019
- **Type:** decimal(4,1), never empty
- **How it is made:** from months_followed / 12, one decimal; Bronze: nchs_deaths.PERMTH_EXM
- **Rules:** O2: died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected
- **Filled:** 5,246 of 5,246 rows (100.0 %); empty in 0
- **Values:** min 0.0, 25th percentile 5.4, median 6.0, mean 5.9, 75th percentile 6.5, max 7.1
