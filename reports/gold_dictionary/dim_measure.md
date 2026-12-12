# gold.dim_measure

**The list of measures with their names, units and how they are measured; every check-up value and every guideline level points here.**

| | |
|---|---|
| Kind | dimension |
| One row is | one thing that is measured (a blood test, an exam value, a watch or food value, or a calculated value) |
| Rows | 23 |
| Columns | 5 |
| Primary key | measure_key |
| Foreign keys | - |
| Built from (Silver) | meta.measure |
| Bronze tables | - |
| Original files | written in 2_sql/00_setup.sql from the CDC codebooks |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `measure_key` | tinyint | no | PK | Number of what was measured (gold.dim_measure) |
| 2 | `measure` | varchar(20) | no |  | Short name of what is measured or calculated |
| 3 | `measure_name` | varchar(50) | no |  | The name in plain words |
| 4 | `unit` | varchar(16) | no |  | Unit |
| 5 | `measured_by` | varchar(12) | no |  | blood test, urine test, exam, watch, food record or calculated |

## Every column in detail

### 1. `measure_key`

- **Meaning:** Number of what was measured (gold.dim_measure)
- **Type:** tinyint, never empty, primary key
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 23 of 23 rows (100.0 %); empty in 0

### 2. `measure`

- **Meaning:** Short name of what is measured or calculated
- **Type:** varchar(20), never empty
- **Filled:** 23 of 23 rows (100.0 %); empty in 0

### 3. `measure_name`

- **Meaning:** The name in plain words
- **Type:** varchar(50), never empty
- **Filled:** 23 of 23 rows (100.0 %); empty in 0

### 4. `unit`

- **Meaning:** Unit
- **Type:** varchar(16), never empty
- **Filled:** 23 of 23 rows (100.0 %); empty in 0
- **Values:** `mg/dL` 6 (26.1 %); `kg/m2` 2 (8.7 %); `mm Hg` 2 (8.7 %); `cm` 2 (8.7 %); `steps per day` 2 (8.7 %); `g/dL` 1 (4.3 %); `%` 1 (4.3 %); `mL/min/1.73m2` 1 (4.3 %); `kg` 1 (4.3 %); `mg/g` 1 (4.3 %); `g per 1000 kcal` 1 (4.3 %); `% of kcal` 1 (4.3 %); `mg per day` 1 (4.3 %); `hours` 1 (4.3 %)

### 5. `measured_by`

- **Meaning:** blood test, urine test, exam, watch, food record or calculated
- **Type:** varchar(12), never empty
- **Filled:** 23 of 23 rows (100.0 %); empty in 0
- **Values:** `blood test` 8 (34.8 %); `exam` 6 (26.1 %); `calculated` 3 (13.0 %); `food record` 3 (13.0 %); `watch` 2 (8.7 %); `urine test` 1 (4.3 %)
