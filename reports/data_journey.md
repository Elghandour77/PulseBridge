# PulseBridge: Data Journey

_Does your watch show what is in your blood? Generated 2026-11-29 22:35._

## The steps, in order

| step | stage | where | what_happens | rows |
|---|---|---|---|---|
| 0 | Raw files | data\inbox | Downloaded from the 5 sources, never edited | XPT, .dat, .csv.xz, .zip |
| 1 | CSV | C:\PulseBridgeData\csv | Only the columns we use, values unchanged; PhysioNet minutes added into steps per day | 266,615 |
| 2 | Bronze | bronze.* | Each CSV in its own table, as text, checked against the manifest and CDC | 266,615 |
| 3 | Silver | silver.* | Clean, typed, plain names; out-of-study rows counted, bad rows rejected with a reason | 130,749 |
| 4 | Gold | gold.* | Star schema: facts with keys to the dimensions, one summary row per person | 125,297 fact rows |

## Trace 1: one NHANES person (NHANES-73595)

Their age and sex, their sugar test and their answer to the doctor question, from the original file to Gold.

_0. data\inbox\cdc\DEMO_H.XPT (CDC): numbers with CDC codes, 1 = male_

| SEQN | RIAGENDR | RIDAGEYR |
|---|---|---|
| 73595 | 1.0 | 58.0 |

_0. data\inbox\cdc\GHB_H.XPT_

| SEQN | LBXGH |
|---|---|
| 73595 | 7.7 |

_0. data\inbox\cdc\DIQ_H.XPT: 2 = a doctor never said diabetes_

| SEQN | DIQ010 |
|---|---|
| 73595 | 2.0 |

```
SEQN,RIAGENDR,RIDAGEYR
73595,1,58

SEQN,LBXGH
73595,7.7

SEQN,DIQ010
73595,2
```

1. The same values in the CSV files (above) and 2. in Bronze, still text:

| SEQN | RIAGENDR | RIDAGEYR | LBXGH | DIQ010 |
|---|---|---|---|---|
| 73595 | 1 | 58 | 7.7 | 2 |

_3. Silver person: plain names, words instead of codes (rules P1, P3, P4)_

| person_id | dataset | age | sex | told_diabetes | told_high_cholesterol |
|---|---|---|---|---|---|
| NHANES-73595 | NHANES | 58 | male | 0 | 0 |

_3. Silver checkup: one row per test or measure (5 of them shown)_

| person_id | measure | value | unit |
|---|---|---|---|
| NHANES-73595 | bmi | 31.200 | kg/m2 |
| NHANES-73595 | cholesterol | 165.000 | mg/dL |
| NHANES-73595 | egfr | 86.200 | mL/min/1.73m2 |
| NHANES-73595 | sugar_hba1c | 7.700 | % |
| NHANES-73595 | systolic_bp | 142.700 | mm Hg |

_4. Gold fact_checkup with its dimensions: every result gets its guideline level (gold.fn_level)_

| person_key | person_id | measure | level | value |
|---:|---|---|---|---|
| 56 | NHANES-73595 | bmi | obese | 31.200 |
| 56 | NHANES-73595 | cholesterol | desirable | 165.000 |
| 56 | NHANES-73595 | egfr | mildly_decreased | 86.200 |
| 56 | NHANES-73595 | sugar_hba1c | diabetes | 7.700 |
| 56 | NHANES-73595 | systolic_bp | stage_2 | 142.700 |

## Trace 2: the same person's week on the watch

Steps come from PhysioNet, hours worn and sleep from CDC: two sources joined on person and day.

_2. Bronze physionet_daily_steps (PhysioNet): the 1,440 minute counts of each day added up by the extract step_

| SEQN | PAXDAYM | PAXDAYWM | steps | minutes_with_data |
|---|---|---|---|---|
| 73595 | 1 | 3 | 98 | 150 |
| 73595 | 2 | 4 | 15800 | 1440 |
| 73595 | 3 | 5 | 20939 | 1440 |
| 73595 | 4 | 6 | 20835 | 1440 |
| 73595 | 5 | 7 | 19586 | 1440 |
| 73595 | 6 | 1 | 9028 | 1440 |
| 73595 | 7 | 2 | 17248 | 1440 |
| 73595 | 8 | 3 | 18188 | 1440 |
| 73595 | 9 | 4 | 304 | 1299 |

_2. Bronze cdc_watch_days (CDC): minutes worn awake, minutes worn asleep, quality flags_

| SEQN | PAXDAYD | PAXDAYWD | PAXWWMD | PAXSWMD | PAXQFD |
|---|---|---|---|---|---|
| 73595 | 1 | 3 | 123 | 12 | 0 |
| 73595 | 2 | 4 | 1034 | 41 | 0 |
| 73595 | 3 | 5 | 1001 | 412 | 0 |
| 73595 | 4 | 6 | 1068 | 336 | 0 |
| 73595 | 5 | 7 | 1020 | 400 | 0 |
| 73595 | 6 | 1 | 924 | 469 | 0 |
| 73595 | 7 | 2 | 984 | 428 | 0 |
| 73595 | 8 | 3 | 1072 | 315 | 0 |
| 73595 | 9 | 4 | 25 | 397 | 0 |

_3. Silver watch_day: one row per day; full_day = a complete day really worn (rule W2)_

| day_no | weekday | steps | sleep_hours | worn_hours | full_day |
|---|---|---:|---|---|---|
| 1 | Tuesday | 98 | 0.2 | 2.3 | 0 |
| 2 | Wednesday | 15,800 | 0.7 | 17.9 | 0 |
| 3 | Thursday | 20,939 | 6.9 | 23.6 | 1 |
| 4 | Friday | 20,835 | 5.6 | 23.4 | 1 |
| 5 | Saturday | 19,586 | 6.7 | 23.7 | 1 |
| 6 | Sunday | 9,028 | 7.8 | 23.2 | 1 |
| 7 | Monday | 17,248 | 7.1 | 23.5 | 1 |
| 8 | Tuesday | 18,188 | 5.3 | 23.1 | 1 |
| 9 | Wednesday | 304 | 6.6 | 7.0 | 0 |

_4. Gold person_summary: the watch and the blood of the same person in one row_

| person_id | full_days | avg_steps | steps_level | avg_sleep_hours | sleep_level | sugar_hba1c | sugar_level | told_diabetes | hidden_high_sugar | died |
|---|---|---:|---|---|---|---|---|---|---|---|
| NHANES-73595 | 6 | 17,637 | at_target | 6.6 | short | 7.7 | diabetes | no | 1 | 0 |

## Trace 3: a real Fitbit user (FITBIT-1503960366)

The day 4/12/2016 is in both Fitbit export files. Silver keeps one copy.

_0. Inside the two Zenodo zip files: the older export stopped in the middle of the day_

| Id | ActivityDate | TotalSteps | SedentaryMinutes | export_file |
|---|---|---|---|---|
| 1503960366 | 4/12/2016 | 224 | 32 | mturkfitbit_export_3.12.16-4.11.16.zip |
| 1503960366 | 4/12/2016 | 13162 | 728 | mturkfitbit_export_4.12.16-5.12.16.zip |

_2. Bronze keeps both copies, as delivered_

| Id | ActivityDate | TotalSteps | export_file |
|---|---|---|---|
| 1503960366 | 4/12/2016 | 224 | mturkfitbit_export_3.12.16-4.11.16.zip |
| 1503960366 | 4/12/2016 | 13162 | mturkfitbit_export_4.12.16-5.12.16.zip |

_3. Silver keeps the newer, complete copy (rule W4)_

| person_id | day_no | activity_date | weekday | steps | sleep_hours | full_day |
|---|---|---|---|---:|---|---|
| FITBIT-1503960366 | 19 | 2016-04-12 | Tuesday | 13,162 | 5.5 | 1 |

## How the warehouse answers a question

Do people who walk less have higher sugar? One query joins the watch summary to the blood levels:

```
SELECT steps_level, COUNT(*) AS people,
       SUM(IIF(sugar_level = 'diabetes', 1, 0)) AS diabetes
FROM gold.person_summary
WHERE steps_level IS NOT NULL AND sugar_level IS NOT NULL
GROUP BY steps_level;
```

| steps_level | people | diabetes | diabetes_pct |
|---|---:|---:|---:|
| below_target | 915 | 115 | 12.6 |
| at_target | 2,091 | 181 | 8.7 |

