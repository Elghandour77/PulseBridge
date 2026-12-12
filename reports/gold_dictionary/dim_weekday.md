# gold.dim_weekday

**Day names and the weekend flag, to compare weekday and weekend activity.**

| | |
|---|---|
| Kind | dimension |
| One row is | one day of the week |
| Rows | 7 |
| Columns | 3 |
| Primary key | weekday_key |
| Foreign keys | - |
| Built from (Silver) | - |
| Bronze tables | - |
| Original files | generated in 2_sql/30_gold.sql |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `weekday_key` | tinyint | no | PK | Day of the week, 1 = Sunday (gold.dim_weekday) |
| 2 | `weekday` | varchar(9) | no |  | Sunday ... Saturday |
| 3 | `is_weekend` | bit | no |  | 1 for Saturday and Sunday |

## Every column in detail

### 1. `weekday_key`

- **Meaning:** Day of the week, 1 = Sunday (gold.dim_weekday)
- **Type:** tinyint, never empty, primary key
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 7 of 7 rows (100.0 %); empty in 0

### 2. `weekday`

- **Meaning:** Sunday ... Saturday
- **Type:** varchar(9), never empty
- **Filled:** 7 of 7 rows (100.0 %); empty in 0
- **Values:** `Sunday` 1 (14.3 %); `Monday` 1 (14.3 %); `Tuesday` 1 (14.3 %); `Wednesday` 1 (14.3 %); `Thursday` 1 (14.3 %); `Friday` 1 (14.3 %); `Saturday` 1 (14.3 %)

### 3. `is_weekend`

- **Meaning:** 1 for Saturday and Sunday
- **Type:** bit, never empty
- **Filled:** 7 of 7 rows (100.0 %); empty in 0
- **Values:** `0` 5 (71.4 %); `1` 2 (28.6 %)
