-- PulseBridge, Gold: a star schema built from Silver, plus one flat row per person.
--   dimensions (who / what / which level / when / which data):  dim_person, dim_measure, dim_level, dim_weekday, dim_dataset
--   facts (the numbers):                                         fact_checkup, fact_food_day, fact_watch_day, fact_outcome
--   flat (one row per person, every feature, ready for analysis): person_summary
--   semantic layer: gold.fn_level (the one place a value becomes a guideline level), the business rules of meta.cleaning_rule
--                   (L, K, M, H, A, D, E), and the views at the end (the questions Gold answers)
USE pulsebridge;
GO
DROP VIEW IF EXISTS gold.vw_bus_matrix, gold.vw_hidden_by_age_sex, gold.vw_steps_vs_sugar, gold.vw_steps_vs_death,
    gold.vw_weekday_steps, gold.vw_steps_by_group, gold.vw_checkup_by_steps, gold.vw_diet_by_age;
DROP FUNCTION IF EXISTS gold.fn_level;
DROP TABLE IF EXISTS gold.person_summary, gold.fact_blood_test, gold.fact_checkup, gold.fact_food_day, gold.fact_watch_day, gold.fact_outcome,
    gold.dim_level, gold.dim_person, gold.dim_measure, gold.dim_weekday, gold.dim_dataset;
GO
CREATE TABLE gold.dim_dataset (
    dataset_key TINYINT IDENTITY(1,1) PRIMARY KEY,
    dataset     VARCHAR(10)  NOT NULL UNIQUE,                  -- NHANES or FITBIT
    people      VARCHAR(80)  NOT NULL,
    sources     VARCHAR(80)  NOT NULL );
CREATE TABLE gold.dim_person (
    person_key            INT IDENTITY(1,1) PRIMARY KEY,
    person_id             VARCHAR(20)  NOT NULL UNIQUE,
    dataset               VARCHAR(10)  NOT NULL,
    age                   TINYINT      NULL,
    age_group             VARCHAR(8)   NOT NULL,               -- 20-39, 40-59, 60-79, unknown
    sex                   VARCHAR(7)   NOT NULL,               -- male, female, unknown
    told_diabetes         VARCHAR(7)   NOT NULL,               -- yes, no, unknown
    told_high_cholesterol VARCHAR(7)   NOT NULL,
    told_high_bp          VARCHAR(7)   NOT NULL,
    told_kidney_disease   VARCHAR(7)   NOT NULL );
CREATE TABLE gold.dim_measure (
    measure_key  TINYINT IDENTITY(1,1) PRIMARY KEY,
    measure      VARCHAR(20)  NOT NULL UNIQUE,
    measure_name VARCHAR(50)  NOT NULL,
    unit         VARCHAR(16)  NOT NULL,
    measured_by  VARCHAR(12)  NOT NULL );                      -- blood test, urine test, exam, watch, food record, calculated
CREATE TABLE gold.dim_level (
    level_key   TINYINT IDENTITY(1,1) PRIMARY KEY,
    measure_key TINYINT      NOT NULL REFERENCES gold.dim_measure (measure_key),
    level       VARCHAR(20)  NOT NULL,
    severity    TINYINT      NOT NULL,                         -- 0 fine, 1 borderline, 2 a problem, 3 serious
    sex         VARCHAR(6)   NULL,
    low         DECIMAL(8,1) NULL,
    high        DECIMAL(8,1) NULL,
    age_from    TINYINT      NULL,
    age_to      TINYINT      NULL,
    factor      DECIMAL(7,3) NULL,
    meaning     VARCHAR(200) NOT NULL,
    source      VARCHAR(300) NOT NULL );
CREATE TABLE gold.dim_weekday (
    weekday_key TINYINT      NOT NULL PRIMARY KEY,             -- 1 = Sunday ... 7 = Saturday
    weekday     VARCHAR(9)   NOT NULL UNIQUE,
    is_weekend  BIT          NOT NULL );
CREATE TABLE gold.fact_checkup (
    person_key  INT           NOT NULL REFERENCES gold.dim_person (person_key),
    measure_key TINYINT       NOT NULL REFERENCES gold.dim_measure (measure_key),
    level_key   TINYINT       NULL REFERENCES gold.dim_level (level_key),     -- NULL for weight and height (no guideline level)
    value       DECIMAL(10,3) NOT NULL,
    CONSTRAINT pk_fact_checkup PRIMARY KEY (person_key, measure_key) );
CREATE TABLE gold.fact_food_day (
    person_key  INT           NOT NULL PRIMARY KEY REFERENCES gold.dim_person (person_key),
    kcal        DECIMAL(10,3) NOT NULL,
    protein_g   DECIMAL(10,3) NOT NULL,
    carbs_g     DECIMAL(10,3) NOT NULL,
    sugar_g     DECIMAL(10,3) NOT NULL,
    fiber_g     DECIMAL(10,3) NOT NULL,
    fat_g       DECIMAL(10,3) NOT NULL,
    sat_fat_g   DECIMAL(10,3) NOT NULL,
    sodium_mg   DECIMAL(10,3) NOT NULL );
CREATE TABLE gold.fact_watch_day (
    person_key  INT          NOT NULL REFERENCES gold.dim_person (person_key),
    day_no      TINYINT      NOT NULL,
    weekday_key TINYINT      NOT NULL REFERENCES gold.dim_weekday (weekday_key),
    dataset_key TINYINT      NOT NULL REFERENCES gold.dim_dataset (dataset_key),
    steps       INT          NOT NULL,
    sleep_hours DECIMAL(4,1) NULL,
    worn_hours  DECIMAL(4,1) NULL,
    full_day    BIT          NOT NULL,
    CONSTRAINT pk_fact_watch_day PRIMARY KEY (person_key, day_no) );
CREATE TABLE gold.fact_outcome (
    person_key      INT          NOT NULL PRIMARY KEY REFERENCES gold.dim_person (person_key),
    died            BIT          NOT NULL,
    months_followed SMALLINT     NOT NULL,
    years_followed  DECIMAL(4,1) NOT NULL );
CREATE TABLE gold.person_summary (
    person_key              INT          NOT NULL PRIMARY KEY REFERENCES gold.dim_person (person_key),
    person_id               VARCHAR(20)  NOT NULL,
    dataset                 VARCHAR(10)  NOT NULL,
    age                     TINYINT      NULL,
    age_group               VARCHAR(8)   NOT NULL,
    sex                     VARCHAR(7)   NOT NULL,
    -- the watch
    full_days               TINYINT      NOT NULL,
    avg_steps               INT          NULL,
    steps_level             VARCHAR(20)  NULL,
    avg_sleep_hours         DECIMAL(4,1) NULL,
    sleep_level             VARCHAR(20)  NULL,
    activity_level          VARCHAR(20)  NULL,
    -- the body
    weight_kg               DECIMAL(5,1) NULL,
    height_cm               DECIMAL(5,1) NULL,
    bmi                     DECIMAL(5,1) NULL,
    bmi_level               VARCHAR(20)  NULL,
    waist_cm                DECIMAL(5,1) NULL,
    waist_level             VARCHAR(20)  NULL,
    systolic_bp             DECIMAL(5,1) NULL,
    diastolic_bp            DECIMAL(5,1) NULL,
    bp_level                VARCHAR(20)  NULL,
    -- the blood and urine
    sugar_hba1c             DECIMAL(4,1) NULL,
    sugar_level             VARCHAR(20)  NULL,
    fasting_sugar           DECIMAL(5,1) NULL,
    fasting_sugar_level     VARCHAR(20)  NULL,
    cholesterol             DECIMAL(5,1) NULL,
    cholesterol_level       VARCHAR(20)  NULL,
    hdl                     DECIMAL(5,1) NULL,
    hdl_level               VARCHAR(20)  NULL,
    ldl                     DECIMAL(5,1) NULL,
    ldl_level               VARCHAR(20)  NULL,
    triglycerides           DECIMAL(6,1) NULL,
    triglycerides_level     VARCHAR(20)  NULL,
    egfr                    DECIMAL(5,1) NULL,
    egfr_level              VARCHAR(20)  NULL,
    urine_acr               DECIMAL(8,2) NULL,
    urine_acr_level         VARCHAR(20)  NULL,
    hemoglobin              DECIMAL(4,1) NULL,
    hemoglobin_level        VARCHAR(20)  NULL,
    kidney_disease          BIT          NULL,
    metabolic_signs         TINYINT      NULL,
    metabolic_syndrome      BIT          NULL,
    -- what doctors said, and what they missed
    told_diabetes           VARCHAR(7)   NOT NULL,
    told_high_cholesterol   VARCHAR(7)   NOT NULL,
    told_high_bp            VARCHAR(7)   NOT NULL,
    told_kidney_disease     VARCHAR(7)   NOT NULL,
    hidden_high_sugar       BIT          NULL,
    hidden_high_cholesterol BIT          NULL,
    hidden_high_bp          BIT          NULL,
    hidden_kidney_disease   BIT          NULL,
    -- one day of food
    kcal_eaten              INT          NULL,
    protein_pct             DECIMAL(4,1) NULL,
    carbs_pct               DECIMAL(4,1) NULL,
    fat_pct                 DECIMAL(4,1) NULL,
    sat_fat_pct             DECIMAL(4,1) NULL,
    sat_fat_level           VARCHAR(20)  NULL,
    fiber_per_1000kcal      DECIMAL(5,1) NULL,
    fiber_level             VARCHAR(20)  NULL,
    sodium_mg               INT          NULL,
    sodium_level            VARCHAR(20)  NULL,
    sugar_g                 DECIMAL(6,1) NULL,
    kcal_need               INT          NULL,
    kcal_target             INT          NULL,
    -- the outcome
    died                    BIT          NULL,
    years_followed          DECIMAL(4,1) NULL );
GO

-- The guideline level of one value (rule L1): the level of this measure whose range holds the value,
-- for the person's sex and age when the level names them. Used by every table and view that shows a level.
CREATE FUNCTION gold.fn_level (@measure VARCHAR(20), @value DECIMAL(12,3), @age TINYINT, @sex VARCHAR(7))
RETURNS TABLE
AS RETURN
    SELECT l.level_key, l.level, l.severity, l.factor
    FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key
    WHERE m.measure = @measure AND @value IS NOT NULL
      AND (l.low IS NULL OR @value >= l.low) AND (l.high IS NULL OR @value < l.high)
      AND (l.sex IS NULL OR l.sex = @sex)
      AND (l.age_from IS NULL OR @age BETWEEN l.age_from AND l.age_to);
GO

CREATE OR ALTER PROCEDURE gold.load_gold
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    SET ANSI_WARNINGS OFF;                                -- averages skip empty values on purpose; no warning needed
    DECLARE @batch UNIQUEIDENTIFIER = NEWID(), @t0 DATETIME2(0) = SYSDATETIME(), @msg NVARCHAR(400);
    DECLARE @ev TABLE (step_no INT IDENTITY(1,1), table_name VARCHAR(60), action VARCHAR(20), rule_id VARCHAR(4), rows_count INT, detail NVARCHAR(300));
    BEGIN TRY
        IF NOT EXISTS (SELECT 1 FROM audit.quality_gate WHERE layer = 'SILVER' AND batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'SILVER' AND status = 'SUCCESS' ORDER BY load_id DESC))
           OR EXISTS (SELECT 1 FROM audit.quality_gate WHERE layer = 'SILVER' AND passed = 0 AND batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'SILVER' AND status = 'SUCCESS' ORDER BY load_id DESC))
            THROW 50030, 'Gold is built only on a Silver load that passed every quality gate', 1;
        BEGIN TRAN;
        DELETE gold.person_summary; DELETE gold.fact_checkup; DELETE gold.fact_food_day; DELETE gold.fact_watch_day; DELETE gold.fact_outcome;
        DELETE gold.dim_level; DELETE gold.dim_person; DELETE gold.dim_measure; DELETE gold.dim_weekday; DELETE gold.dim_dataset;
        DBCC CHECKIDENT ('gold.dim_person', RESEED, 0) WITH NO_INFOMSGS;
        DBCC CHECKIDENT ('gold.dim_measure', RESEED, 0) WITH NO_INFOMSGS;
        DBCC CHECKIDENT ('gold.dim_level', RESEED, 0) WITH NO_INFOMSGS;
        DBCC CHECKIDENT ('gold.dim_dataset', RESEED, 0) WITH NO_INFOMSGS;
        INSERT @ev VALUES ('gold.*', 'EMPTY', NULL, 0, N'all Gold tables emptied, keys restarted (one transaction from here to COMMIT)');

        ------------------------------------------------------------------ dimensions
        INSERT gold.dim_dataset (dataset, people, sources) VALUES
            ('NHANES', 'US adults aged 20-79 examined in 2013-2014', 'CDC NHANES, PhysioNet steps, NCHS death records'),
            ('FITBIT', 'Real Fitbit users, March to May 2016', 'Zenodo 53894 (RTI International)');
        INSERT @ev VALUES ('gold.dim_dataset', 'LOAD', NULL, @@ROWCOUNT, N'the two groups of people');
        INSERT gold.dim_person (person_id, dataset, age, age_group, sex, told_diabetes, told_high_cholesterol, told_high_bp, told_kidney_disease)
        SELECT person_id, dataset, age,
               CASE WHEN age IS NULL THEN 'unknown' WHEN age < 40 THEN '20-39' WHEN age < 60 THEN '40-59' ELSE '60-79' END,
               ISNULL(sex, 'unknown'),
               CASE told_diabetes WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END,
               CASE told_high_cholesterol WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END,
               CASE told_high_bp WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END,
               CASE told_kidney_disease WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END
        FROM silver.person ORDER BY person_id;
        INSERT @ev VALUES ('gold.dim_person', 'LOAD', NULL, @@ROWCOUNT, N'one row per person, key in person_id order; unknown instead of empty');
        INSERT gold.dim_measure (measure, measure_name, unit, measured_by)
        SELECT measure, measure_name, unit, measured_by FROM meta.measure ORDER BY in_checkup DESC, measured_by, measure;
        INSERT @ev VALUES ('gold.dim_measure', 'LOAD', NULL, @@ROWCOUNT, N'everything measured or calculated (meta.measure)');
        INSERT gold.dim_level (measure_key, level, severity, sex, low, high, age_from, age_to, factor, meaning, source)
        SELECT m.measure_key, g.level, g.severity, g.sex, g.low, g.high, g.age_from, g.age_to, g.factor, g.meaning, g.source
        FROM silver.guideline g JOIN gold.dim_measure m ON m.measure = g.measure ORDER BY g.guideline_id;
        INSERT @ev VALUES ('gold.dim_level', 'LOAD', 'L1', @@ROWCOUNT, N'guideline levels (normal, high, at target ...) with their sources');
        INSERT gold.dim_weekday (weekday_key, weekday, is_weekend) VALUES
            (1, 'Sunday', 1), (2, 'Monday', 0), (3, 'Tuesday', 0), (4, 'Wednesday', 0), (5, 'Thursday', 0), (6, 'Friday', 0), (7, 'Saturday', 1);
        INSERT @ev VALUES ('gold.dim_weekday', 'LOAD', NULL, @@ROWCOUNT, N'7 days, Saturday and Sunday are the weekend');

        ------------------------------------------------------------------ facts
        INSERT gold.fact_checkup (person_key, measure_key, level_key, value)
        SELECT p.person_key, m.measure_key, lv.level_key, c.value
        FROM silver.checkup c
        JOIN gold.dim_person p ON p.person_id = c.person_id
        JOIN gold.dim_measure m ON m.measure = c.measure
        OUTER APPLY gold.fn_level(c.measure, c.value, p.age, p.sex) lv;
        INSERT @ev VALUES ('gold.fact_checkup', 'LOAD', 'L1', @@ROWCOUNT, N'one row per person and measure, with its guideline level');
        INSERT gold.fact_food_day (person_key, kcal, protein_g, carbs_g, sugar_g, fiber_g, fat_g, sat_fat_g, sodium_mg)
        SELECT p.person_key, f.kcal, f.protein_g, f.carbs_g, f.sugar_g, f.fiber_g, f.fat_g, f.sat_fat_g, f.sodium_mg
        FROM silver.food_day f JOIN gold.dim_person p ON p.person_id = f.person_id;
        INSERT @ev VALUES ('gold.fact_food_day', 'LOAD', NULL, @@ROWCOUNT, N'one row per person with a reliable food record');
        INSERT gold.fact_watch_day (person_key, day_no, weekday_key, dataset_key, steps, sleep_hours, worn_hours, full_day)
        SELECT p.person_key, w.day_no, d.weekday_key, ds.dataset_key, w.steps, w.sleep_hours, w.worn_hours, w.full_day
        FROM silver.watch_day w
        JOIN gold.dim_person p ON p.person_id = w.person_id
        JOIN gold.dim_weekday d ON d.weekday = w.weekday
        JOIN gold.dim_dataset ds ON ds.dataset = p.dataset;
        INSERT @ev VALUES ('gold.fact_watch_day', 'LOAD', NULL, @@ROWCOUNT, N'one row per person and day of wear');
        INSERT gold.fact_outcome (person_key, died, months_followed, years_followed)
        SELECT p.person_key, o.died, o.months_followed, CAST(o.months_followed / 12.0 AS DECIMAL(4,1))
        FROM silver.outcome o JOIN gold.dim_person p ON p.person_id = o.person_id;
        INSERT @ev VALUES ('gold.fact_outcome', 'LOAD', NULL, @@ROWCOUNT, N'one row per person linked to the death records');

        ------------------------------------------------------------------ person_summary: 1) person, watch, outcome
        WITH watch AS (
            SELECT person_key, SUM(CAST(full_day AS INT)) AS full_days,
                   AVG(CASE WHEN full_day = 1 THEN CAST(steps AS FLOAT) END) AS avg_steps,
                   AVG(CASE WHEN full_day = 1 THEN CAST(sleep_hours AS FLOAT) END) AS avg_sleep
            FROM gold.fact_watch_day GROUP BY person_key)
        INSERT gold.person_summary (person_key, person_id, dataset, age, age_group, sex, full_days, avg_steps, avg_sleep_hours,
                                    told_diabetes, told_high_cholesterol, told_high_bp, told_kidney_disease, died, years_followed)
        SELECT p.person_key, p.person_id, p.dataset, p.age, p.age_group, p.sex, ISNULL(w.full_days, 0),
               CASE WHEN w.full_days >= 3 THEN CAST(ROUND(w.avg_steps, 0) AS INT) END,
               CASE WHEN w.full_days >= 3 THEN CAST(ROUND(w.avg_sleep, 1) AS DECIMAL(4,1)) END,
               p.told_diabetes, p.told_high_cholesterol, p.told_high_bp, p.told_kidney_disease, o.died, o.years_followed
        FROM gold.dim_person p
        LEFT JOIN watch w ON w.person_key = p.person_key
        LEFT JOIN gold.fact_outcome o ON o.person_key = p.person_key;
        INSERT @ev VALUES ('gold.person_summary', 'LOAD', 'A1', @@ROWCOUNT, N'one row per person: watch averages (3+ full days) and outcome');
        UPDATE s SET steps_level = (SELECT level FROM gold.fn_level('steps', s.avg_steps, s.age, s.sex)),
                     sleep_level = (SELECT level FROM gold.fn_level('sleep_hours', s.avg_sleep_hours, s.age, s.sex)),
                     activity_level = (SELECT level FROM gold.fn_level('activity', s.avg_steps, s.age, s.sex))
        FROM gold.person_summary s;

        ------------------------------------------------------------------ 2) the check-up, one column per measure
        WITH c AS (
            SELECT f.person_key, m.measure, f.value, l.level
            FROM gold.fact_checkup f JOIN gold.dim_measure m ON m.measure_key = f.measure_key LEFT JOIN gold.dim_level l ON l.level_key = f.level_key),
        p AS (
            SELECT person_key,
                MAX(IIF(measure = 'weight', value, NULL)) AS weight, MAX(IIF(measure = 'height', value, NULL)) AS height,
                MAX(IIF(measure = 'bmi', value, NULL)) AS bmi, MAX(IIF(measure = 'bmi', level, NULL)) AS bmi_level,
                MAX(IIF(measure = 'waist', value, NULL)) AS waist, MAX(IIF(measure = 'waist', level, NULL)) AS waist_level,
                MAX(IIF(measure = 'systolic_bp', value, NULL)) AS systolic, MAX(IIF(measure = 'diastolic_bp', value, NULL)) AS diastolic,
                MAX(IIF(measure = 'sugar_hba1c', value, NULL)) AS hba1c, MAX(IIF(measure = 'sugar_hba1c', level, NULL)) AS hba1c_level,
                MAX(IIF(measure = 'fasting_sugar', value, NULL)) AS fasting, MAX(IIF(measure = 'fasting_sugar', level, NULL)) AS fasting_level,
                MAX(IIF(measure = 'cholesterol', value, NULL)) AS chol, MAX(IIF(measure = 'cholesterol', level, NULL)) AS chol_level,
                MAX(IIF(measure = 'hdl', value, NULL)) AS hdl, MAX(IIF(measure = 'hdl', level, NULL)) AS hdl_level,
                MAX(IIF(measure = 'ldl', value, NULL)) AS ldl, MAX(IIF(measure = 'ldl', level, NULL)) AS ldl_level,
                MAX(IIF(measure = 'triglycerides', value, NULL)) AS tg, MAX(IIF(measure = 'triglycerides', level, NULL)) AS tg_level,
                MAX(IIF(measure = 'egfr', value, NULL)) AS egfr, MAX(IIF(measure = 'egfr', level, NULL)) AS egfr_level,
                MAX(IIF(measure = 'urine_acr', value, NULL)) AS acr, MAX(IIF(measure = 'urine_acr', level, NULL)) AS acr_level,
                MAX(IIF(measure = 'hemoglobin', value, NULL)) AS hgb, MAX(IIF(measure = 'hemoglobin', level, NULL)) AS hgb_level
            FROM c GROUP BY person_key)
        UPDATE s SET weight_kg = p.weight, height_cm = p.height, bmi = p.bmi, bmi_level = p.bmi_level, waist_cm = p.waist, waist_level = p.waist_level,
                     systolic_bp = p.systolic, diastolic_bp = p.diastolic, sugar_hba1c = p.hba1c, sugar_level = p.hba1c_level,
                     fasting_sugar = p.fasting, fasting_sugar_level = p.fasting_level, cholesterol = p.chol, cholesterol_level = p.chol_level,
                     hdl = p.hdl, hdl_level = p.hdl_level, ldl = p.ldl, ldl_level = p.ldl_level, triglycerides = p.tg, triglycerides_level = p.tg_level,
                     egfr = p.egfr, egfr_level = p.egfr_level, urine_acr = p.acr, urine_acr_level = p.acr_level, hemoglobin = p.hgb, hemoglobin_level = p.hgb_level
        FROM gold.person_summary s JOIN p ON p.person_key = s.person_key;
        INSERT @ev VALUES ('gold.person_summary', 'LOAD', 'L1', @@ROWCOUNT, N'people with check-up results: one column per measure and its level');

        ------------------------------------------------------------------ 3) rules that combine measures
        UPDATE s SET bp_level = (SELECT l.level FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key
                                 WHERE m.measure = 'systolic_bp' AND l.severity = IIF(sy.severity > di.severity, sy.severity, di.severity))
        FROM gold.person_summary s
        CROSS APPLY gold.fn_level('systolic_bp', s.systolic_bp, s.age, s.sex) sy
        CROSS APPLY gold.fn_level('diastolic_bp', s.diastolic_bp, s.age, s.sex) di;
        INSERT @ev VALUES ('gold.person_summary', 'DERIVE', 'L2', @@ROWCOUNT, N'blood pressure level = the worse of the two numbers');
        UPDATE gold.person_summary SET kidney_disease = CASE WHEN egfr < 60 OR urine_acr >= 30 THEN 1 WHEN egfr IS NOT NULL AND urine_acr IS NOT NULL THEN 0 END;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'K2', SUM(CAST(kidney_disease AS INT)), N'people with a sign of kidney disease (eGFR below 60 or urine albumin 30+)' FROM gold.person_summary;
        WITH m AS (
            SELECT person_key,
                   IIF(waist_level = 'high', 1, 0) + IIF(triglycerides >= 150, 1, 0) + IIF(hdl_level = 'low', 1, 0)
                 + IIF(systolic_bp >= 130 OR diastolic_bp >= 85, 1, 0) + IIF(fasting_sugar >= 100, 1, 0) AS signs,
                   IIF(waist_level IS NULL, 1, 0) + IIF(triglycerides IS NULL, 1, 0) + IIF(hdl_level IS NULL, 1, 0)
                 + IIF((systolic_bp IS NULL OR diastolic_bp IS NULL) AND IIF(systolic_bp >= 130 OR diastolic_bp >= 85, 1, 0) = 0, 1, 0)
                 + IIF(fasting_sugar IS NULL, 1, 0) AS missing
            FROM gold.person_summary WHERE dataset = 'NHANES')
        UPDATE s SET metabolic_signs = m.signs,
                     metabolic_syndrome = CASE WHEN m.signs >= 3 THEN 1 WHEN m.signs + m.missing < 3 THEN 0 END
        FROM gold.person_summary s JOIN m ON m.person_key = s.person_key;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'M1', SUM(CAST(metabolic_syndrome AS INT)), N'people with the metabolic syndrome (3 or more of 5 signs)' FROM gold.person_summary;
        UPDATE gold.person_summary SET
            hidden_high_sugar = CASE WHEN sugar_level IS NULL OR (sugar_level = 'diabetes' AND told_diabetes = 'unknown') THEN NULL
                                     WHEN sugar_level = 'diabetes' AND told_diabetes = 'no' THEN 1 ELSE 0 END,
            hidden_high_cholesterol = CASE WHEN cholesterol_level IS NULL OR (cholesterol_level = 'high' AND told_high_cholesterol = 'unknown') THEN NULL
                                           WHEN cholesterol_level = 'high' AND told_high_cholesterol = 'no' THEN 1 ELSE 0 END,
            hidden_high_bp = CASE WHEN bp_level IS NULL OR (bp_level = 'stage_2' AND told_high_bp = 'unknown') THEN NULL
                                  WHEN bp_level = 'stage_2' AND told_high_bp = 'no' THEN 1 ELSE 0 END,
            hidden_kidney_disease = CASE WHEN kidney_disease IS NULL OR (kidney_disease = 1 AND told_kidney_disease = 'unknown') THEN NULL
                                         WHEN kidney_disease = 1 AND told_kidney_disease = 'no' THEN 1 ELSE 0 END;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H1', SUM(CAST(hidden_high_sugar AS INT)), N'people with diabetes-range sugar who were never told' FROM gold.person_summary;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H2', SUM(CAST(hidden_high_cholesterol AS INT)), N'people with high cholesterol who were never told' FROM gold.person_summary;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H3', SUM(CAST(hidden_high_bp AS INT)), N'people with stage 2 blood pressure who were never told' FROM gold.person_summary;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H4', SUM(CAST(hidden_kidney_disease AS INT)), N'people with a sign of kidney disease who were never told' FROM gold.person_summary;

        ------------------------------------------------------------------ 4) food and calories
        UPDATE s SET kcal_eaten = CAST(ROUND(f.kcal, 0) AS INT),
                     protein_pct = CAST(ROUND(f.protein_g * 4 * 100 / f.kcal, 1) AS DECIMAL(4,1)),
                     carbs_pct = CAST(ROUND(f.carbs_g * 4 * 100 / f.kcal, 1) AS DECIMAL(4,1)),
                     fat_pct = CAST(ROUND(f.fat_g * 9 * 100 / f.kcal, 1) AS DECIMAL(4,1)),
                     sat_fat_pct = CAST(ROUND(f.sat_fat_g * 9 * 100 / f.kcal, 1) AS DECIMAL(4,1)),
                     fiber_per_1000kcal = CAST(ROUND(f.fiber_g * 1000 / f.kcal, 1) AS DECIMAL(5,1)),
                     sodium_mg = CAST(ROUND(f.sodium_mg, 0) AS INT),
                     sugar_g = CAST(ROUND(f.sugar_g, 1) AS DECIMAL(6,1))
        FROM gold.person_summary s JOIN gold.fact_food_day f ON f.person_key = s.person_key;
        INSERT @ev VALUES ('gold.person_summary', 'DERIVE', 'D1', @@ROWCOUNT, N'people with a food record: calories, shares of protein, carbs, fat, saturated fat, fiber, salt');
        UPDATE s SET sat_fat_level = (SELECT level FROM gold.fn_level('sat_fat_pct', s.sat_fat_pct, s.age, s.sex)),
                     fiber_level = (SELECT level FROM gold.fn_level('fiber_per_1000kcal', s.fiber_per_1000kcal, s.age, s.sex)),
                     sodium_level = (SELECT level FROM gold.fn_level('sodium', s.sodium_mg, s.age, s.sex))
        FROM gold.person_summary s WHERE s.kcal_eaten IS NOT NULL;
        UPDATE s SET kcal_need = CAST(ROUND((10 * s.weight_kg + 6.25 * s.height_cm - 5 * s.age + IIF(s.sex = 'male', 5, -161)) * a.factor, 0) AS INT)
        FROM gold.person_summary s CROSS APPLY gold.fn_level('activity', s.avg_steps, s.age, s.sex) a
        WHERE s.weight_kg IS NOT NULL AND s.height_cm IS NOT NULL AND s.age IS NOT NULL AND s.sex IN ('male', 'female');
        INSERT @ev VALUES ('gold.person_summary', 'DERIVE', 'E1', @@ROWCOUNT, N'calories needed: Mifflin-St Jeor resting calories x the activity factor of the steps');
        UPDATE s SET kcal_target = s.kcal_need + CAST(t.factor AS INT)
        FROM gold.person_summary s CROSS APPLY gold.fn_level('calorie_target', s.bmi, s.age, s.sex) t
        WHERE s.kcal_need IS NOT NULL;
        INSERT @ev VALUES ('gold.person_summary', 'DERIVE', 'E2', @@ROWCOUNT, N'calorie target: the need, or 500 less when BMI is 25 or more');

        COMMIT;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        SELECT @batch, 'GOLD', step_no, table_name, action, rule_id, rows_count, detail, 'SUCCESS' FROM @ev;
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        SELECT @batch, 'GOLD', t, n, 'SUCCESS', 'one transaction, committed', @t0, SYSDATETIME()
        FROM (VALUES ('gold.dim_dataset', (SELECT COUNT(*) FROM gold.dim_dataset)), ('gold.dim_person', (SELECT COUNT(*) FROM gold.dim_person)),
                     ('gold.dim_measure', (SELECT COUNT(*) FROM gold.dim_measure)), ('gold.dim_level', (SELECT COUNT(*) FROM gold.dim_level)),
                     ('gold.dim_weekday', (SELECT COUNT(*) FROM gold.dim_weekday)), ('gold.fact_checkup', (SELECT COUNT(*) FROM gold.fact_checkup)),
                     ('gold.fact_food_day', (SELECT COUNT(*) FROM gold.fact_food_day)),
                     ('gold.fact_watch_day', (SELECT COUNT(*) FROM gold.fact_watch_day)), ('gold.fact_outcome', (SELECT COUNT(*) FROM gold.fact_outcome)),
                     ('gold.person_summary', (SELECT COUNT(*) FROM gold.person_summary))) v(t, n);
        SELECT table_name, rows_loaded, status FROM audit.load_log WHERE batch_id = @batch ORDER BY load_id;
    END TRY
    BEGIN CATCH
        SET @msg = ERROR_MESSAGE();
        IF @@TRANCOUNT > 0 ROLLBACK;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        SELECT @batch, 'GOLD', step_no, table_name, action, rule_id, rows_count, detail, 'ROLLED_BACK' FROM @ev;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        VALUES (@batch, 'GOLD', (SELECT ISNULL(MAX(step_no), 0) + 1 FROM @ev), 'gold.*', 'ROLLBACK', NULL, NULL, LEFT(@msg, 300), 'FAILED');
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        VALUES (@batch, 'GOLD', 'gold.load_gold', NULL, 'FAILED', LEFT(@msg, 400), @t0, SYSDATETIME());
        THROW;
    END CATCH
END;
GO

-- Gold quality gates: Gold must say exactly what Silver says, and every business rule is recomputed a second way.
CREATE OR ALTER PROCEDURE audit.run_gold_gates
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @batch UNIQUEIDENTIFIER = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'GOLD' AND status = 'SUCCESS' ORDER BY load_id DESC);
    DECLARE @g TABLE (ord INT IDENTITY(1,1), gate_id VARCHAR(4), check_text NVARCHAR(200), expected VARCHAR(40), actual VARCHAR(40));
    INSERT @g (gate_id, check_text, expected, actual)
    SELECT 'G1', N'rows: silver.person = gold.dim_person', CAST((SELECT COUNT(*) FROM silver.person) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.dim_person) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.checkup = gold.fact_checkup', CAST((SELECT COUNT(*) FROM silver.checkup) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_checkup) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.food_day = gold.fact_food_day', CAST((SELECT COUNT(*) FROM silver.food_day) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_food_day) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.watch_day = gold.fact_watch_day', CAST((SELECT COUNT(*) FROM silver.watch_day) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_watch_day) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.outcome = gold.fact_outcome', CAST((SELECT COUNT(*) FROM silver.outcome) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_outcome) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: gold.dim_person = gold.person_summary', CAST((SELECT COUNT(*) FROM gold.dim_person) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.person_summary) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'sum of check-up values: Silver = Gold', CAST((SELECT SUM(value) FROM silver.checkup) AS VARCHAR(40)), CAST((SELECT SUM(value) FROM gold.fact_checkup) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'sum of calories eaten: Silver = Gold', CAST((SELECT SUM(kcal) FROM silver.food_day) AS VARCHAR(40)), CAST((SELECT SUM(kcal) FROM gold.fact_food_day) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'sum of steps: Silver = Gold', CAST((SELECT SUM(CAST(steps AS BIGINT)) FROM silver.watch_day) AS VARCHAR(40)), CAST((SELECT SUM(CAST(steps AS BIGINT)) FROM gold.fact_watch_day) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'number of deaths: Silver = Gold', CAST((SELECT SUM(CAST(died AS INT)) FROM silver.outcome) AS VARCHAR(40)), CAST((SELECT SUM(CAST(died AS INT)) FROM gold.fact_outcome) AS VARCHAR(40))
    UNION ALL SELECT 'G3', N'every foreign key is enabled and trusted', '0', CAST((SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id = SCHEMA_ID('gold') AND (is_disabled = 1 OR is_not_trusted = 1)) AS VARCHAR(40))
    UNION ALL SELECT 'G4', N'every check-up value of a measure with levels falls in exactly one level for the person''s sex and age', '0', CAST(
        (SELECT COUNT(*) FROM silver.checkup c JOIN silver.person p ON p.person_id = c.person_id
         WHERE EXISTS (SELECT 1 FROM silver.guideline g WHERE g.measure = c.measure)
           AND (SELECT COUNT(*) FROM silver.guideline g WHERE g.measure = c.measure AND (g.low IS NULL OR c.value >= g.low) AND (g.high IS NULL OR c.value < g.high)
                AND (g.sex IS NULL OR g.sex = p.sex) AND (g.age_from IS NULL OR p.age BETWEEN g.age_from AND g.age_to)) <> 1) AS VARCHAR(40))
    UNION ALL SELECT 'G5', N'summary average steps recomputed from the facts (people with 3+ full days)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary s JOIN (SELECT person_key, CAST(ROUND(AVG(CAST(steps AS FLOAT)), 0) AS INT) AS a FROM gold.fact_watch_day WHERE full_day = 1
                                                          GROUP BY person_key HAVING COUNT(*) >= 3) f ON f.person_key = s.person_key WHERE ISNULL(s.avg_steps, -1) <> f.a) AS VARCHAR(40))
    UNION ALL SELECT 'G6', N'hidden problems follow rules H1-H4 (the top level and the doctor said no)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary WHERE ISNULL(hidden_high_sugar, 0) <> IIF(sugar_hba1c >= 6.5 AND told_diabetes = 'no', 1, 0)
                                                     OR ISNULL(hidden_high_cholesterol, 0) <> IIF(cholesterol >= 240 AND told_high_cholesterol = 'no', 1, 0)
                                                     OR ISNULL(hidden_high_bp, 0) <> IIF((systolic_bp >= 140 OR diastolic_bp >= 90) AND systolic_bp IS NOT NULL AND diastolic_bp IS NOT NULL AND told_high_bp = 'no', 1, 0)
                                                     OR ISNULL(hidden_kidney_disease, 0) <> IIF((egfr < 60 OR urine_acr >= 30) AND told_kidney_disease = 'no', 1, 0)) AS VARCHAR(40))
    UNION ALL SELECT 'G7', N'kidney disease (K2) and metabolic syndrome (M1) recomputed from the numbers, without the levels', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary
         WHERE ISNULL(CAST(kidney_disease AS INT), -1) <> CASE WHEN egfr < 60 OR urine_acr >= 30 THEN 1 WHEN egfr IS NOT NULL AND urine_acr IS NOT NULL THEN 0 ELSE -1 END
            OR (metabolic_syndrome = 1 AND IIF(waist_cm >= IIF(sex = 'male', 102, 88), 1, 0) + IIF(triglycerides >= 150, 1, 0) + IIF(hdl < IIF(sex = 'male', 40, 50), 1, 0)
                                         + IIF(systolic_bp >= 130 OR diastolic_bp >= 85, 1, 0) + IIF(fasting_sugar >= 100, 1, 0) < 3)
            OR (metabolic_syndrome = 0 AND IIF(waist_cm >= IIF(sex = 'male', 102, 88), 1, 0) + IIF(triglycerides >= 150, 1, 0) + IIF(hdl < IIF(sex = 'male', 40, 50), 1, 0)
                                         + IIF(systolic_bp >= 130 OR diastolic_bp >= 85, 1, 0) + IIF(fasting_sugar >= 100, 1, 0) >= 3)) AS VARCHAR(40))
    UNION ALL SELECT 'G8', N'calories needed recomputed with the Mifflin-St Jeor formula and the step groups (rule E1)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary
         WHERE kcal_need IS NOT NULL AND ABS(kcal_need - (10 * weight_kg + 6.25 * height_cm - 5 * age + IIF(sex = 'male', 5, -161))
                 * CASE WHEN avg_steps < 5000 THEN 1.2 WHEN avg_steps < 7500 THEN 1.375 WHEN avg_steps < 10000 THEN 1.55 ELSE 1.725 END) > 0.5) AS VARCHAR(40));
    INSERT audit.quality_gate (batch_id, layer, gate_id, check_text, expected, actual, passed)
    SELECT @batch, 'GOLD', gate_id, check_text, expected, actual, IIF(expected = actual, 1, 0) FROM @g ORDER BY ord;
    SELECT gate_id, IIF(expected = actual, 'PASS', 'FAIL') AS result, check_text, expected, actual FROM @g ORDER BY ord;
    IF EXISTS (SELECT 1 FROM @g WHERE expected <> actual) THROW 50040, 'A Gold quality gate failed: see audit.quality_gate', 1;
END;
GO

------------------------------------------------------------------------------------------------ the questions Gold answers (OLAP)
-- Bus matrix: which dimensions each fact uses (read from the foreign keys)
CREATE OR ALTER VIEW gold.vw_bus_matrix AS
WITH fk AS (SELECT OBJECT_NAME(parent_object_id) AS fact_table, OBJECT_NAME(referenced_object_id) AS dim FROM sys.foreign_keys
            WHERE schema_id = SCHEMA_ID('gold') AND OBJECT_NAME(parent_object_id) LIKE 'fact[_]%')
SELECT fact_table, MAX(IIF(dim = 'dim_person', 'X', '')) AS person, MAX(IIF(dim = 'dim_measure', 'X', '')) AS measure,
       MAX(IIF(dim = 'dim_level', 'X', '')) AS level, MAX(IIF(dim = 'dim_weekday', 'X', '')) AS weekday, MAX(IIF(dim = 'dim_dataset', 'X', '')) AS dataset
FROM fk GROUP BY fact_table;
GO
-- CUBE: the four hidden problems by age group and sex (NHANES adults with the test and an answer)
CREATE OR ALTER VIEW gold.vw_hidden_by_age_sex AS
SELECT CASE WHEN GROUPING(age_group) = 1 THEN 'all ages' ELSE age_group END AS age_group,
       CASE WHEN GROUPING(sex) = 1 THEN 'all' ELSE sex END AS sex,
       SUM(IIF(hidden_high_sugar IS NOT NULL, 1, 0)) AS sugar_tested,
       SUM(CAST(hidden_high_sugar AS INT)) AS hidden_high_sugar,
       CAST(100.0 * SUM(CAST(hidden_high_sugar AS INT)) / NULLIF(SUM(IIF(hidden_high_sugar IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_sugar_pct,
       SUM(IIF(hidden_high_cholesterol IS NOT NULL, 1, 0)) AS cholesterol_tested,
       SUM(CAST(hidden_high_cholesterol AS INT)) AS hidden_high_cholesterol,
       CAST(100.0 * SUM(CAST(hidden_high_cholesterol AS INT)) / NULLIF(SUM(IIF(hidden_high_cholesterol IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_cholesterol_pct,
       SUM(IIF(hidden_high_bp IS NOT NULL, 1, 0)) AS bp_measured,
       SUM(CAST(hidden_high_bp AS INT)) AS hidden_high_bp,
       CAST(100.0 * SUM(CAST(hidden_high_bp AS INT)) / NULLIF(SUM(IIF(hidden_high_bp IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_bp_pct,
       SUM(IIF(hidden_kidney_disease IS NOT NULL, 1, 0)) AS kidney_tested,
       SUM(CAST(hidden_kidney_disease AS INT)) AS hidden_kidney_disease,
       CAST(100.0 * SUM(CAST(hidden_kidney_disease AS INT)) / NULLIF(SUM(IIF(hidden_kidney_disease IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_kidney_pct
FROM gold.person_summary WHERE dataset = 'NHANES'
GROUP BY CUBE (age_group, sex);
GO
-- Drill-across watch -> blood: sugar level by steps level (people with 3+ full days and a sugar test)
CREATE OR ALTER VIEW gold.vw_steps_vs_sugar AS
SELECT steps_level, COUNT(*) AS people,
       SUM(IIF(sugar_level = 'normal', 1, 0)) AS normal, SUM(IIF(sugar_level = 'prediabetes', 1, 0)) AS prediabetes,
       SUM(IIF(sugar_level = 'diabetes', 1, 0)) AS diabetes,
       CAST(100.0 * SUM(IIF(sugar_level = 'diabetes', 1, 0)) / COUNT(*) AS DECIMAL(4,1)) AS diabetes_pct,
       SUM(IIF(hidden_high_sugar = 1, 1, 0)) AS hidden_high_sugar
FROM gold.person_summary WHERE steps_level IS NOT NULL AND sugar_level IS NOT NULL
GROUP BY steps_level;
GO
-- Drill-across watch -> outcome: deaths by steps level
CREATE OR ALTER VIEW gold.vw_steps_vs_death AS
SELECT steps_level, COUNT(*) AS people, SUM(CAST(died AS INT)) AS deaths,
       CAST(100.0 * SUM(CAST(died AS INT)) / COUNT(*) AS DECIMAL(4,1)) AS died_pct,
       CAST(SUM(years_followed) AS DECIMAL(8,1)) AS person_years,
       CAST(1000.0 * SUM(CAST(died AS INT)) / NULLIF(SUM(years_followed), 0) AS DECIMAL(5,2)) AS deaths_per_1000_person_years
FROM gold.person_summary WHERE steps_level IS NOT NULL AND died IS NOT NULL
GROUP BY steps_level;
GO
-- Drill-across watch -> every check-up measure: the share with a problem (severity 2 or 3) below and at the step target
CREATE OR ALTER VIEW gold.vw_checkup_by_steps AS
SELECT m.measure, m.measure_name, m.measured_by,
       SUM(IIF(s.steps_level = 'below_target', 1, 0)) AS tested_below_target,
       CAST(100.0 * SUM(IIF(s.steps_level = 'below_target' AND l.severity >= 2, 1, 0)) / NULLIF(SUM(IIF(s.steps_level = 'below_target', 1, 0)), 0) AS DECIMAL(4,1)) AS problem_pct_below_target,
       SUM(IIF(s.steps_level = 'at_target', 1, 0)) AS tested_at_target,
       CAST(100.0 * SUM(IIF(s.steps_level = 'at_target' AND l.severity >= 2, 1, 0)) / NULLIF(SUM(IIF(s.steps_level = 'at_target', 1, 0)), 0) AS DECIMAL(4,1)) AS problem_pct_at_target
FROM gold.fact_checkup f
JOIN gold.dim_measure m ON m.measure_key = f.measure_key
JOIN gold.dim_level l ON l.level_key = f.level_key
JOIN gold.person_summary s ON s.person_key = f.person_key
WHERE s.steps_level IS NOT NULL
GROUP BY m.measure, m.measure_name, m.measured_by;
GO
-- ROLLUP: one day of food against the diet guidelines, by age group, then all
CREATE OR ALTER VIEW gold.vw_diet_by_age AS
SELECT CASE WHEN GROUPING(age_group) = 1 THEN 'all ages' ELSE age_group END AS age_group,
       COUNT(*) AS people, CAST(AVG(CAST(kcal_eaten AS FLOAT)) AS INT) AS avg_kcal_eaten, CAST(AVG(CAST(kcal_need AS FLOAT)) AS INT) AS avg_kcal_need,
       CAST(100.0 * SUM(IIF(sodium_level = 'above', 1, 0)) / COUNT(*) AS DECIMAL(4,1)) AS too_much_salt_pct,
       CAST(100.0 * SUM(IIF(fiber_level = 'low', 1, 0)) / COUNT(*) AS DECIMAL(4,1)) AS low_fiber_pct,
       CAST(100.0 * SUM(IIF(sat_fat_level = 'above', 1, 0)) / COUNT(*) AS DECIMAL(4,1)) AS too_much_sat_fat_pct
FROM gold.person_summary WHERE dataset = 'NHANES' AND kcal_eaten IS NOT NULL
GROUP BY ROLLUP (age_group);
GO
-- PIVOT: average steps on full days by weekday, NHANES and Fitbit side by side
CREATE OR ALTER VIEW gold.vw_weekday_steps AS
SELECT dataset, CAST(Sunday AS INT) AS Sunday, CAST(Monday AS INT) AS Monday, CAST(Tuesday AS INT) AS Tuesday, CAST(Wednesday AS INT) AS Wednesday,
       CAST(Thursday AS INT) AS Thursday, CAST(Friday AS INT) AS Friday, CAST(Saturday AS INT) AS Saturday
FROM (SELECT ds.dataset, w.weekday, CAST(f.steps AS FLOAT) AS steps FROM gold.fact_watch_day f
      JOIN gold.dim_weekday w ON w.weekday_key = f.weekday_key JOIN gold.dim_dataset ds ON ds.dataset_key = f.dataset_key WHERE f.full_day = 1) s
PIVOT (AVG(steps) FOR weekday IN (Sunday, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday)) p;
GO
-- ROLLUP: steps and sleep by dataset, then age group, then all
CREATE OR ALTER VIEW gold.vw_steps_by_group AS
SELECT CASE WHEN GROUPING(dataset) = 1 THEN 'all' ELSE dataset END AS dataset,
       CASE WHEN GROUPING(age_group) = 1 THEN 'all ages' ELSE age_group END AS age_group,
       COUNT(*) AS people, CAST(AVG(CAST(avg_steps AS FLOAT)) AS INT) AS avg_steps, CAST(AVG(CAST(avg_sleep_hours AS FLOAT)) AS DECIMAL(4,1)) AS avg_sleep_hours
FROM gold.person_summary WHERE avg_steps IS NOT NULL
GROUP BY ROLLUP (dataset, age_group);
GO
