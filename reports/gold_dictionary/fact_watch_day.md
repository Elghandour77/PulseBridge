# gold.fact_watch_day

**Daily steps, sleep and wear time from the wrist device, with the flag that says whether the day is complete enough to use.**

| | |
|---|---|
| Kind | fact |
| One row is | one day of wear of one person (person x day number) |
| Rows | 41,971 |
| Columns | 8 |
| Primary key | person_key, day_no |
| Foreign keys | person_key -> gold.dim_person; weekday_key -> gold.dim_weekday; dataset_key -> gold.dim_dataset |
| Built from (Silver) | silver.watch_day |
| Bronze tables | bronze.physionet_daily_steps, bronze.cdc_watch_days, bronze.fitbit_daily_steps, bronze.fitbit_sleep |
| Original files | nhanes_1440_scsslsteps.csv.xz (PhysioNet), PAXDAY_H.XPT (CDC), the two Fitbit exports (Zenodo 53894) |
| Loaded by | gold.load_gold (2_sql/30_gold.sql), inside one transaction; checked by the Gold quality gates |

## Rules applied to this table

| Rule | Layer | Rule text |
|---|---|---|
| W1 | SILVER | NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear |
| W2 | SILVER | NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags |
| W3 | SILVER | Fitbit: a day with 0 steps means the watch was not worn (full_day = 0) |
| W4 | SILVER | Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day) |
| W5 | SILVER | Fitbit sleep: identical rows are kept once |
| W6 | SILVER | sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal |
| K1 | SILVER | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |

## Columns at a glance

| # | Column | Type | Null | Key | Meaning |
|---|---|---|---|---|---|
| 1 | `person_key` | int | no | PK, FK -> gold.dim_person | Short number for the person (gold.dim_person) |
| 2 | `day_no` | tinyint | no | PK | 1st, 2nd ... day the watch was worn |
| 3 | `weekday_key` | tinyint | no | FK -> gold.dim_weekday | Day of the week, 1 = Sunday (gold.dim_weekday) |
| 4 | `dataset_key` | tinyint | no | FK -> gold.dim_dataset | Number of the dataset (gold.dim_dataset) |
| 5 | `steps` | int | no |  | Steps that day |
| 6 | `sleep_hours` | decimal(4,1) | yes |  | Hours of sleep |
| 7 | `worn_hours` | decimal(4,1) | yes |  | Hours the watch was worn (NHANES only) |
| 8 | `full_day` | bit | no |  | 1 = a complete day the watch was really worn |

## Every column in detail

### 1. `person_key`

- **Meaning:** Short number for the person (gold.dim_person)
- **Type:** int, never empty, primary key, refers to gold.dim_person
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0

### 2. `day_no`

- **Meaning:** 1st, 2nd ... day the watch was worn
- **Type:** tinyint, never empty, primary key
- **How it is made:** from silver.watch_day.day_no; Bronze: NHANES: physionet_daily_steps.PAXDAYM, matched to cdc_watch_days.PAXDAYD; Fitbit: 1, 2, 3 ... in date order of fitbit_daily_steps.ActivityDate
- **Rules:** W1: NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0

### 3. `weekday_key`

- **Meaning:** Day of the week, 1 = Sunday (gold.dim_weekday)
- **Type:** tinyint, never empty, refers to gold.dim_weekday
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0

### 4. `dataset_key`

- **Meaning:** Number of the dataset (gold.dim_dataset)
- **Type:** tinyint, never empty, refers to gold.dim_dataset
- **How it is made:** surrogate key given by the warehouse (identity) or copied from the table it refers to
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0

### 5. `steps`

- **Meaning:** Steps that day
- **Type:** int, never empty
- **How it is made:** from silver.watch_day.steps; Bronze: physionet_daily_steps.steps (the 1,440 minute columns of the PhysioNet file added into one number per day by 1_extract); fitbit_daily_steps.TotalSteps
- **Rules:** W1: NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear; W3: Fitbit: a day with 0 steps means the watch was not worn (full_day = 0); W4: Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day)
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0
- **Values:** min 0, 25th percentile 2,378, median 6,060, mean 6,960.3, 75th percentile 10,191.5, max 57,038

### 6. `sleep_hours`

- **Meaning:** Hours of sleep
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.watch_day.sleep_hours; Bronze: cdc_watch_days.PAXSWMD; fitbit_sleep.TotalMinutesAsleep
- **Rules:** W5: Fitbit sleep: identical rows are kept once; W6: sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal
- **Filled:** 41,008 of 41,971 rows (97.7 %); empty in 963
- **Values:** min 0.0, 25th percentile 4.1, median 6.8, mean 6.2, 75th percentile 8.4, max 24.0

### 7. `worn_hours`

- **Meaning:** Hours the watch was worn (NHANES only)
- **Type:** decimal(4,1), may be empty
- **How it is made:** from silver.watch_day.worn_hours; Bronze: cdc_watch_days.PAXWWMD, PAXSWMD
- **Rules:** W6: sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal
- **Filled:** 40,598 of 41,971 rows (96.7 %); empty in 1,373
- **Values:** min 0.0, 25th percentile 11.2, median 22.7, mean 17.8, 75th percentile 23.1, max 24.0

### 8. `full_day`

- **Meaning:** 1 = a complete day the watch was really worn
- **Type:** bit, never empty
- **How it is made:** from silver.watch_day.full_day; Bronze: cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD
- **Rules:** W2: NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags; W3: Fitbit: a day with 0 steps means the watch was not worn (full_day = 0)
- **Filled:** 41,971 of 41,971 rows (100.0 %); empty in 0
- **Values:** `0` 22,829 (54.4 %); `1` 19,142 (45.6 %)
