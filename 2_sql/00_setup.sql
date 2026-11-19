-- PulseBridge Simple, setup: the database, 5 schemas, the audit tables and the metadata (sources, files, rules).
--   bronze = the files as they arrived (text)      silver = clean and typed      gold = the star schema
--   audit  = what every run did                    meta   = the lists that drive the code (sources, files, rules)
-- Re-runnable. The database is never dropped here (run_all.bat fresh drops it first).
IF DB_ID(N'pulsebridge_simple') IS NULL CREATE DATABASE pulsebridge_simple;
GO
ALTER DATABASE pulsebridge_simple SET RECOVERY SIMPLE;   -- reloaded in full: no log backups needed
ALTER DATABASE pulsebridge_simple SET AUTO_CLOSE OFF;    -- Express turns it on: the database would close between steps
GO
USE pulsebridge_simple;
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
DROP TABLE IF EXISTS meta.landing_file, meta.source, meta.cleaning_rule;
CREATE TABLE meta.source (               -- the 5 sources of the project
    source_id   VARCHAR(10)   NOT NULL PRIMARY KEY,
    source_name VARCHAR(80)   NOT NULL,
    publisher   VARCHAR(80)   NOT NULL,
    link        VARCHAR(120)  NOT NULL,
    license     VARCHAR(80)   NOT NULL,
    what_we_use NVARCHAR(200) NOT NULL );
CREATE TABLE meta.landing_file (         -- the 11 files the Bronze load reads, in load order
    load_order   TINYINT       NOT NULL PRIMARY KEY,
    landing_file VARCHAR(40)   NOT NULL UNIQUE,
    bronze_table VARCHAR(60)   NOT NULL UNIQUE,
    source_id    VARCHAR(10)   NOT NULL REFERENCES meta.source (source_id),
    contents     NVARCHAR(200) NOT NULL );
CREATE TABLE meta.cleaning_rule (                 -- every cleaning rule in plain words; the code cites the rule_id
    rule_id     VARCHAR(4)    NOT NULL PRIMARY KEY,
    layer       VARCHAR(6)    NOT NULL,
    table_name  VARCHAR(40)   NOT NULL,
    rule_text   NVARCHAR(300) NOT NULL,
    action      VARCHAR(12)   NOT NULL );      -- KEEP, CLEAN, REJECT, DEDUP, SCOPE, DERIVE
GO
INSERT meta.source VALUES
('CDC',       'NHANES 2013-2014', 'CDC, National Center for Health Statistics',
 'https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013', 'US government public data',
 N'Age, sex, the sugar (HbA1c) and cholesterol blood tests, two doctor-told questions, watch wear and sleep minutes per day'),
('PHYSIONET', 'Minute-level step counts for NHANES 2011-2014, v1.0.2', 'PhysioNet (Koffman, Crainiceanu, Muschelli)',
 'https://physionet.org/content/minute-level-step-count-nhanes/1.0.2/', 'Open access, cite DOI 10.13026/d7sw-f662',
 N'Steps per minute from the same wrist watch, added into steps per day'),
('NCHS',      'NCHS Linked Mortality File, 2019 public-use', 'CDC, National Center for Health Statistics',
 'https://www.cdc.gov/nchs/data-linkage/mortality-public.htm', 'US government public-use data',
 N'Whether each NHANES person was alive or had died by 31 Dec 2019, and the months followed'),
('FITBIT',    'Crowd-sourced Fitbit datasets 03.12.2016-05.12.2016', 'Furberg, Brinton, Keating, Ortiz (RTI International)',
 'https://zenodo.org/records/53894', 'CC BY 4.0',
 N'Daily steps and sleep of 35 real Fitbit users'),
('GUIDELINES','Health guidelines', 'ADA 2024, NCEP ATP III, Paluch et al. 2022, AASM/SRS 2015',
 'https://diabetesjournals.org/care/issue/47/Supplement_1', 'Each row cites its source',
 N'What counts as normal: sugar, cholesterol, daily steps, sleep hours');
INSERT meta.landing_file VALUES
( 1, 'cdc_people.csv',               'bronze.cdc_people',               'CDC',        N'One row per NHANES person: id, sex, age'),
( 2, 'cdc_sugar_test.csv',           'bronze.cdc_sugar_test',           'CDC',        N'HbA1c blood sugar test (%), one row per person'),
( 3, 'cdc_cholesterol_test.csv',     'bronze.cdc_cholesterol_test',     'CDC',        N'Total cholesterol blood test (mg/dL), one row per person'),
( 4, 'cdc_diabetes_question.csv',    'bronze.cdc_diabetes_question',    'CDC',        N'Has a doctor ever told you that you have diabetes?'),
( 5, 'cdc_cholesterol_question.csv', 'bronze.cdc_cholesterol_question', 'CDC',        N'Has a doctor ever told you that your cholesterol is high?'),
( 6, 'cdc_watch_days.csv',           'bronze.cdc_watch_days',           'CDC',        N'One row per person and day of wear: minutes worn awake, minutes of sleep, quality flags'),
( 7, 'physionet_daily_steps.csv',    'bronze.physionet_daily_steps',    'PHYSIONET',  N'One row per person and day of wear: steps that day'),
( 8, 'nchs_deaths.csv',              'bronze.nchs_deaths',              'NCHS',       N'One row per NHANES person: linked to the death records or not, died or not, months followed'),
( 9, 'fitbit_daily_steps.csv',       'bronze.fitbit_daily_steps',       'FITBIT',     N'One row per Fitbit user and date: steps'),
(10, 'fitbit_sleep.csv',             'bronze.fitbit_sleep',             'FITBIT',     N'One row per Fitbit user and night: minutes asleep'),
(11, 'guidelines.csv',               'bronze.guidelines',               'GUIDELINES', N'Normal and high levels of sugar, cholesterol, steps and sleep, with the source of each');
INSERT meta.cleaning_rule VALUES
('B1', 'BRONZE', 'all',             N'Every file is loaded exactly as it is, as text; its row count must equal the extract manifest', 'KEEP'),
('P1', 'SILVER', 'person',          N'person_id = dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366', 'CLEAN'),
('P2', 'SILVER', 'person',          N'The study keeps NHANES adults aged 20 to 79; younger and older people are counted, not loaded', 'SCOPE'),
('P3', 'SILVER', 'person',          N'sex: 1 = male, 2 = female (CDC codes)', 'CLEAN'),
('P4', 'SILVER', 'person',          N'told_diabetes: 1 = yes; 2 (no) or 3 (borderline) = no; 7 (refused), 9 (don''t know) or blank = unknown', 'CLEAN'),
('P5', 'SILVER', 'person',          N'told_high_cholesterol: 1 = yes, 2 = no; 7, 9 or blank = unknown', 'CLEAN'),
('T1', 'SILVER', 'blood_test',      N'A blank test result means the person was not tested: no row', 'CLEAN'),
('T2', 'SILVER', 'blood_test',      N'A result must be a number inside the plausible range (HbA1c 2-20 %, cholesterol 20-1500 mg/dL), else the row is rejected', 'REJECT'),
('W1', 'SILVER', 'watch_day',       N'NHANES: steps (PhysioNet) and wear and sleep minutes (CDC) are joined on person and day of wear', 'CLEAN'),
('W2', 'SILVER', 'watch_day',       N'NHANES full_day = day 2 to 8, watch worn at least 1,368 minutes (95 %), at least 600 of them awake, at most 10 quality flags', 'DERIVE'),
('W3', 'SILVER', 'watch_day',       N'Fitbit: a day with 0 steps means the watch was not worn (full_day = 0)', 'DERIVE'),
('W4', 'SILVER', 'watch_day',       N'Fitbit: the same user and date in both exports: keep the newer export (the older one stops in the middle of that day)', 'DEDUP'),
('W5', 'SILVER', 'watch_day',       N'Fitbit sleep: identical rows are kept once', 'DEDUP'),
('W6', 'SILVER', 'watch_day',       N'sleep_hours = sleep minutes / 60; worn_hours = (awake + sleep wear minutes) / 60, one decimal', 'CLEAN'),
('O1', 'SILVER', 'outcome',         N'Only people linked to the death records (ELIGSTAT = 1) get a row', 'SCOPE'),
('O2', 'SILVER', 'outcome',         N'died: MORTSTAT 0 = alive, 1 = died by 31 Dec 2019; months_followed = PERMTH_EXM (months from the exam). Without the months (no exam) the row is rejected', 'REJECT'),
('K1', 'SILVER', 'all',             N'A test, a watch day or an outcome belongs to a person of the study, else it is counted as out of study', 'SCOPE'),
('L1', 'GOLD',   'level',           N'A value is in a guideline level when it is at least the low limit and below the high limit', 'DERIVE'),
('H1', 'GOLD',   'person_summary',  N'hidden_high_sugar = HbA1c in the diabetes range (6.5 % or more) and told_diabetes = no', 'DERIVE'),
('H2', 'GOLD',   'person_summary',  N'hidden_high_cholesterol = cholesterol high (240 mg/dL or more) and told_high_cholesterol = no', 'DERIVE'),
('A1', 'GOLD',   'person_summary',  N'Average steps and sleep use full days only, and only for people with at least 3 full days', 'DERIVE');
GO
SELECT 'meta.source' AS meta_table, COUNT(*) AS rows FROM meta.source
UNION ALL SELECT 'meta.landing_file', COUNT(*) FROM meta.landing_file
UNION ALL SELECT 'meta.cleaning_rule', COUNT(*) FROM meta.cleaning_rule;
GO
