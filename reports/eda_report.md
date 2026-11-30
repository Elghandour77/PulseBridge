# PulseBridge: Exploratory Data Analysis

_Before any model: what the data looks like and what it decides. Generated 2026-11-30 15:33._

## Summary

What the data looks like before any model: who has which data, the values, the outliers, the guideline levels, the targets, the relations, and the checks that decide how the models are built.

| adults 20-79 | in the model table | columns | outlying values kept | rarest target | fasting group |
|---|---|---|---|---|---|
| **5,417** | **3,088** | **65** | **3,106** | **4.7 %** | **44.4 %** |

## 1. Who has which data

![How many of the adults have each part. Orange: done only for the morning, fasting group.](../ml_outputs/eda_01_coverage.png)

_How many of the adults have each part. Orange: done only for the morning, fasting group._

| part | people | share |
|---|---:|---:|
| watch week (3+ full days) | 3,088 | 57 |
| HbA1c | 5,073 | 93.600 |
| total cholesterol and HDL | 5,026 | 92.800 |
| eGFR and urine albumin | 5,012 | 92.500 |
| blood pressure (both numbers) | 5,071 | 93.600 |
| BMI and waist | 5,009 | 92.500 |
| fasting sugar, triglycerides, LDL | 2,403 | 44.400 |
| one-day food record | 4,776 | 88.200 |
| death record to 2019 | 5,246 | 96.800 |

> **finding**: Most tests cover about 9 in 10 adults, but the fasting tests only 44.4 %: the metabolic syndrome, which needs them, is known for fewer people. The watch week covers 57.0 %, so the models learn from 3,088 adults.

## 2. What the values look like

![Histograms of the main numbers; the dashed lines are the guideline limits from gold.dim_level.](../ml_outputs/eda_02_distributions.png)

_Histograms of the main numbers; the dashed lines are the guideline limits from gold.dim_level._

| variable | people | median | q1 | q3 | min | max | missing_pct |
|---|---:|---:|---:|---:|---:|---:|---:|
| age | 5,417 | 47 | 33 | 61 | 20 | 79 | 0 |
| avg_steps | 3,088 | 9,513.500 | 6,835 | 12,550.800 | 0 | 34,740 | 43 |
| avg_sleep_hours | 3,088 | 7.400 | 6.700 | 8.300 | 1.700 | 12.100 | 43 |
| bmi | 5,203 | 27.900 | 24.100 | 32.700 | 14.100 | 82.900 | 4 |
| waist_cm | 5,009 | 97.500 | 87 | 108.800 | 55.500 | 177.900 | 7.500 |
| systolic_bp | 5,082 | 119.300 | 110.700 | 132 | 64.700 | 216.700 | 6.200 |
| diastolic_bp | 5,071 | 70.700 | 63.600 | 77.300 | 31.300 | 128 | 6.400 |
| sugar_hba1c | 5,073 | 5.500 | 5.200 | 5.800 | 3.500 | 17.500 | 6.400 |
| fasting_sugar | 2,403 | 99 | 92 | 108 | 51 | 421 | 55.600 |
| cholesterol | 5,026 | 187 | 161 | 214 | 69 | 813 | 7.200 |
| hdl | 5,026 | 50 | 41 | 61 | 10 | 173 | 7.200 |
| ldl | 2,347 | 109 | 87 | 134 | 14 | 375 | 56.700 |
| triglycerides | 2,386 | 95 | 65 | 144 | 14 | 4,233 | 56 |
| egfr | 5,012 | 98.300 | 82.400 | 111.600 | 2 | 148 | 7.500 |
| urine_acr | 5,159 | 7.100 | 4.800 | 13.200 | 0.200 | 9,000 | 4.800 |
| hemoglobin | 5,073 | 14 | 13.100 | 15 | 6.400 | 19.500 | 6.400 |
| kcal_eaten | 4,776 | 1,957 | 1,450 | 2,614 | 117 | 12,108 | 11.800 |
| sodium_mg | 4,776 | 3,192.500 | 2,284 | 4,404.500 | 29 | 21,399 | 11.800 |
| fiber_per_1000kcal | 4,776 | 7.400 | 5.200 | 10.400 | 0 | 62.900 | 11.800 |
| sat_fat_pct | 4,776 | 10.500 | 7.900 | 13.200 | 0 | 31 | 11.800 |

> **finding**: 30.5 % of the adults with a watch week walk below their step target, and 69.9 % are overweight or obese. Urine albumin is very skewed (median 7.1, max 9,000 mg/g), which is why its chart uses a log scale.

## 3. Outliers

_Values beyond 1.5 times the middle half (IQR rule)_

| variable | people | outliers | outliers_pct |
|---|---:|---:|---:|
| urine_acr | 5,159 | 673 | 13 |
| sugar_hba1c | 5,073 | 478 | 9.400 |
| fasting_sugar | 2,403 | 223 | 9.300 |
| triglycerides | 2,386 | 142 | 6 |
| fiber_per_1000kcal | 4,776 | 200 | 4.200 |
| sodium_mg | 4,776 | 164 | 3.400 |
| kcal_eaten | 4,776 | 163 | 3.400 |
| bmi | 5,203 | 169 | 3.200 |
| systolic_bp | 5,082 | 138 | 2.700 |
| diastolic_bp | 5,071 | 121 | 2.400 |
| hdl | 5,026 | 118 | 2.300 |
| avg_steps | 3,088 | 69 | 2.200 |
| hemoglobin | 5,073 | 96 | 1.900 |
| waist_cm | 5,009 | 94 | 1.900 |
| avg_sleep_hours | 3,088 | 57 | 1.800 |
| ldl | 2,347 | 34 | 1.400 |
| egfr | 5,012 | 72 | 1.400 |
| cholesterol | 5,026 | 57 | 1.100 |
| sat_fat_pct | 4,776 | 38 | 0.800 |
| age | 5,417 | 0 | 0 |

> **finding**: 3,106 values are outliers by the IQR rule, most in urine_acr (13.0 %). They are kept: every value passed its plausible range in Silver (0 rejected), and high values are real illness. Tree models are not disturbed by them; the others see standardized values.

## 4. Guideline levels

![Every check-up result in its guideline level: green fine, amber borderline, orange a problem, red serious.](../ml_outputs/eda_03_levels.png)

_Every check-up result in its guideline level: green fine, amber borderline, orange a problem, red serious._

> **finding**: The most common problem is Waist (56.4 % with a problem); the rarest is Kidney filtering rate (eGFR) (5.9 %).

## 5. The targets

| target | people | yes | yes_pct |
|---|---:|---:|---:|
| sugar in the diabetes range | 3,006 | 296 | 9.800 |
| high cholesterol | 2,981 | 342 | 11.500 |
| low HDL | 2,981 | 928 | 31.100 |
| blood pressure stage 2 | 3,015 | 470 | 15.600 |
| a sign of kidney disease | 2,988 | 447 | 15 |
| anemia | 3,006 | 301 | 10 |
| metabolic syndrome | 1,918 | 556 | 29 |
| died by 2019 | 3,082 | 145 | 4.700 |

> **finding**: Every target is unbalanced; the rarest is died by 2019 (4.7 % yes). A model that always says no would look accurate, so the models are judged with ROC-AUC and PR-AUC, not accuracy.

## 6. How the features relate

![Spearman correlation between the features and the targets (numbers shown from 0.3).](../ml_outputs/eda_04_correlation.png)

_Spearman correlation between the features and the targets (numbers shown from 0.3)._

_The 10 strongest feature-target pairs_

| pair | rho |
|---|---:|
| waist_cm ~ t_metabolic_syndrome | 0.560 |
| bmi ~ t_metabolic_syndrome | 0.520 |
| age ~ t_high_bp | 0.290 |
| bmi ~ t_low_hdl | 0.270 |
| waist_cm ~ t_low_hdl | 0.270 |
| age ~ t_kidney_disease | 0.250 |
| age ~ t_metabolic_syndrome | 0.240 |
| age ~ t_diabetes | 0.230 |
| waist_cm ~ t_diabetes | 0.220 |
| avg_steps ~ t_metabolic_syndrome | -0.200 |

> **finding**: Age and the body measures carry the strongest links to the targets. The strongest watch link is avg_steps ~ t_metabolic_syndrome (-0.20), and steps fall with age (-0.14): part of what the watch shows is age.

## 7. First look: the watch against the check-up

![Share with a problem below and at the step target (gold.vw_checkup_by_steps).](../ml_outputs/eda_05_steps_vs_checkup.png)

_Share with a problem below and at the step target (gold.vw_checkup_by_steps)._

| measure_name | problem_pct_below_target | problem_pct_at_target | gap |
|---|---:|---:|---:|
| Body mass index (BMI) | 48.900 | 32.200 | 16.700 |
| Waist | 68 | 51.600 | 16.400 |
| HDL (good) cholesterol | 40 | 27.200 | 12.800 |
| Kidney filtering rate (eGFR) | 9.600 | 3.700 | 5.900 |
| Albumin in the urine (ACR) | 14.800 | 9.200 | 5.600 |
| Hemoglobin | 13.700 | 8.400 | 5.300 |
| Blood sugar (HbA1c) | 12.600 | 8.700 | 3.900 |
| Fasting blood sugar | 10.800 | 9.900 | 0.900 |
| Blood pressure, top number | 29.700 | 29 | 0.700 |
| Triglycerides (blood fats) | 11.800 | 11.300 | 0.500 |
| Total cholesterol | 11.600 | 11.400 | 0.200 |
| LDL (bad) cholesterol | 9.300 | 9.700 | -0.400 |
| Blood pressure, bottom number | 16 | 17.700 | -1.700 |

> **attention**: The biggest gap is in Body mass index (BMI) (+16.7 points); there is almost none in Fasting blood sugar, Blood pressure, top number, Triglycerides (blood fats), Total cholesterol, LDL (bad) cholesterol. The two groups have about the same age (47.1 against 47.9 years, because the step target is lower from 60), but people below the target are heavier (median BMI 29.8 against 27.2). So a gap may come from weight rather than walking: a hint, not a proof. The models, which know age and body in every step, decide.

## 8. Hidden problems

![The result is high and no doctor ever said so, by age group.](../ml_outputs/eda_06_hidden_by_age.png)

_The result is high and no doctor ever said so, by age group._

> **finding**: A sign of kidney disease is the most hidden problem: 684 of 4,997 tested (13.7 %), 25.3 % at 60-79. Hidden diabetes-range sugar: 134 (2.6 %).

## 9. The week and the food

![Three week-shape features made from the watch days: day-to-day spread, weekend/weekday, the quietest day.](../ml_outputs/eda_07_week_features.png)

_Three week-shape features made from the watch days: day-to-day spread, weekend/weekday, the quietest day._

![Calories eaten in one day against calories needed (Mifflin-St Jeor x steps).](../ml_outputs/eda_08_kcal.png)

_Calories eaten in one day against calories needed (Mifflin-St Jeor x steps)._

| age_group | people | avg_kcal_eaten | avg_kcal_need | too_much_salt_pct | low_fiber_pct | too_much_sat_fat_pct |
|---|---:|---:|---:|---:|---:|---:|
| 20-39 | 1,746 | 2,323 | 2,551 | 78.900 | 92.200 | 57.400 |
| 40-59 | 1,734 | 2,165 | 2,407 | 74.900 | 86.900 | 55.100 |
| 60-79 | 1,296 | 1,862 | 2,071 | 68.400 | 85.600 | 55.200 |
| all ages | 4,776 | 2,141 | 2,364 | 74.600 | 88.500 | 56 |

> **finding**: NHANES adults walk least on Sunday; the median weekend/weekday ratio is 0.96. In one recorded day, 74.6 % ate too much salt, 88.5 % too little fiber and 56.0 % too much saturated fat.

## 10. What the EDA changed in the models

_Leakage check: which features each model may see_

| feature_group | check_up_targets | death |
|---|---|---|
| age, sex | yes | yes |
| body: BMI, waist | yes | yes |
| watch: steps, sleep, week shape | yes | yes |
| food: one day | yes | no |
| check-up results | no (they are the targets) | yes |
| what a doctor told | never | never |

- Unbalanced targets (5): score with ROC-AUC and PR-AUC, not accuracy.
- Missing parts (1): a missing value gets the median and a 'was missing' flag, learned inside each fold.
- Outliers (3): kept; trees are robust, the linear models and the neural network see standardized values.
- Age and weight behind the watch (6, 7): both are in the ladder before the watch, so the watch is judged on what it adds beyond them.
- Waist is one of the 5 metabolic syndrome signs: the body step helps that target partly by definition.

The code behind every figure and number is in 7_ml/eda.ipynb (and its HTML copy), section by section with the same numbers.

