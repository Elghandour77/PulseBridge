# gold.dim_dataset

**The two populations in the warehouse and the sources behind each.**

| | |
|---|---|
| Kind | dimension |
| One row is | one dataset |
| Rows | 2 |
| Columns | 4 |
| Primary key | dataset_key |
| Foreign keys | - |
| Built from (Silver) | silver.person (dataset) |
| Bronze tables | - |
| Original files | meta.source |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `dataset_key` | tinyint | no | PK | Number of the dataset (gold.dim_dataset) |
| 2 | `dataset` | varchar(10) | no |  | NHANES or FITBIT |
| 3 | `people` | varchar(80) | no |  | Who the people are |
| 4 | `sources` | varchar(80) | no |  | The sources the data of these people comes from |

## Every column in detail

### 1. `dataset_key`

- **Meaning:** Number of the dataset (gold.dim_dataset)
- **Type:** tinyint, never empty, primary key
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 2 of 2 rows (100.0 %); empty in 0

### 2. `dataset`

- **Meaning:** NHANES or FITBIT
- **Type:** varchar(10), never empty
- **Filled:** 2 of 2 rows (100.0 %); empty in 0
- **Values:** `NHANES` 1 (50.0 %); `FITBIT` 1 (50.0 %)

### 3. `people`

- **Meaning:** Who the people are
- **Type:** varchar(80), never empty
- **Filled:** 2 of 2 rows (100.0 %); empty in 0
- **Values:** `US adults aged 20-79 examined in 2013-2014` 1 (50.0 %); `Real Fitbit users, March to May 2016` 1 (50.0 %)

### 4. `sources`

- **Meaning:** The sources the data of these people comes from
- **Type:** varchar(80), never empty
- **Filled:** 2 of 2 rows (100.0 %); empty in 0
- **Values:** `CDC NHANES, PhysioNet steps, NCHS death records` 1 (50.0 %); `Zenodo 53894 (RTI International)` 1 (50.0 %)
