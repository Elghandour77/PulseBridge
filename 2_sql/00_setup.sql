-- PulseBridge, setup: the database, 5 schemas, the audit tables and the metadata (sources, files, rules).
--   bronze = the files as they arrived (text)      silver = clean and typed      gold = the star schema
--   audit  = what every run did                    meta   = the lists that drive the code (sources, files, rules)
-- Re-runnable. The database is never dropped here (run_all.bat fresh drops it first).
IF DB_ID(N'pulsebridge') IS NULL CREATE DATABASE pulsebridge;
GO
ALTER DATABASE pulsebridge SET RECOVERY SIMPLE;   -- reloaded in full: no log backups needed
ALTER DATABASE pulsebridge SET AUTO_CLOSE OFF;    -- Express turns it on: the database would close between steps
GO
USE pulsebridge;
GO
IF SCHEMA_ID(N'bronze') IS NULL EXEC (N'CREATE SCHEMA bronze');
IF SCHEMA_ID(N'silver') IS NULL EXEC (N'CREATE SCHEMA silver');
IF SCHEMA_ID(N'gold')   IS NULL EXEC (N'CREATE SCHEMA gold');
IF SCHEMA_ID(N'audit')  IS NULL EXEC (N'CREATE SCHEMA audit');
IF SCHEMA_ID(N'meta')   IS NULL EXEC (N'CREATE SCHEMA meta');
GO

------------------------------------------------------------------------------------------------ audit (kept across runs)
IF OBJECT_ID(N'audit.load_log') IS NULL
CREATE TABLE audit.load_log (            -- one row per table per run
    load_id     INT IDENTITY(1,1) PRIMARY KEY,
    batch_id    UNIQUEIDENTIFIER NOT NULL,
    layer       VARCHAR(6)       NOT NULL,           -- BRONZE, SILVER, GOLD
    table_name  VARCHAR(60)      NOT NULL,
    rows_loaded INT              NULL,
    status      VARCHAR(10)      NOT NULL,           -- SUCCESS, FAILED
    message     NVARCHAR(400)    NULL,
    started_at  DATETIME2(0)     NOT NULL,
    ended_at    DATETIME2(0)     NOT NULL );
IF OBJECT_ID(N'audit.event_log') IS NULL
CREATE TABLE audit.event_log (           -- one row per step that touched data
    event_id    INT IDENTITY(1,1) PRIMARY KEY,
    batch_id    UNIQUEIDENTIFIER NOT NULL,
    layer       VARCHAR(6)       NOT NULL,
    step_no     INT              NOT NULL,
    table_name  VARCHAR(60)      NOT NULL,
    action      VARCHAR(20)      NOT NULL,           -- EMPTY, LOAD, CHECK, CLEAN, REJECT, DEDUP, SCOPE, ROLLBACK
    rule_id     VARCHAR(4)       NULL,
    rows_count  INT              NULL,
    detail      NVARCHAR(300)    NULL,
    status      VARCHAR(12)      NOT NULL,           -- SUCCESS, ROLLED_BACK, FAILED
    logged_at   DATETIME2(0)     NOT NULL DEFAULT SYSDATETIME() );
IF OBJECT_ID(N'audit.extract_manifest') IS NULL
CREATE TABLE audit.extract_manifest (    -- written by the extract step: what each landing file should contain
    landing_file    VARCHAR(40)  NOT NULL PRIMARY KEY,
    source          VARCHAR(80)  NOT NULL,
    original_file   VARCHAR(200) NOT NULL,
    original_sha256 VARCHAR(200) NOT NULL,
    landing_sha256  VARCHAR(64)  NOT NULL,
    row_count       INT          NOT NULL,
    column_count    INT          NOT NULL );
IF OBJECT_ID(N'audit.cdc_published') IS NULL
CREATE TABLE audit.cdc_published (       -- the counts CDC prints in its codebooks for our columns
    cdc_file        VARCHAR(10)  NOT NULL,
    variable        VARCHAR(10)  NOT NULL,
    code            VARCHAR(20)  NOT NULL,
    description     VARCHAR(60)  NOT NULL,
    published_count INT          NOT NULL );
IF OBJECT_ID(N'audit.publisher_check') IS NULL
CREATE TABLE audit.publisher_check (
    batch_id        UNIQUEIDENTIFIER NOT NULL,
    cdc_file        VARCHAR(10)  NOT NULL,
    variable        VARCHAR(10)  NOT NULL,
    code            VARCHAR(20)  NOT NULL,
    description     VARCHAR(60)  NOT NULL,
    published_count INT          NOT NULL,
    bronze_count    INT          NOT NULL,
    matched         BIT          NOT NULL );
IF OBJECT_ID(N'audit.quality_gate') IS NULL
CREATE TABLE audit.quality_gate (
    gate_row    INT IDENTITY(1,1) PRIMARY KEY,
    batch_id    UNIQUEIDENTIFIER NOT NULL,
    layer       VARCHAR(6)       NOT NULL,
    gate_id     VARCHAR(4)       NOT NULL,
    check_text  NVARCHAR(200)    NOT NULL,
    expected    VARCHAR(40)      NOT NULL,
    actual      VARCHAR(40)      NOT NULL,
    passed      BIT              NOT NULL,
    checked_at  DATETIME2(0)     NOT NULL DEFAULT SYSDATETIME() );
GO

------------------------------------------------------------------------------------------------ meta (rebuilt every run)
DROP TABLE IF EXISTS meta.landing_file, meta.measure, meta.source, meta.cleaning_rule;
CREATE TABLE meta.source (               -- the 5 sources of the project
    source_id   VARCHAR(10)   NOT NULL PRIMARY KEY,
    source_name VARCHAR(80)   NOT NULL,
    publisher   VARCHAR(120)  NOT NULL,
    link        VARCHAR(120)  NOT NULL,
    license     VARCHAR(80)   NOT NULL,
    what_we_use NVARCHAR(300) NOT NULL );
CREATE TABLE meta.landing_file (         -- the 21 files the Bronze load reads, in load order
    load_order   TINYINT       NOT NULL PRIMARY KEY,
    landing_file VARCHAR(40)   NOT NULL UNIQUE,
    bronze_table VARCHAR(60)   NOT NULL UNIQUE,
    source_id    VARCHAR(10)   NOT NULL REFERENCES meta.source (source_id),
    cdc_file     VARCHAR(10)   NULL,                   -- the CDC file it comes from (for the codebook check)
    contents     NVARCHAR(200) NOT NULL );
CREATE TABLE meta.measure (              -- everything PulseBridge measures or calculates, one row each
    measure        VARCHAR(20)   NOT NULL PRIMARY KEY,
    measure_name   VARCHAR(50)   NOT NULL,
    unit           VARCHAR(16)   NOT NULL,
    measured_by    VARCHAR(12)   NOT NULL,           -- blood test, urine test, exam, watch, food record, calculated
    in_checkup     BIT           NOT NULL,           -- 1 = a row of silver.checkup (one value per person)
    plausible_low  DECIMAL(9,2)  NULL,               -- rule C2: a value outside low..high is rejected
    plausible_high DECIMAL(9,2)  NULL,
    comes_from     VARCHAR(120)  NOT NULL );
CREATE TABLE meta.cleaning_rule (                 -- every cleaning rule in plain words; the code cites the rule_id
    rule_id     VARCHAR(4)    NOT NULL PRIMARY KEY,
    layer       VARCHAR(6)    NOT NULL,
    table_name  VARCHAR(40)   NOT NULL,
    rule_text   NVARCHAR(400) NOT NULL,
    action      VARCHAR(12)   NOT NULL );      -- KEEP, CLEAN, REJECT, DEDUP, SCOPE, DERIVE
GO
INSERT meta.source VALUES
('CDC',       'NHANES 2013-2014', 'CDC, National Center for Health Statistics',
 'https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013', 'US government public data',
 N'Age and sex; the check-up: 9 blood and urine tests, weight, height, waist, blood pressure; 4 doctor-told questions; one day of food (24-hour record); watch wear and sleep minutes per day'),
('PHYSIONET', 'Minute-level step counts for NHANES 2011-2014, v1.0.2', 'PhysioNet (Koffman, Crainiceanu, Muschelli)',
 'https://physionet.org/content/minute-level-step-count-nhanes/1.0.2/', 'Open access, cite DOI 10.13026/d7sw-f662',
 N'Steps per minute from the same wrist watch, added into steps per day'),
('NCHS',      'NCHS Linked Mortality File, 2019 public-use', 'CDC, National Center for Health Statistics',
 'https://www.cdc.gov/nchs/data-linkage/mortality-public.htm', 'US government public-use data',
 N'Whether each NHANES person was alive or had died by 31 Dec 2019, and the months followed'),
('FITBIT',    'Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016', 'Furberg, Brinton, Keating, Ortiz (RTI International)',
 'https://zenodo.org/records/53894', 'CC BY 4.0',
 N'Daily steps and sleep of 35 real Fitbit users'),
('GUIDELINES','Health and diet guidelines', 'ADA, NCEP, AHA/NHLBI, KDIGO, WHO, ACC/AHA, Paluch 2022, AASM, Dietary Guidelines, NHLBI',
 'https://diabetesjournals.org/care/issue/47/Supplement_1', 'Each row cites its source',
 N'What counts as normal for every test, steps and sleep; activity levels for calories; diet limits (salt, fiber, saturated fat)');
INSERT meta.landing_file VALUES
( 1, 'cdc_people.csv',                   'bronze.cdc_people',                   'CDC', 'DEMO_H',   N'One row per NHANES person: id, sex, age'),
( 2, 'cdc_sugar_test.csv',               'bronze.cdc_sugar_test',               'CDC', 'GHB_H',    N'HbA1c blood sugar test (%), one row per person'),
( 3, 'cdc_fasting_sugar_test.csv',       'bronze.cdc_fasting_sugar_test',       'CDC', 'GLU_H',    N'Fasting blood sugar (mg/dL): people examined in the morning after fasting'),
( 4, 'cdc_cholesterol_test.csv',         'bronze.cdc_cholesterol_test',         'CDC', 'TCHOL_H',  N'Total cholesterol blood test (mg/dL)'),
( 5, 'cdc_hdl_test.csv',                 'bronze.cdc_hdl_test',                 'CDC', 'HDL_H',    N'HDL (good) cholesterol (mg/dL)'),
( 6, 'cdc_triglyceride_test.csv',        'bronze.cdc_triglyceride_test',        'CDC', 'TRIGLY_H', N'Triglycerides and LDL (bad) cholesterol (mg/dL): morning, fasting people'),
( 7, 'cdc_kidney_blood_test.csv',        'bronze.cdc_kidney_blood_test',        'CDC', 'BIOPRO_H', N'Creatinine in the blood (mg/dL), used for the kidney filtering rate'),
( 8, 'cdc_kidney_urine_test.csv',        'bronze.cdc_kidney_urine_test',        'CDC', 'ALB_CR_H', N'Albumin (protein) in the urine, as albumin/creatinine ratio (mg/g)'),
( 9, 'cdc_blood_count.csv',              'bronze.cdc_blood_count',              'CDC', 'CBC_H',    N'Hemoglobin (g/dL) from the complete blood count'),
(10, 'cdc_body.csv',                     'bronze.cdc_body',                     'CDC', 'BMX_H',    N'Weight (kg), height (cm), BMI, waist (cm)'),
(11, 'cdc_blood_pressure.csv',           'bronze.cdc_blood_pressure',           'CDC', 'BPX_H',    N'Up to 4 blood pressure readings (top and bottom number, mm Hg)'),
(12, 'cdc_diabetes_question.csv',        'bronze.cdc_diabetes_question',        'CDC', 'DIQ_H',    N'Has a doctor ever told you that you have diabetes?'),
(13, 'cdc_bp_cholesterol_questions.csv', 'bronze.cdc_bp_cholesterol_questions', 'CDC', 'BPQ_H',    N'Has a doctor ever told you that you have high blood pressure? ... high cholesterol?'),
(14, 'cdc_kidney_question.csv',          'bronze.cdc_kidney_question',          'CDC', 'KIQ_U_H',  N'Has a doctor ever told you that you have weak or failing kidneys?'),
(15, 'cdc_food_day.csv',                 'bronze.cdc_food_day',                 'CDC', 'DR1TOT_H', N'Everything eaten in one day (24-hour record): calories and 8 nutrients'),
(16, 'cdc_watch_days.csv',               'bronze.cdc_watch_days',               'CDC', 'PAXDAY_H', N'One row per person and day of wear: minutes worn awake, minutes of sleep, quality flags'),
(17, 'physionet_daily_steps.csv',        'bronze.physionet_daily_steps',        'PHYSIONET', NULL, N'One row per person and day of wear: steps that day'),
(18, 'nchs_deaths.csv',                  'bronze.nchs_deaths',                  'NCHS',      NULL, N'One row per NHANES person: linked to the death records or not, died or not, months followed'),
(19, 'fitbit_daily_steps.csv',           'bronze.fitbit_daily_steps',           'FITBIT',    NULL, N'One row per Fitbit user and date: steps'),
(20, 'fitbit_sleep.csv',                 'bronze.fitbit_sleep',                 'FITBIT',    NULL, N'One row per Fitbit user and night: minutes asleep'),
(21, 'guidelines.csv',                   'bronze.guidelines',                   'GUIDELINES', NULL, N'Guideline levels for every test, steps, sleep, activity and diet, with the source of each');
INSERT meta.measure VALUES
('sugar_hba1c',        'Blood sugar (HbA1c)',                    '%',               'blood test',  1,   2,    20,    'bronze.cdc_sugar_test.LBXGH'),
('fasting_sugar',      'Fasting blood sugar',                    'mg/dL',           'blood test',  1,  20,  1000,    'bronze.cdc_fasting_sugar_test.LBXGLU'),
('cholesterol',        'Total cholesterol',                      'mg/dL',           'blood test',  1,  20,  1500,    'bronze.cdc_cholesterol_test.LBXTC'),
('hdl',                'HDL (good) cholesterol',                 'mg/dL',           'blood test',  1,   5,   300,    'bronze.cdc_hdl_test.LBDHDD'),
('ldl',                'LDL (bad) cholesterol',                  'mg/dL',           'blood test',  1,   5,   600,    'bronze.cdc_triglyceride_test.LBDLDL'),
('triglycerides',      'Triglycerides (blood fats)',             'mg/dL',           'blood test',  1,   5,  6000,    'bronze.cdc_triglyceride_test.LBXTR'),
('creatinine',         'Creatinine (kidney waste in the blood)', 'mg/dL',           'blood test',  1, 0.1,    25,    'bronze.cdc_kidney_blood_test.LBXSCR'),
('egfr',               'Kidney filtering rate (eGFR)',           'mL/min/1.73m2',   'calculated',  1,   1,   250,    'creatinine, age and sex (CKD-EPI 2021 equation, rule C4)'),
('urine_acr',          'Albumin in the urine (ACR)',             'mg/g',            'urine test',  1, 0.1, 30000,    'bronze.cdc_kidney_urine_test.URDACT'),
('hemoglobin',         'Hemoglobin',                             'g/dL',            'blood test',  1,   3,    25,    'bronze.cdc_blood_count.LBXHGB'),
('weight',             'Weight',                                 'kg',              'exam',        1,  20,   300,    'bronze.cdc_body.BMXWT'),
('height',             'Height',                                 'cm',              'exam',        1, 100,   230,    'bronze.cdc_body.BMXHT'),
('bmi',                'Body mass index (BMI)',                  'kg/m2',           'exam',        1,  10,   100,    'bronze.cdc_body.BMXBMI'),
('waist',              'Waist',                                  'cm',              'exam',        1,  40,   200,    'bronze.cdc_body.BMXWAIST'),
('systolic_bp',        'Blood pressure, top number',             'mm Hg',           'exam',        1,  50,   300,    'bronze.cdc_blood_pressure.BPXSY1-4 (average, rule C3)'),
('diastolic_bp',       'Blood pressure, bottom number',          'mm Hg',           'exam',        1,   1,   200,    'bronze.cdc_blood_pressure.BPXDI1-4 (average without zeros, rule C3)'),
('steps',              'Daily steps',                            'steps per day',   'watch',       0, NULL, NULL,    'bronze.physionet_daily_steps.steps, bronze.fitbit_daily_steps.TotalSteps'),
('sleep_hours',        'Sleep',                                  'hours',           'watch',       0, NULL, NULL,    'bronze.cdc_watch_days.PAXSWMD, bronze.fitbit_sleep.TotalMinutesAsleep'),
('activity',           'Activity level (from steps)',            'steps per day',   'calculated',  0, NULL, NULL,    'average steps (rule E1)'),
('calorie_target',     'Calorie plan (from BMI)',                'kg/m2',           'calculated',  0, NULL, NULL,    'BMI (rule E2)'),
('sodium',             'Sodium (salt)',                          'mg per day',      'food record', 0, NULL, NULL,    'bronze.cdc_food_day.DR1TSODI'),
('fiber_per_1000kcal', 'Fiber for every 1,000 kcal',             'g per 1000 kcal', 'food record', 0, NULL, NULL,    'bronze.cdc_food_day.DR1TFIBE / DR1TKCAL (rule D1)'),
('sat_fat_pct',        'Saturated fat, share of calories',       '% of kcal',       'food record', 0, NULL, NULL,    'bronze.cdc_food_day.DR1TSFAT x 9 / DR1TKCAL (rule D1)');
INSERT meta.cleaning_rule VALUES
('B1', 'BRONZE', 'all',             N'Every file is loaded exactly as it is, as text; its row count must equal the extract manifest', 'KEEP'),
('P1', 'SILVER', 'person',          N'person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366', 'CLEAN'),
('P2', 'SILVER', 'person',          N'The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded', 'SCOPE'),
('P3', 'SILVER', 'person',          N'sex: 1 = male, 2 = female (CDC codes)', 'CLEAN'),
('P4', 'SILVER', 'person',          N'told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don''t know) or blank = unknown', 'CLEAN'),
('P5', 'SILVER', 'person',          N'told_high_cholesterol (BPQ080) and told_high_bp (BPQ020): 1 = yes, 2 = no; 7, 9 or blank = unknown', 'CLEAN'),
('P6', 'SILVER', 'person',          N'told_kidney_disease (KIQ022, weak or failing kidneys): 1 = yes, 2 = no; 7, 9 or blank = unknown', 'CLEAN'),
('C1', 'SILVER', 'checkup',         N'A blank result means the person was not tested or measured: no row', 'CLEAN'),
('C2', 'SILVER', 'checkup',         N'A result must be a number inside the wide plausible range of its measure (meta.measure), else the row is rejected', 'REJECT'),
('C3', 'SILVER', 'checkup',         N'Blood pressure = the average of the readings taken (up to 4, one decimal); a bottom number of 0 means it could not be heard and is not used', 'DERIVE'),
('C4', 'SILVER', 'checkup',         N'egfr (kidney filtering) = CKD-EPI 2021 equation from creatinine, age and sex (Inker LA et al. N Engl J Med 2021;385:1737-1749), one decimal', 'DERIVE'),
('F1', 'SILVER', 'food_day',        N'Only food records CDC marks reliable (DR1DRSTZ = 1) are loaded; not reliable (2), breast milk (4) and not done (5) are counted, not loaded', 'SCOPE'),
('F2', 'SILVER', 'food_day',        N'Calories and nutrients must be numbers, calories above 0, else the row is rejected', 'REJECT'),
('W1', 'SILVER', 'watch_day',       N'NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear', 'CLEAN'),
('W2', 'SILVER', 'watch_day',       N'NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags', 'DERIVE'),
('W3', 'SILVER', 'watch_day',       N'Fitbit: a day with 0 steps means the watch was not worn (full_day = 0)', 'DERIVE'),
('W4', 'SILVER', 'watch_day',       N'Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day)', 'DEDUP'),
('W5', 'SILVER', 'watch_day',       N'Fitbit sleep: identical rows are kept once', 'DEDUP'),
('W6', 'SILVER', 'watch_day',       N'sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal', 'CLEAN'),
('O1', 'SILVER', 'outcome',         N'Only people linked to the death records (ELIGSTAT = 1) get a row', 'SCOPE'),
('O2', 'SILVER', 'outcome',         N'died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected', 'REJECT'),
('K1', 'SILVER', 'all',             N'A test, a food record, a watch day or an outcome belongs to a person of the study, else it is counted as out of study', 'SCOPE'),
('L1', 'GOLD',   'level',           N'A value is in a guideline level when it is at least the low limit and below the high limit, and the level is for the person''s sex and age (when it names one)', 'DERIVE'),
('L2', 'GOLD',   'person_summary',  N'bp_level = the worse of the two blood pressure numbers (normal, elevated, stage_1, stage_2); needs both numbers', 'DERIVE'),
('K2', 'GOLD',   'person_summary',  N'kidney_disease = 1 when eGFR is below 60 or urine albumin is 30 mg/g or more (KDIGO); 0 when both are measured and normal; else unknown', 'DERIVE'),
('M1', 'GOLD',   'person_summary',  N'metabolic_syndrome = 3 or more of 5 signs: waist high, triglycerides 150+, HDL low, blood pressure 130/85+, fasting sugar 100+ (AHA/NHLBI 2005; medicines not counted); unknown when the missing tests could still decide it', 'DERIVE'),
('H1', 'GOLD',   'person_summary',  N'hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no', 'DERIVE'),
('H2', 'GOLD',   'person_summary',  N'hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no', 'DERIVE'),
('H3', 'GOLD',   'person_summary',  N'hidden_high_bp = blood pressure stage 2 (140/90 or more) and told_high_bp = no', 'DERIVE'),
('H4', 'GOLD',   'person_summary',  N'hidden_kidney_disease = kidney_disease = 1 and told_kidney_disease = no', 'DERIVE'),
('A1', 'GOLD',   'person_summary',  N'Average steps and sleep use full days only, and only for people with at least 3 full days', 'DERIVE'),
('D1', 'GOLD',   'person_summary',  N'Diet shares: protein and carbohydrate give 4 kcal per gram, fat 9; fiber per 1,000 kcal = fiber / kcal x 1,000', 'DERIVE'),
('E1', 'GOLD',   'person_summary',  N'kcal_need = resting calories (Mifflin-St Jeor 1990: 10 x kg + 6.25 x cm - 5 x age, +5 men, -161 women) x the activity factor of the average steps', 'DERIVE'),
('E2', 'GOLD',   'person_summary',  N'kcal_target = kcal_need + the calorie change of the BMI level (0, or -500 kcal when BMI is 25 or more)', 'DERIVE');
GO
SELECT 'meta.source' AS meta_table, COUNT(*) AS rows FROM meta.source
UNION ALL SELECT 'meta.landing_file', COUNT(*) FROM meta.landing_file
UNION ALL SELECT 'meta.measure', COUNT(*) FROM meta.measure
UNION ALL SELECT 'meta.cleaning_rule', COUNT(*) FROM meta.cleaning_rule;
GO
