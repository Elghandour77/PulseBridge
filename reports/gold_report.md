# PulseBridge Simple: Gold

_Does your watch show what is in your blood? Generated 2026-11-19 23:06, batch F26814DD-AB39-46B9-9ACF-5D674161AD40._

## Summary

A star schema built from Silver: facts (the numbers) around dimensions (who, what, when, which data), and one summary row per person.

| people | fact rows | dimensions | quality gates | hidden high sugar | hidden high cholesterol |
|---|---|---|---|---|---|
| **5,452** | **57,316** | **5** | **13 / 13** | **134** | **258** |

## The star schema

Each fact table holds numbers; the dimensions around it say who, what, when and which data.

_Bus matrix, read from the foreign keys (X = the fact uses that dimension)_

| fact_table | person | measure | level | weekday | dataset |
|---|---|---|---|---|---|
| fact_blood_test | X | X | X |  |  |
| fact_outcome | X |  |  |  |  |
| fact_watch_day | X |  |  | X | X |

| table_name | role | rows | columns |
|---|---|---:|---:|
| fact_blood_test | fact | 10,099 | 4 |
| fact_outcome | fact | 5,246 | 4 |
| fact_watch_day | fact | 41,971 | 8 |
| dim_dataset | dimension | 2 | 4 |
| dim_level | dimension | 12 | 9 |
| dim_measure | dimension | 4 | 5 |
| dim_person | dimension | 5,452 | 8 |
| dim_weekday | dimension | 7 | 3 |
| person_summary | summary | 5,452 | 20 |

## Quality gates: Gold says what Silver says

| gate_id | result | check_text | expected | actual |
|---|---|---|---|---|
| G1 | PASS | rows: silver.person = gold.dim_person | 5452 | 5452 |
| G1 | PASS | rows: silver.blood_test = gold.fact_blood_test | 10099 | 10099 |
| G1 | PASS | rows: silver.watch_day = gold.fact_watch_day | 41971 | 41971 |
| G1 | PASS | rows: silver.outcome = gold.fact_outcome | 5246 | 5246 |
| G1 | PASS | rows: gold.dim_person = gold.person_summary | 5452 | 5452 |
| G2 | PASS | sum of blood test values: Silver = Gold | 982176.1 | 982176.1 |
| G2 | PASS | sum of steps: Silver = Gold | 292132387 | 292132387 |
| G2 | PASS | number of deaths: Silver = Gold | 277 | 277 |
| G3 | PASS | every foreign key is enabled and trusted | 0 | 0 |
| G4 | PASS | every blood test falls in exactly one guideline level | 0 | 0 |
| G5 | PASS | summary average steps recomputed from the facts (people with 3+ full days) | 0 | 0 |
| G6 | PASS | hidden high sugar follows rule H1 (diabetes range and told no) | 0 | 0 |
| G6 | PASS | hidden high cholesterol follows rule H2 (high and told no) | 0 | 0 |

## The questions Gold answers

All numbers are counts of the study sample, not of the whole US population.

_1. Who has a hidden problem? (CUBE: every age group and sex) Hidden = the blood test is high and no doctor ever said so_

| age_group | sex | sugar_tested | hidden_high_sugar | hidden_sugar_pct | cholesterol_tested | hidden_high_cholesterol | hidden_cholesterol_pct |
|---|---|---:|---:|---:|---:|---:|---:|
| 20-39 | female | 935 | 6 | 0.6 | 927 | 43 | 4.6 |
| 20-39 | male | 880 | 7 | 0.8 | 875 | 48 | 5.5 |
| 20-39 | all | 1,815 | 13 | 0.7 | 1,802 | 91 | 5 |
| 40-59 | female | 988 | 22 | 2.2 | 979 | 55 | 5.6 |
| 40-59 | male | 872 | 35 | 4 | 861 | 59 | 6.9 |
| 40-59 | all | 1,860 | 57 | 3.1 | 1,840 | 114 | 6.2 |
| 60-79 | female | 729 | 31 | 4.3 | 722 | 37 | 5.1 |
| 60-79 | male | 669 | 33 | 4.9 | 659 | 16 | 2.4 |
| 60-79 | all | 1,398 | 64 | 4.6 | 1,381 | 53 | 3.8 |
| all ages | female | 2,652 | 59 | 2.2 | 2,628 | 135 | 5.1 |
| all ages | male | 2,421 | 75 | 3.1 | 2,395 | 123 | 5.1 |
| all ages | all | 5,073 | 134 | 2.6 | 5,023 | 258 | 5.1 |

_2. Do people who walk less have higher sugar? (drill-across: watch facts to blood facts)_

| steps_level | people | normal | prediabetes | diabetes | diabetes_pct | hidden_high_sugar |
|---|---:|---:|---:|---:|---:|---:|
| below_target | 915 | 560 | 240 | 115 | 12.6 | 23 |
| at_target | 2,091 | 1,362 | 548 | 181 | 8.7 | 56 |

> **attention**: 12.6 % of people below the step target have sugar in the diabetes range, against 8.7 % of people at the target.

_3. Do people who walk less die sooner? (drill-across: watch facts to outcome facts)_

| steps_level | people | deaths | died_pct | person_years | deaths_per_1000_person_years |
|---|---:|---:|---:|---:|---:|
| below_target | 941 | 73 | 7.8 | 5,429.2 | 13.45 |
| at_target | 2,141 | 72 | 3.4 | 12,687 | 5.68 |

> **attention**: 13.45 deaths per 1,000 person-years below the step target, against 5.68 at the target. Raw counts: age, illness and other causes are not taken out.

_4. Average steps by day of the week, NHANES and real Fitbit users side by side (PIVOT)_

| dataset | Sunday | Monday | Tuesday | Wednesday | Thursday | Friday | Saturday |
|---|---:|---:|---:|---:|---:|---:|---:|
| NHANES | 9,242 | 10,138 | 10,235 | 10,250 | 10,279 | 10,448 | 10,142 |
| FITBIT | 7,456 | 8,389 | 8,667 | 8,121 | 8,098 | 7,773 | 8,666 |

_5. Steps and sleep by dataset, then age group, then all (ROLLUP)_

| dataset | age_group | people | avg_steps | avg_sleep_hours |
|---|---|---:|---:|---:|
| NHANES | 20-39 | 1,055 | 10,321 | 7.4 |
| NHANES | 40-59 | 1,171 | 10,745 | 7.3 |
| NHANES | 60-79 | 862 | 8,760 | 7.9 |
| NHANES | all ages | 3,088 | 10,046 | 7.5 |
| FITBIT | unknown | 34 | 7,830 | 6.3 |
| FITBIT | all ages | 34 | 7,830 | 6.3 |
| all | all ages | 3,122 | 10,022 | 7.5 |

## One person, one row

gold.person_summary: everything about one person that the questions use.

| item | value |
|---|---|
| person_id | NHANES-73595 |
| dataset | NHANES |
| age_group | 40-59 |
| sex | male |
| full_days | 6 |
| avg_steps | 17637 |
| steps_level | at_target |
| avg_sleep_hours | 6.6 |
| sleep_level | short |
| sugar_hba1c | 7.7 |
| sugar_level | diabetes |
| cholesterol | 165.0 |
| cholesterol_level | desirable |
| told_diabetes | no |
| told_high_cholesterol | no |
| hidden_high_sugar | 1 |
| hidden_high_cholesterol | 0 |
| died | 0 |
| years_followed | 5.7 |

## What to keep in mind

- The numbers describe the study sample; they are not weighted to the US population.
- NHANES steps come from a wrist research watch (counted by the PhysioNet stepcount method) and Fitbit steps from Fitbit's own method: compare them with care.
- Fitbit users have no age, so they get no steps level (the target depends on age).
- NHANES sleep = hours the watch was worn while asleep.
- Death numbers are raw: age and illness are not taken out.

## What every column means

| table_name | column_name | data_type | meaning |
|---|---|---|---|
| dim_dataset | dataset_key | tinyint | Number of the dataset (gold.dim_dataset) |
| dim_dataset | dataset | varchar | NHANES or FITBIT |
| dim_dataset | people | varchar | Who the people are |
| dim_dataset | sources | varchar | The sources the data of these people comes from |
| dim_level | level_key | tinyint | Number of the guideline level (gold.dim_level) |
| dim_level | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| dim_level | level | varchar | Name of the level, e.g. normal, prediabetes, diabetes |
| dim_level | low | decimal | The level starts at this value |
| dim_level | high | decimal | The level ends below this value |
| dim_level | age_from | tinyint | Youngest age the level applies to |
| dim_level | age_to | tinyint | Oldest age the level applies to |
| dim_level | meaning | varchar | The level in plain words |
| dim_level | source | varchar | The published guideline |
| dim_measure | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| dim_measure | measure | varchar | sugar_hba1c, cholesterol, steps or sleep_hours |
| dim_measure | measure_name | varchar | The name in plain words |
| dim_measure | unit | varchar | Unit |
| dim_measure | measured_by | varchar | blood test or watch |
| dim_person | person_key | int | Short number for the person (gold.dim_person) |
| dim_person | person_id | varchar | Person id, e.g. NHANES-73557 |
| dim_person | dataset | varchar | NHANES or FITBIT |
| dim_person | age | tinyint | Age in years (NHANES only) |
| dim_person | age_group | varchar | 20-39, 40-59, 60-79 or unknown |
| dim_person | sex | varchar | male, female or unknown |
| dim_person | told_diabetes | varchar | Did a doctor say diabetes? yes, no or unknown |
| dim_person | told_high_cholesterol | varchar | Did a doctor say high cholesterol? yes, no or unknown |
| dim_weekday | weekday_key | tinyint | Day of the week, 1 = Sunday (gold.dim_weekday) |
| dim_weekday | weekday | varchar | Sunday ... Saturday |
| dim_weekday | is_weekend | bit | 1 for Saturday and Sunday |
| fact_blood_test | person_key | int | Short number for the person (gold.dim_person) |
| fact_blood_test | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| fact_blood_test | level_key | tinyint | Number of the guideline level (gold.dim_level) |
| fact_blood_test | value | decimal | The test result |
| fact_outcome | person_key | int | Short number for the person (gold.dim_person) |
| fact_outcome | died | bit | 1 = died by 31 Dec 2019, 0 = alive |
| fact_outcome | months_followed | smallint | Months from the exam to death or to the end of 2019 |
| fact_outcome | years_followed | decimal | Years from the exam to death or to the end of 2019 |
| fact_watch_day | person_key | int | Short number for the person (gold.dim_person) |
| fact_watch_day | day_no | tinyint | 1st, 2nd ... day the watch was worn |
| fact_watch_day | weekday_key | tinyint | Day of the week, 1 = Sunday (gold.dim_weekday) |
| fact_watch_day | dataset_key | tinyint | Number of the dataset (gold.dim_dataset) |
| fact_watch_day | steps | int | Steps that day |
| fact_watch_day | sleep_hours | decimal | Hours of sleep |
| fact_watch_day | worn_hours | decimal | Hours the watch was worn (NHANES only) |
| fact_watch_day | full_day | bit | 1 = a complete day the watch was really worn |
| person_summary | person_key | int | Short number for the person (gold.dim_person) |
| person_summary | person_id | varchar | Person id, e.g. NHANES-73557 |
| person_summary | dataset | varchar | NHANES or FITBIT |
| person_summary | age_group | varchar | 20-39, 40-59, 60-79 or unknown |
| person_summary | sex | varchar | male, female or unknown |
| person_summary | full_days | tinyint | Number of complete days the watch was worn |
| person_summary | avg_steps | int | Average steps per full day (needs 3 or more full days) |
| person_summary | steps_level | varchar | below_target or at_target (8,000 steps under 60, 6,000 from 60; empty when age is unknown) |
| person_summary | avg_sleep_hours | decimal | Average hours of sleep per full day |
| person_summary | sleep_level | varchar | short (under 7 hours) or enough |
| person_summary | sugar_hba1c | decimal | HbA1c result, % |
| person_summary | sugar_level | varchar | normal, prediabetes or diabetes (ADA levels) |
| person_summary | cholesterol | decimal | Total cholesterol, mg/dL |
| person_summary | cholesterol_level | varchar | desirable, borderline_high or high (NCEP levels) |
| person_summary | told_diabetes | varchar | Did a doctor say diabetes? yes, no or unknown |
| person_summary | told_high_cholesterol | varchar | Did a doctor say high cholesterol? yes, no or unknown |
| person_summary | hidden_high_sugar | bit | 1 = sugar in the diabetes range and no doctor ever said diabetes |
| person_summary | hidden_high_cholesterol | bit | 1 = high cholesterol and no doctor ever said so |
| person_summary | died | bit | 1 = died by 31 Dec 2019, 0 = alive |
| person_summary | years_followed | decimal | Years from the exam to death or to the end of 2019 |

