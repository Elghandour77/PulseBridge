# PulseBridge: Gold

_Does your watch show what is in your blood? Generated 2026-11-29 22:35, batch 3C9D9D16-3E30-4171-9F86-35738653D34E._

## Summary

A star schema built from Silver: facts (the numbers) around dimensions (who, what, when, which data), and one summary row per person.

| people | fact rows | dimensions | quality gates | hidden high sugar | hidden high cholesterol | hidden high blood pressure | hidden kidney disease |
|---|---|---|---|---|---|---|---|
| **5,452** | **125,297** | **5** | **16 / 16** | **134** | **258** | **269** | **684** |

## The star schema

Each fact table holds numbers; the dimensions around it say who, what, when and which data.

_Bus matrix, read from the foreign keys (X = the fact uses that dimension)_

| fact_table | person | measure | level | weekday | dataset |
|---|---|---|---|---|---|
| fact_checkup | X | X | X |  |  |
| fact_food_day | X |  |  |  |  |
| fact_outcome | X |  |  |  |  |
| fact_watch_day | X |  |  | X | X |

| table_name | role | rows | columns |
|---|---|---:|---:|
| fact_checkup | fact | 73,304 | 4 |
| fact_food_day | fact | 4,776 | 9 |
| fact_outcome | fact | 5,246 | 4 |
| fact_watch_day | fact | 41,971 | 8 |
| dim_dataset | dimension | 2 | 4 |
| dim_level | dimension | 66 | 12 |
| dim_measure | dimension | 23 | 5 |
| dim_person | dimension | 5,452 | 10 |
| dim_weekday | dimension | 7 | 3 |
| person_summary | summary | 5,452 | 65 |

## Quality gates: Gold says what Silver says

| gate_id | result | check_text | expected | actual |
|---|---|---|---|---|
| G1 | PASS | rows: silver.person = gold.dim_person | 5452 | 5452 |
| G1 | PASS | rows: silver.checkup = gold.fact_checkup | 73304 | 73304 |
| G1 | PASS | rows: silver.food_day = gold.fact_food_day | 4776 | 4776 |
| G1 | PASS | rows: silver.watch_day = gold.fact_watch_day | 41971 | 41971 |
| G1 | PASS | rows: silver.outcome = gold.fact_outcome | 5246 | 5246 |
| G1 | PASS | rows: gold.dim_person = gold.person_summary | 5452 | 5452 |
| G2 | PASS | sum of check-up values: Silver = Gold | 5766806.140 | 5766806.140 |
| G2 | PASS | sum of calories eaten: Silver = Gold | 10227021.000 | 10227021.000 |
| G2 | PASS | sum of steps: Silver = Gold | 292132387 | 292132387 |
| G2 | PASS | number of deaths: Silver = Gold | 277 | 277 |
| G3 | PASS | every foreign key is enabled and trusted | 0 | 0 |
| G4 | PASS | every check-up value of a measure with levels falls in exactly one level for the person's sex and age | 0 | 0 |
| G5 | PASS | summary average steps recomputed from the facts (people with 3+ full days) | 0 | 0 |
| G6 | PASS | hidden problems follow rules H1-H4 (the top level and the doctor said no) | 0 | 0 |
| G7 | PASS | kidney disease (K2) and metabolic syndrome (M1) recomputed from the numbers, without the levels | 0 | 0 |
| G8 | PASS | calories needed recomputed with the Mifflin-St Jeor formula and the step groups (rule E1) | 0 | 0 |

## The semantic layer: business words, defined once

A user asks for 'hidden high blood pressure' or 'kidney disease', not for columns. Gold defines each word once and every table, view, report and app uses that one definition: the measures (dim_measure), their guideline levels (dim_level, each with its published source), the function gold.fn_level that turns a value into a level, and the business rules below, each recomputed a second way by a quality gate.

_Business rules of Gold (meta.cleaning_rule) and the rows each one touched in this run_

| rule_id | rule_text | rows_this_run |
|---|---|---|
| A1 | Average steps and sleep use full days only, and only for people with at least 3 full days | 5,452 |
| D1 | Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000 | 4,776 |
| E1 | kcal_need = resting calories (Mifflin-St Jeor 1990: 10 x kg + 6.25 x cm - 5 x age, +5 men, -161 women) x the activity factor of the average steps | 3,074 |
| E2 | kcal_target = kcal_need + the calorie change of the BMI level (0, or -500 kcal when BMI is 25 or more) | 3,074 |
| H1 | hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no | 134 |
| H2 | hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no | 258 |
| H3 | hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no | 269 |
| H4 | hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no | 684 |
| K2 | kidney_disease = 1 when eGFR is below 60 or urine albumin is 30 mg/g or more (KDIGO); 0 when both are measured and normal; else unknown | 779 |
| L1 | A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one) | 66 + 73,304 + 5,255 |
| L2 | bp_level = the worse of the two blood pressure numbers (normal, elevated, stage_1, stage_2); needs both numbers | 5,071 |
| M1 | metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it | 960 |

_The measures and how many guideline levels each has_

| measure | measure_name | unit | measured_by | levels |
|---|---|---|---|---:|
| cholesterol | Total cholesterol | mg/dL | blood test | 3 |
| creatinine | Creatinine (kidney waste in the blood) | mg/dL | blood test | 0 |
| fasting_sugar | Fasting blood sugar | mg/dL | blood test | 3 |
| hdl | HDL (good) cholesterol | mg/dL | blood test | 4 |
| hemoglobin | Hemoglobin | g/dL | blood test | 4 |
| ldl | LDL (bad) cholesterol | mg/dL | blood test | 5 |
| sugar_hba1c | Blood sugar (HbA1c) | % | blood test | 3 |
| triglycerides | Triglycerides (blood fats) | mg/dL | blood test | 4 |
| egfr | Kidney filtering rate (eGFR) | mL/min/1.73m2 | calculated | 4 |
| bmi | Body mass index (BMI) | kg/m2 | exam | 4 |
| diastolic_bp | Blood pressure, bottom number | mm Hg | exam | 3 |
| height | Height | cm | exam | 0 |
| systolic_bp | Blood pressure, top number | mm Hg | exam | 4 |
| waist | Waist | cm | exam | 4 |
| weight | Weight | kg | exam | 0 |
| urine_acr | Albumin in the urine (ACR) | mg/g | urine test | 3 |
| activity | Activity level (from steps) | steps per day | calculated | 4 |
| calorie_target | Calorie plan (from BMI) | kg/m2 | calculated | 2 |
| fiber_per_1000kcal | Fiber for every 1,000 kcal | g per 1000 kcal | food record | 2 |
| sat_fat_pct | Saturated fat, share of calories | % of kcal | food record | 2 |
| sodium | Sodium (salt) | mg per day | food record | 2 |
| sleep_hours | Sleep | hours | watch | 2 |
| steps | Daily steps | steps per day | watch | 4 |

```
CREATE FUNCTION gold.fn_level (@measure, @value, @age, @sex) RETURNS TABLE AS RETURN
  SELECT level_key, level, severity, factor FROM gold.dim_level JOIN gold.dim_measure ...
  WHERE measure = @measure AND (low IS NULL OR @value >= low) AND (high IS NULL OR @value < high)
    AND (sex IS NULL OR sex = @sex) AND (age_from IS NULL OR @age BETWEEN age_from AND age_to);   -- rule L1
```

## Join relationships

Every fact row points to its dimensions with a foreign key (many fact rows to one dimension row). person_summary is one row per dim_person row (one to one). All foreign keys are enabled and trusted (gate G3).

| from_table | from_column | to_table | to_column | relation |
|---|---|---|---|---|
| dim_level | measure_key | dim_measure | measure_key | many to one |
| fact_checkup | level_key | dim_level | level_key | many to one |
| fact_checkup | measure_key | dim_measure | measure_key | many to one |
| fact_checkup | person_key | dim_person | person_key | many to one |
| fact_food_day | person_key | dim_person | person_key | one to one |
| fact_outcome | person_key | dim_person | person_key | one to one |
| fact_watch_day | dataset_key | dim_dataset | dataset_key | many to one |
| fact_watch_day | person_key | dim_person | person_key | many to one |
| fact_watch_day | weekday_key | dim_weekday | weekday_key | many to one |
| person_summary | person_key | dim_person | person_key | one to one |

## The questions Gold answers

All numbers are counts of the study sample, not of the whole US population.

_1. Who has a hidden problem? (CUBE: every age group and sex) Hidden = the blood test is high and no doctor ever said so_

| age_group | sex | sugar_tested | hidden_sugar_pct | cholesterol_tested | hidden_cholesterol_pct | bp_measured | hidden_bp_pct | kidney_tested | hidden_kidney_pct |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 20-39 | female | 935 | 0.6 | 927 | 4.6 | 937 | 1.2 | 919 | 9.5 |
| 20-39 | male | 880 | 0.8 | 875 | 5.5 | 885 | 3.8 | 865 | 4 |
| 20-39 | all | 1,815 | 0.7 | 1,802 | 5 | 1,822 | 2.5 | 1,784 | 6.8 |
| 40-59 | female | 988 | 2.2 | 979 | 5.6 | 977 | 4.2 | 972 | 12 |
| 40-59 | male | 872 | 4 | 861 | 6.9 | 876 | 7.4 | 864 | 11.2 |
| 40-59 | all | 1,860 | 3.1 | 1,840 | 6.2 | 1,853 | 5.7 | 1,836 | 11.7 |
| 60-79 | female | 729 | 4.3 | 722 | 5.1 | 722 | 7.3 | 714 | 26.6 |
| 60-79 | male | 669 | 4.9 | 659 | 2.4 | 673 | 9.7 | 663 | 23.8 |
| 60-79 | all | 1,398 | 4.6 | 1,381 | 3.8 | 1,395 | 8.5 | 1,377 | 25.3 |
| all ages | female | 2,652 | 2.2 | 2,628 | 5.1 | 2,636 | 4 | 2,605 | 15.1 |
| all ages | male | 2,421 | 3.1 | 2,395 | 5.1 | 2,434 | 6.7 | 2,392 | 12.1 |
| all ages | all | 5,073 | 2.6 | 5,023 | 5.1 | 5,070 | 5.3 | 4,997 | 13.7 |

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

_6. Every check-up result against the watch: the share with a problem (guideline severity 2 or 3) below and at the step target (drill-across)_

| measure_name | measured_by | tested_below_target | problem_pct_below_target | tested_at_target | problem_pct_at_target |
|---|---|---:|---:|---:|---:|
| Body mass index (BMI) | exam | 931 | 48.9 | 2,143 | 32.2 |
| Waist | exam | 893 | 68 | 2,118 | 51.6 |
| HDL (good) cholesterol | blood test | 910 | 40 | 2,071 | 27.2 |
| Kidney filtering rate (eGFR) | calculated | 908 | 9.6 | 2,067 | 3.7 |
| Albumin in the urine (ACR) | urine test | 928 | 14.8 | 2,135 | 9.2 |
| Hemoglobin | blood test | 915 | 13.7 | 2,091 | 8.4 |
| Blood sugar (HbA1c) | blood test | 915 | 12.6 | 2,091 | 8.7 |
| Fasting blood sugar | blood test | 398 | 10.8 | 1,030 | 9.9 |
| Blood pressure, top number | exam | 916 | 29.7 | 2,105 | 29 |
| Triglycerides (blood fats) | blood test | 397 | 11.8 | 1,025 | 11.3 |
| Total cholesterol | blood test | 910 | 11.6 | 2,071 | 11.4 |
| LDL (bad) cholesterol | blood test | 389 | 9.3 | 1,010 | 9.7 |
| Blood pressure, bottom number | exam | 912 | 16 | 2,103 | 17.7 |

_7. One day of food against the Dietary Guidelines, by age group (ROLLUP). One recorded day per person: true for the group, not for one person_

| age_group | people | avg_kcal_eaten | avg_kcal_need | too_much_salt_pct | low_fiber_pct | too_much_sat_fat_pct |
|---|---:|---:|---:|---:|---:|---:|
| 20-39 | 1,746 | 2,323 | 2,551 | 78.9 | 92.2 | 57.4 |
| 40-59 | 1,734 | 2,165 | 2,407 | 74.9 | 86.9 | 55.1 |
| 60-79 | 1,296 | 1,862 | 2,071 | 68.4 | 85.6 | 55.2 |
| all ages | 4,776 | 2,141 | 2,364 | 74.6 | 88.5 | 56 |

## One person, one row

gold.person_summary: everything about one person that the questions use.

| item | value |
|---|---|
| person_id | NHANES-73595 |
| dataset | NHANES |
| age | 58 |
| age_group | 40-59 |
| sex | male |
| full_days | 6 |
| avg_steps | 17637 |
| steps_level | at_target |
| avg_sleep_hours | 6.6 |
| sleep_level | short |
| activity_level | active |
| weight_kg | 96.0 |
| height_cm | 175.3 |
| bmi | 31.2 |
| bmi_level | obese |
| waist_cm | 114.8 |
| waist_level | high |
| systolic_bp | 142.7 |
| diastolic_bp | 83.3 |
| bp_level | stage_2 |
| sugar_hba1c | 7.7 |
| sugar_level | diabetes |
| fasting_sugar | - |
| fasting_sugar_level | - |
| cholesterol | 165.0 |
| cholesterol_level | desirable |
| hdl | 46.0 |
| hdl_level | normal |
| ldl | - |
| ldl_level | - |
| triglycerides | - |
| triglycerides_level | - |
| egfr | 86.2 |
| egfr_level | mildly_decreased |
| urine_acr | 18.75 |
| urine_acr_level | normal |
| hemoglobin | 14.8 |
| hemoglobin_level | normal |
| kidney_disease | 0 |
| metabolic_signs | 2 |
| metabolic_syndrome | - |
| told_diabetes | no |
| told_high_cholesterol | no |
| told_high_bp | no |
| told_kidney_disease | no |
| hidden_high_sugar | 1 |
| hidden_high_cholesterol | 0 |
| hidden_high_bp | 1 |
| hidden_kidney_disease | 0 |
| kcal_eaten | 1823 |
| protein_pct | 20.9 |
| carbs_pct | 33.1 |
| fat_pct | 47.1 |
| sat_fat_pct | 15.9 |
| sat_fat_level | above |
| fiber_per_1000kcal | 5.5 |
| fiber_level | low |
| sodium_mg | 4565 |
| sodium_level | above |
| sugar_g | 57.5 |
| kcal_need | 3054 |
| kcal_target | 2554 |
| died | 0 |
| years_followed | 5.7 |

## What to keep in mind

- The numbers describe the study sample; they are not weighted to the US population.
- NHANES steps come from a wrist research watch (counted by the PhysioNet stepcount method) and Fitbit steps from Fitbit's own method: compare them with care.
- Fitbit users have no age, so they get no steps level (the target depends on age).
- NHANES sleep = hours the watch was worn while asleep.
- Death numbers are raw: age and illness are not taken out.
- Every test was done once. A doctor confirms kidney disease or high blood pressure only after repeated tests, so 'a sign of' is the right word.
- The metabolic syndrome counts the measured signs only; people treated with medicines are not counted as having the sign.
- Food is one recorded day per person: right for groups, not for judging one person's diet.

## What every column means

| table_name | column_name | data_type | meaning |
|---|---|---|---|
| dim_dataset | dataset_key | tinyint | Number of the dataset (gold.dim_dataset) |
| dim_dataset | dataset | varchar | NHANES or FITBIT |
| dim_dataset | people | varchar | Who the people are |
| dim_dataset | sources | varchar | The sources the data of these people comes from |
| dim_level | level_key | tinyint | Number of the guideline level (gold.dim_level); empty for weight and height |
| dim_level | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| dim_level | level | varchar | Name of the level, e.g. normal, prediabetes, diabetes |
| dim_level | severity | tinyint | 0 fine, 1 borderline, 2 a problem, 3 serious |
| dim_level | sex | varchar | male or female when the limit differs by sex; empty = everyone |
| dim_level | low | decimal | The level starts at this value |
| dim_level | high | decimal | The level ends below this value |
| dim_level | age_from | tinyint | Youngest age the level applies to |
| dim_level | age_to | tinyint | Oldest age the level applies to |
| dim_level | factor | decimal | Activity factor or daily calorie change |
| dim_level | meaning | varchar | The level in plain words |
| dim_level | source | varchar | The published guideline |
| dim_measure | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| dim_measure | measure | varchar | Short name of what is measured or calculated |
| dim_measure | measure_name | varchar | The name in plain words |
| dim_measure | unit | varchar | Unit |
| dim_measure | measured_by | varchar | blood test, urine test, exam, watch, food record or calculated |
| dim_person | person_key | int | Short number for the person (gold.dim_person) |
| dim_person | person_id | varchar | Person id, e.g. NHANES-73557 |
| dim_person | dataset | varchar | NHANES or FITBIT |
| dim_person | age | tinyint | Age in years (NHANES only) |
| dim_person | age_group | varchar | 20-39, 40-59, 60-79 or unknown |
| dim_person | sex | varchar | male, female or unknown |
| dim_person | told_diabetes | varchar | Did a doctor say diabetes? yes, no or unknown |
| dim_person | told_high_cholesterol | varchar | Did a doctor say high cholesterol? yes, no or unknown |
| dim_person | told_high_bp | varchar | Did a doctor say high blood pressure? yes, no or unknown |
| dim_person | told_kidney_disease | varchar | Did a doctor say weak or failing kidneys? yes, no or unknown |
| dim_weekday | weekday_key | tinyint | Day of the week, 1 = Sunday (gold.dim_weekday) |
| dim_weekday | weekday | varchar | Sunday ... Saturday |
| dim_weekday | is_weekend | bit | 1 for Saturday and Sunday |
| fact_checkup | person_key | int | Short number for the person (gold.dim_person) |
| fact_checkup | measure_key | tinyint | Number of what was measured (gold.dim_measure) |
| fact_checkup | level_key | tinyint | Number of the guideline level (gold.dim_level); empty for weight and height |
| fact_checkup | value | decimal | The result of the test or measure |
| fact_food_day | person_key | int | Short number for the person (gold.dim_person) |
| fact_food_day | kcal | decimal | Calories eaten that day |
| fact_food_day | protein_g | decimal | Protein, g |
| fact_food_day | carbs_g | decimal | Carbohydrate, g |
| fact_food_day | sugar_g | decimal | Total sugars, g |
| fact_food_day | fiber_g | decimal | Fiber, g |
| fact_food_day | fat_g | decimal | Fat, g |
| fact_food_day | sat_fat_g | decimal | Saturated fat, g |
| fact_food_day | sodium_mg | decimal | Sodium (salt), mg |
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
| person_summary | age | tinyint | Age in years (NHANES only) |
| person_summary | age_group | varchar | 20-39, 40-59, 60-79 or unknown |
| person_summary | sex | varchar | male, female or unknown |
| person_summary | full_days | tinyint | Number of complete days the watch was worn |
| person_summary | avg_steps | int | Average steps per full day (needs 3 or more full days) |
| person_summary | steps_level | varchar | below_target or at_target (8,000 steps under 60, 6,000 from 60) |
| person_summary | avg_sleep_hours | decimal | Average hours of sleep per full day |
| person_summary | sleep_level | varchar | short (under 7 hours) or enough |
| person_summary | activity_level | varchar | sedentary, low_active, somewhat_active or active, from the average steps (used for calories) |
| person_summary | weight_kg | decimal | Weight, kg |
| person_summary | height_cm | decimal | Height, cm |
| person_summary | bmi | decimal | Body mass index, kg/m2 |
| person_summary | bmi_level | varchar | underweight, normal, overweight or obese (WHO) |
| person_summary | waist_cm | decimal | Waist, cm |
| person_summary | waist_level | varchar | normal or high (102 cm men, 88 cm women) |
| person_summary | systolic_bp | decimal | Blood pressure top number, average of the readings, mm Hg |
| person_summary | diastolic_bp | decimal | Blood pressure bottom number, average of the readings, mm Hg |
| person_summary | bp_level | varchar | normal, elevated, stage_1 or stage_2 (ACC/AHA 2017), the worse of the two numbers |
| person_summary | sugar_hba1c | decimal | HbA1c result, % |
| person_summary | sugar_level | varchar | normal, prediabetes or diabetes (ADA) |
| person_summary | fasting_sugar | decimal | Fasting blood sugar, mg/dL (morning group only) |
| person_summary | fasting_sugar_level | varchar | normal, prediabetes or diabetes (ADA) |
| person_summary | cholesterol | decimal | Total cholesterol, mg/dL |
| person_summary | cholesterol_level | varchar | desirable, borderline_high or high (NCEP) |
| person_summary | hdl | decimal | HDL (good) cholesterol, mg/dL |
| person_summary | hdl_level | varchar | low or normal (40 men, 50 women) |
| person_summary | ldl | decimal | LDL (bad) cholesterol, mg/dL (morning group only) |
| person_summary | ldl_level | varchar | optimal ... very_high (NCEP) |
| person_summary | triglycerides | decimal | Triglycerides (blood fats), mg/dL (morning group only) |
| person_summary | triglycerides_level | varchar | normal ... very_high (NCEP) |
| person_summary | egfr | decimal | Kidney filtering rate, mL/min/1.73m2 (CKD-EPI 2021 from creatinine, age, sex) |
| person_summary | egfr_level | varchar | normal, mildly_decreased, decreased or severely_decreased (KDIGO) |
| person_summary | urine_acr | decimal | Albumin in the urine, mg/g |
| person_summary | urine_acr_level | varchar | normal, moderately_increased or severely_increased (KDIGO) |
| person_summary | hemoglobin | decimal | Hemoglobin, g/dL |
| person_summary | hemoglobin_level | varchar | anemia or normal (WHO: 13 men, 12 women) |
| person_summary | kidney_disease | bit | 1 = a sign of kidney disease (eGFR below 60 or urine albumin 30+), 0 = none, empty = not enough tests |
| person_summary | metabolic_signs | tinyint | How many of the 5 metabolic syndrome signs were found (among the tests done) |
| person_summary | metabolic_syndrome | bit | 1 = 3 or more signs, 0 = cannot reach 3, empty = the missing tests could decide it |
| person_summary | told_diabetes | varchar | Did a doctor say diabetes? yes, no or unknown |
| person_summary | told_high_cholesterol | varchar | Did a doctor say high cholesterol? yes, no or unknown |
| person_summary | told_high_bp | varchar | Did a doctor say high blood pressure? yes, no or unknown |
| person_summary | told_kidney_disease | varchar | Did a doctor say weak or failing kidneys? yes, no or unknown |
| person_summary | hidden_high_sugar | bit | 1 = sugar in the diabetes range and no doctor ever said diabetes |
| person_summary | hidden_high_cholesterol | bit | 1 = high cholesterol and no doctor ever said so |
| person_summary | hidden_high_bp | bit | 1 = blood pressure stage 2 and no doctor ever said high blood pressure |
| person_summary | hidden_kidney_disease | bit | 1 = a sign of kidney disease and no doctor ever said weak or failing kidneys |
| person_summary | kcal_eaten | int | Calories eaten in the one recorded day |
| person_summary | protein_pct | decimal | Share of the calories from protein, % |
| person_summary | carbs_pct | decimal | Share of the calories from carbohydrate, % |
| person_summary | fat_pct | decimal | Share of the calories from fat, % |
| person_summary | sat_fat_pct | decimal | Share of the calories from saturated fat, % |
| person_summary | sat_fat_level | varchar | within (under 10 %) or above |
| person_summary | fiber_per_1000kcal | decimal | Grams of fiber for every 1,000 kcal |
| person_summary | fiber_level | varchar | low (under 14 g per 1,000 kcal) or enough |
| person_summary | sodium_mg | int | Sodium (salt) eaten, mg |
| person_summary | sodium_level | varchar | within (under 2,300 mg) or above |
| person_summary | sugar_g | decimal | Total sugars eaten, g |
| person_summary | kcal_need | int | Calories needed a day: Mifflin-St Jeor resting calories x activity factor from the steps |
| person_summary | kcal_target | int | Calorie target: the need, or 500 less when BMI is 25 or more |
| person_summary | died | bit | 1 = died by 31 Dec 2019, 0 = alive |
| person_summary | years_followed | decimal | Years from the exam to death or to the end of 2019 |

