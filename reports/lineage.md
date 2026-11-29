# PulseBridge: Data Lineage

_Does your watch show what is in your blood? Generated 2026-11-29 22:35._

## From every file to Gold

Each original file becomes one CSV, one Bronze table, then lands in a Silver table and a Gold table. Nothing reaches Gold any other way.

| source | original_file | landing_file | bronze_table | silver_table | gold_table |
|---|---|---|---|---|---|
| CDC | cdc/DEMO_H.XPT | cdc_people.csv | bronze.cdc_people | silver.person | gold.dim_person |
| CDC | cdc/GHB_H.XPT | cdc_sugar_test.csv | bronze.cdc_sugar_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/GLU_H.XPT | cdc_fasting_sugar_test.csv | bronze.cdc_fasting_sugar_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/TCHOL_H.XPT | cdc_cholesterol_test.csv | bronze.cdc_cholesterol_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/HDL_H.XPT | cdc_hdl_test.csv | bronze.cdc_hdl_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/TRIGLY_H.XPT | cdc_triglyceride_test.csv | bronze.cdc_triglyceride_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/BIOPRO_H.XPT | cdc_kidney_blood_test.csv | bronze.cdc_kidney_blood_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/ALB_CR_H.XPT | cdc_kidney_urine_test.csv | bronze.cdc_kidney_urine_test | silver.checkup | gold.fact_checkup |
| CDC | cdc/CBC_H.XPT | cdc_blood_count.csv | bronze.cdc_blood_count | silver.checkup | gold.fact_checkup |
| CDC | cdc/BMX_H.XPT | cdc_body.csv | bronze.cdc_body | silver.checkup | gold.fact_checkup |
| CDC | cdc/BPX_H.XPT | cdc_blood_pressure.csv | bronze.cdc_blood_pressure | silver.checkup | gold.fact_checkup |
| CDC | cdc/DIQ_H.XPT | cdc_diabetes_question.csv | bronze.cdc_diabetes_question | silver.person | gold.dim_person |
| CDC | cdc/BPQ_H.XPT | cdc_bp_cholesterol_questions.csv | bronze.cdc_bp_cholesterol_questions | silver.person | gold.dim_person |
| CDC | cdc/KIQ_U_H.XPT | cdc_kidney_question.csv | bronze.cdc_kidney_question | silver.person | gold.dim_person |
| CDC | cdc/DR1TOT_H.XPT | cdc_food_day.csv | bronze.cdc_food_day | silver.food_day | gold.fact_food_day |
| CDC | cdc/PAXDAY_H.XPT | cdc_watch_days.csv | bronze.cdc_watch_days | silver.watch_day | gold.fact_watch_day |
| PHYSIONET | nhanes_steps_2011_2014/csv/nhanes_1440_scsslsteps.csv.xz | physionet_daily_steps.csv | bronze.physionet_daily_steps | silver.watch_day | gold.fact_watch_day |
| NCHS | mortality/NHANES_2013_2014_MORT_2019_PUBLIC.dat | nchs_deaths.csv | bronze.nchs_deaths | silver.outcome | gold.fact_outcome |
| FITBIT | fitbit/mturkfitbit_export_3.12.16-4.11.16.zip (+1) | fitbit_daily_steps.csv | bronze.fitbit_daily_steps | silver.person, silver.watch_day | gold.dim_person, gold.fact_watch_day |
| FITBIT | fitbit/mturkfitbit_export_3.12.16-4.11.16.zip (+1) | fitbit_sleep.csv | bronze.fitbit_sleep | silver.watch_day | gold.fact_watch_day |
| GUIDELINES | warehouse/1_extract/guidelines.csv | guidelines.csv | bronze.guidelines | silver.guideline | gold.dim_level |

## Where every column of the flat table comes from

gold.person_summary is the flattened Gold dataset (one row per person). For each column: the rules that made it (meta.cleaning_rule), the Silver data, the Bronze column and the original file.

| gold_column | rules | from_silver | from_bronze | original_file |
|---|---|---|---|---|
| person_id, dataset | P1 | silver.person.person_id | cdc_people.SEQN, fitbit_daily_steps.Id | DEMO_H, Fitbit zip |
| age, age_group | P2 | silver.person.age | cdc_people.RIDAGEYR | DEMO_H |
| sex | P3 | silver.person.sex | cdc_people.RIAGENDR | DEMO_H |
| full_days, avg_steps, steps_level | W1, W2, A1, L1 | silver.watch_day.steps, full_day | physionet_daily_steps.steps; cdc_watch_days.PAXWWMD, PAXSWMD, PAXQFD | PhysioNet csv.xz, PAXDAY_H |
| avg_sleep_hours, sleep_level | W6, A1, L1 | silver.watch_day.sleep_hours | cdc_watch_days.PAXSWMD | PAXDAY_H |
| activity_level | L1 (activity) | gold avg_steps |  |  |
| bmi, bmi_level | C1, C2, L1 | silver.checkup (bmi) | cdc_body.BMXBMI | BMX_H |
| cholesterol, cholesterol_level | C1, C2, L1 | silver.checkup (cholesterol) | cdc_cholesterol_test.LBXTC | TCHOL_H |
| (used for egfr) | C1, C2, L1 | silver.checkup (creatinine) | cdc_kidney_blood_test.LBXSCR | BIOPRO_H |
| diastolic_bp, bp_level | C1, C2, C3, L1 | silver.checkup (diastolic_bp) | cdc_blood_pressure.BPXDI1-4 (average without zeros, rule C3) | BPX_H |
| egfr, egfr_level | C1, C2, C4, L1 | silver.checkup (egfr) | creatinine, age and sex (CKD-EPI 2021 equation, rule C4) | BIOPRO_H |
| fasting_sugar, fasting_sugar_level | C1, C2, L1 | silver.checkup (fasting_sugar) | cdc_fasting_sugar_test.LBXGLU | GLU_H |
| hdl, hdl_level | C1, C2, L1 | silver.checkup (hdl) | cdc_hdl_test.LBDHDD | HDL_H |
| height_cm | C1, C2, L1 | silver.checkup (height) | cdc_body.BMXHT | BMX_H |
| hemoglobin, hemoglobin_level | C1, C2, L1 | silver.checkup (hemoglobin) | cdc_blood_count.LBXHGB | CBC_H |
| ldl, ldl_level | C1, C2, L1 | silver.checkup (ldl) | cdc_triglyceride_test.LBDLDL | TRIGLY_H |
| sugar_hba1c, sugar_level | C1, C2, L1 | silver.checkup (sugar_hba1c) | cdc_sugar_test.LBXGH | GHB_H |
| systolic_bp, bp_level | C1, C2, C3, L1 | silver.checkup (systolic_bp) | cdc_blood_pressure.BPXSY1-4 (average, rule C3) | BPX_H |
| triglycerides, triglycerides_level | C1, C2, L1 | silver.checkup (triglycerides) | cdc_triglyceride_test.LBXTR | TRIGLY_H |
| urine_acr, urine_acr_level | C1, C2, L1 | silver.checkup (urine_acr) | cdc_kidney_urine_test.URDACT | ALB_CR_H |
| waist_cm, waist_level | C1, C2, L1 | silver.checkup (waist) | cdc_body.BMXWAIST | BMX_H |
| weight_kg | C1, C2, L1 | silver.checkup (weight) | cdc_body.BMXWT | BMX_H |
| bp_level | L2 | systolic_bp, diastolic_bp | cdc_blood_pressure.BPXSY1-4, BPXDI1-4 | BPX_H |
| kidney_disease | K2 | egfr, urine_acr | cdc_kidney_blood_test.LBXSCR, cdc_kidney_urine_test.URDACT | BIOPRO_H, ALB_CR_H |
| metabolic_signs, metabolic_syndrome | M1 | waist, triglycerides, hdl, blood pressure, fasting_sugar | 5 CDC columns | BMX_H, TRIGLY_H, HDL_H, BPX_H, GLU_H |
| told_diabetes | P4 | silver.person.told_diabetes | cdc_diabetes_question.DIQ010 | DIQ_H |
| told_high_cholesterol, told_high_bp | P5 | silver.person | cdc_bp_cholesterol_questions.BPQ080, BPQ020 | BPQ_H |
| told_kidney_disease | P6 | silver.person.told_kidney_disease | cdc_kidney_question.KIQ022 | KIQ_U_H |
| hidden_high_sugar, hidden_high_cholesterol, hidden_high_bp, hidden_kidney_disease | H1-H4 | the levels above and the told_ answers |  |  |
| kcal_eaten, protein_pct, carbs_pct, fat_pct, sat_fat_pct, fiber_per_1000kcal, sodium_mg, sugar_g (+ levels) | F1, F2, D1, L1 | silver.food_day | cdc_food_day.DR1TKCAL, DR1TPROT, DR1TCARB, DR1TSUGR, DR1TFIBE, DR1TTFAT, DR1TSFAT, DR1TSODI | DR1TOT_H |
| kcal_need | E1 | weight, height, age, sex, avg_steps |  |  |
| kcal_target | E2 | kcal_need, bmi |  |  |
| died, years_followed | O1, O2 | silver.outcome | nchs_deaths.ELIGSTAT, MORTSTAT, PERMTH_EXM | NHANES_2013_2014_MORT_2019_PUBLIC.dat |

## The rules named above

| rule_id | layer | table_name | rule_text |
|---|---|---|---|
| B1 | BRONZE | all | Every file is loaded exactly as it is, as text; its row count must equal the extract manifest |
| A1 | GOLD | person_summary | Average steps and sleep use full days only, and only for people with at least 3 full days |
| D1 | GOLD | person_summary | Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000 |
| E1 | GOLD | person_summary | kcal_need = resting calories (Mifflin-St Jeor 1990: 10 x kg + 6.25 x cm - 5 x age, +5 men, -161 women) x the activity factor of the average steps |
| E2 | GOLD | person_summary | kcal_target = kcal_need + the calorie change of the BMI level (0, or -500 kcal when BMI is 25 or more) |
| H1 | GOLD | person_summary | hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no |
| H2 | GOLD | person_summary | hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no |
| H3 | GOLD | person_summary | hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no |
| H4 | GOLD | person_summary | hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no |
| K2 | GOLD | person_summary | kidney_disease = 1 when eGFR is below 60 or urine albumin is 30 mg/g or more (KDIGO); 0 when both are measured and normal; else unknown |
| L1 | GOLD | level | A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person's sex and age (when it names one) |
| L2 | GOLD | person_summary | bp_level = the worse of the two blood pressure numbers (normal, elevated, stage_1, stage_2); needs both numbers |
| M1 | GOLD | person_summary | metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it |
| C1 | SILVER | checkup | A blank result means the person was not tested or measured: no row |
| C2 | SILVER | checkup | A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected |
| C3 | SILVER | checkup | Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used |
| C4 | SILVER | checkup | egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal |
| F1 | SILVER | food_day | Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded |
| F2 | SILVER | food_day | Calories and nutrients must be numbers, calories above 0, else the row is rejected |
| K1 | SILVER | all | A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study |
| O1 | SILVER | outcome | Only people linked to the death records (ELIGSTAT = 1) get a row |
| O2 | SILVER | outcome | died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected |
| P1 | SILVER | person | person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366 |
| P2 | SILVER | person | The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded |
| P3 | SILVER | person | sex: 1 = male, 2 = female (CDC codes) |
| P4 | SILVER | person | told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don't know) or blank = unknown |
| P5 | SILVER | person | told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown |
| P6 | SILVER | person | told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown |
| W1 | SILVER | watch_day | NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear |
| W2 | SILVER | watch_day | NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags |
| W3 | SILVER | watch_day | Fitbit: a day with 0 steps means the watch was not worn (full_day = 0) |
| W4 | SILVER | watch_day | Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day) |
| W5 | SILVER | watch_day | Fitbit sleep: identical rows are kept once |
| W6 | SILVER | watch_day | sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal |

