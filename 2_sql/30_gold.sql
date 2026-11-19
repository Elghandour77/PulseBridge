-- PulseBridge Simple, Gold: a star schema built from Silver, plus one summary row per person.
--   dimensions (who / what / when / which data):  dim_person, dim_measure, dim_level, dim_weekday, dim_dataset
--   facts (the numbers):                          fact_blood_test, fact_watch_day, fact_outcome
--   summary (one row per person):                 person_summary
USE pulsebridge_simple;
GO
DROP VIEW IF EXISTS gold.vw_bus_matrix, gold.vw_hidden_by_age_sex, gold.vw_steps_vs_sugar, gold.vw_steps_vs_death,
    gold.vw_weekday_steps, gold.vw_steps_by_group;
DROP TABLE IF EXISTS gold.person_summary, gold.fact_blood_test, gold.fact_watch_day, gold.fact_outcome,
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
    told_high_cholesterol VARCHAR(7)   NOT NULL );
CREATE TABLE gold.dim_measure (
    measure_key  TINYINT IDENTITY(1,1) PRIMARY KEY,
    measure      VARCHAR(12)  NOT NULL UNIQUE,                 -- sugar_hba1c, cholesterol, steps, sleep_hours
    measure_name VARCHAR(30)  NOT NULL,
    unit         VARCHAR(16)  NOT NULL,
    measured_by  VARCHAR(10)  NOT NULL );                      -- blood test or watch
CREATE TABLE gold.dim_level (
    level_key   TINYINT IDENTITY(1,1) PRIMARY KEY,
    measure_key TINYINT      NOT NULL REFERENCES gold.dim_measure (measure_key),
    level       VARCHAR(16)  NOT NULL,
    low         DECIMAL(8,1) NULL,
    high        DECIMAL(8,1) NULL,
    age_from    TINYINT      NULL,
    age_to      TINYINT      NULL,
    meaning     VARCHAR(200) NOT NULL,
    source      VARCHAR(300) NOT NULL );
CREATE TABLE gold.dim_weekday (
    weekday_key TINYINT      NOT NULL PRIMARY KEY,             -- 1 = Sunday ... 7 = Saturday
    weekday     VARCHAR(9)   NOT NULL UNIQUE,
    is_weekend  BIT          NOT NULL );
CREATE TABLE gold.fact_blood_test (
    person_key  INT          NOT NULL REFERENCES gold.dim_person (person_key),
    measure_key TINYINT      NOT NULL REFERENCES gold.dim_measure (measure_key),
    level_key   TINYINT      NOT NULL REFERENCES gold.dim_level (level_key),
    value       DECIMAL(6,1) NOT NULL,
    CONSTRAINT pk_fact_blood_test PRIMARY KEY (person_key, measure_key) );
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
    age_group               VARCHAR(8)   NOT NULL,
    sex                     VARCHAR(7)   NOT NULL,
    full_days               TINYINT      NOT NULL,
    avg_steps               INT          NULL,
    steps_level             VARCHAR(16)  NULL,
    avg_sleep_hours         DECIMAL(4,1) NULL,
    sleep_level             VARCHAR(16)  NULL,
    sugar_hba1c             DECIMAL(6,1) NULL,
    sugar_level             VARCHAR(16)  NULL,
    cholesterol             DECIMAL(6,1) NULL,
    cholesterol_level       VARCHAR(16)  NULL,
    told_diabetes           VARCHAR(7)   NOT NULL,
    told_high_cholesterol   VARCHAR(7)   NOT NULL,
    hidden_high_sugar       BIT          NULL,
    hidden_high_cholesterol BIT          NULL,
    died                    BIT          NULL,
    years_followed          DECIMAL(4,1) NULL );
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
        DELETE gold.person_summary; DELETE gold.fact_blood_test; DELETE gold.fact_watch_day; DELETE gold.fact_outcome;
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
        INSERT gold.dim_person (person_id, dataset, age, age_group, sex, told_diabetes, told_high_cholesterol)
        SELECT person_id, dataset, age,
               CASE WHEN age IS NULL THEN 'unknown' WHEN age < 40 THEN '20-39' WHEN age < 60 THEN '40-59' ELSE '60-79' END,
               ISNULL(sex, 'unknown'),
               CASE told_diabetes WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END,
               CASE told_high_cholesterol WHEN 1 THEN 'yes' WHEN 0 THEN 'no' ELSE 'unknown' END
        FROM silver.person ORDER BY person_id;
        INSERT @ev VALUES ('gold.dim_person', 'LOAD', NULL, @@ROWCOUNT, N'one row per person, key in person_id order; unknown instead of empty');
        INSERT gold.dim_measure (measure, measure_name, unit, measured_by) VALUES
            ('sugar_hba1c', 'Blood sugar (HbA1c)', '%', 'blood test'), ('cholesterol', 'Total cholesterol', 'mg/dL', 'blood test'),
            ('steps', 'Daily steps', 'steps per day', 'watch'), ('sleep_hours', 'Sleep', 'hours', 'watch');
        INSERT @ev VALUES ('gold.dim_measure', 'LOAD', NULL, @@ROWCOUNT, N'the 4 things measured');
        INSERT gold.dim_level (measure_key, level, low, high, age_from, age_to, meaning, source)
        SELECT m.measure_key, g.level, g.low, g.high, g.age_from, g.age_to, g.meaning, g.source
        FROM silver.guideline g JOIN gold.dim_measure m ON m.measure = g.measure ORDER BY g.guideline_id;
        INSERT @ev VALUES ('gold.dim_level', 'LOAD', 'L1', @@ROWCOUNT, N'guideline levels (normal, high, at target ...) with their sources');
        INSERT gold.dim_weekday (weekday_key, weekday, is_weekend) VALUES
            (1, 'Sunday', 1), (2, 'Monday', 0), (3, 'Tuesday', 0), (4, 'Wednesday', 0), (5, 'Thursday', 0), (6, 'Friday', 0), (7, 'Saturday', 1);
        INSERT @ev VALUES ('gold.dim_weekday', 'LOAD', NULL, @@ROWCOUNT, N'7 days, Saturday and Sunday are the weekend');

        ------------------------------------------------------------------ facts
        INSERT gold.fact_blood_test (person_key, measure_key, level_key, value)
        SELECT p.person_key, m.measure_key, l.level_key, b.value
        FROM silver.blood_test b
        JOIN gold.dim_person p ON p.person_id = b.person_id
        JOIN gold.dim_measure m ON m.measure = b.test
        JOIN gold.dim_level l ON l.measure_key = m.measure_key AND (l.low IS NULL OR b.value >= l.low) AND (l.high IS NULL OR b.value < l.high);
        INSERT @ev VALUES ('gold.fact_blood_test', 'LOAD', 'L1', @@ROWCOUNT, N'one row per person and test, with its guideline level');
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

        ------------------------------------------------------------------ one summary row per person
        WITH watch AS (
            SELECT person_key, SUM(CAST(full_day AS INT)) AS full_days,
                   AVG(CASE WHEN full_day = 1 THEN CAST(steps AS FLOAT) END) AS avg_steps,
                   AVG(CASE WHEN full_day = 1 THEN CAST(sleep_hours AS FLOAT) END) AS avg_sleep
            FROM gold.fact_watch_day GROUP BY person_key),
        blood AS (
            SELECT f.person_key,
                   MAX(CASE WHEN m.measure = 'sugar_hba1c' THEN f.value END) AS sugar, MAX(CASE WHEN m.measure = 'sugar_hba1c' THEN l.level END) AS sugar_level,
                   MAX(CASE WHEN m.measure = 'cholesterol' THEN f.value END) AS chol, MAX(CASE WHEN m.measure = 'cholesterol' THEN l.level END) AS chol_level
            FROM gold.fact_blood_test f JOIN gold.dim_measure m ON m.measure_key = f.measure_key JOIN gold.dim_level l ON l.level_key = f.level_key
            GROUP BY f.person_key),
        s AS (
            SELECT p.person_key, p.person_id, p.dataset, p.age, p.age_group, p.sex, p.told_diabetes, p.told_high_cholesterol,
                   ISNULL(w.full_days, 0) AS full_days,
                   CASE WHEN w.full_days >= 3 THEN CAST(ROUND(w.avg_steps, 0) AS INT) END AS avg_steps,
                   CASE WHEN w.full_days >= 3 THEN CAST(ROUND(w.avg_sleep, 1) AS DECIMAL(4,1)) END AS avg_sleep,
                   b.sugar, b.sugar_level, b.chol, b.chol_level, o.died, o.years_followed
            FROM gold.dim_person p
            LEFT JOIN watch w ON w.person_key = p.person_key
            LEFT JOIN blood b ON b.person_key = p.person_key
            LEFT JOIN gold.fact_outcome o ON o.person_key = p.person_key)
        INSERT gold.person_summary (person_key, person_id, dataset, age_group, sex, full_days, avg_steps, steps_level, avg_sleep_hours, sleep_level,
            sugar_hba1c, sugar_level, cholesterol, cholesterol_level, told_diabetes, told_high_cholesterol, hidden_high_sugar, hidden_high_cholesterol,
            died, years_followed)
        SELECT s.person_key, s.person_id, s.dataset, s.age_group, s.sex, s.full_days, s.avg_steps,
               (SELECT l.level FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key
                WHERE m.measure = 'steps' AND s.avg_steps IS NOT NULL AND s.age BETWEEN l.age_from AND l.age_to
                  AND (l.low IS NULL OR s.avg_steps >= l.low) AND (l.high IS NULL OR s.avg_steps < l.high)),
               s.avg_sleep,
               (SELECT l.level FROM gold.dim_level l JOIN gold.dim_measure m ON m.measure_key = l.measure_key
                WHERE m.measure = 'sleep_hours' AND s.avg_sleep IS NOT NULL AND (l.low IS NULL OR s.avg_sleep >= l.low) AND (l.high IS NULL OR s.avg_sleep < l.high)),
               s.sugar, s.sugar_level, s.chol, s.chol_level, s.told_diabetes, s.told_high_cholesterol,
               CASE WHEN s.sugar_level IS NULL OR (s.sugar_level = 'diabetes' AND s.told_diabetes = 'unknown') THEN NULL
                    WHEN s.sugar_level = 'diabetes' AND s.told_diabetes = 'no' THEN 1 ELSE 0 END,
               CASE WHEN s.chol_level IS NULL OR (s.chol_level = 'high' AND s.told_high_cholesterol = 'unknown') THEN NULL
                    WHEN s.chol_level = 'high' AND s.told_high_cholesterol = 'no' THEN 1 ELSE 0 END,
               s.died, s.years_followed
        FROM s;
        INSERT @ev VALUES ('gold.person_summary', 'LOAD', 'A1', @@ROWCOUNT, N'one row per person: watch averages (3+ full days), blood levels, hidden problems, outcome');
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H1', SUM(CAST(hidden_high_sugar AS INT)), N'people with diabetes-range sugar who were never told' FROM gold.person_summary;
        INSERT @ev SELECT 'gold.person_summary', 'DERIVE', 'H2', SUM(CAST(hidden_high_cholesterol AS INT)), N'people with high cholesterol who were never told' FROM gold.person_summary;

        COMMIT;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        SELECT @batch, 'GOLD', step_no, table_name, action, rule_id, rows_count, detail, 'SUCCESS' FROM @ev;
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        SELECT @batch, 'GOLD', t, n, 'SUCCESS', 'one transaction, committed', @t0, SYSDATETIME()
        FROM (VALUES ('gold.dim_dataset', (SELECT COUNT(*) FROM gold.dim_dataset)), ('gold.dim_person', (SELECT COUNT(*) FROM gold.dim_person)),
                     ('gold.dim_measure', (SELECT COUNT(*) FROM gold.dim_measure)), ('gold.dim_level', (SELECT COUNT(*) FROM gold.dim_level)),
                     ('gold.dim_weekday', (SELECT COUNT(*) FROM gold.dim_weekday)), ('gold.fact_blood_test', (SELECT COUNT(*) FROM gold.fact_blood_test)),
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

-- Gold quality gates: Gold must say exactly what Silver says.
CREATE OR ALTER PROCEDURE audit.run_gold_gates
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @batch UNIQUEIDENTIFIER = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'GOLD' AND status = 'SUCCESS' ORDER BY load_id DESC);
    DECLARE @g TABLE (ord INT IDENTITY(1,1), gate_id VARCHAR(4), check_text NVARCHAR(200), expected VARCHAR(40), actual VARCHAR(40));
    INSERT @g (gate_id, check_text, expected, actual)
    SELECT 'G1', N'rows: silver.person = gold.dim_person', CAST((SELECT COUNT(*) FROM silver.person) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.dim_person) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.blood_test = gold.fact_blood_test', CAST((SELECT COUNT(*) FROM silver.blood_test) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_blood_test) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.watch_day = gold.fact_watch_day', CAST((SELECT COUNT(*) FROM silver.watch_day) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_watch_day) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: silver.outcome = gold.fact_outcome', CAST((SELECT COUNT(*) FROM silver.outcome) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.fact_outcome) AS VARCHAR(40))
    UNION ALL SELECT 'G1', N'rows: gold.dim_person = gold.person_summary', CAST((SELECT COUNT(*) FROM gold.dim_person) AS VARCHAR(40)), CAST((SELECT COUNT(*) FROM gold.person_summary) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'sum of blood test values: Silver = Gold', CAST((SELECT SUM(value) FROM silver.blood_test) AS VARCHAR(40)), CAST((SELECT SUM(value) FROM gold.fact_blood_test) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'sum of steps: Silver = Gold', CAST((SELECT SUM(CAST(steps AS BIGINT)) FROM silver.watch_day) AS VARCHAR(40)), CAST((SELECT SUM(CAST(steps AS BIGINT)) FROM gold.fact_watch_day) AS VARCHAR(40))
    UNION ALL SELECT 'G2', N'number of deaths: Silver = Gold', CAST((SELECT SUM(CAST(died AS INT)) FROM silver.outcome) AS VARCHAR(40)), CAST((SELECT SUM(CAST(died AS INT)) FROM gold.fact_outcome) AS VARCHAR(40))
    UNION ALL SELECT 'G3', N'every foreign key is enabled and trusted', '0', CAST((SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id = SCHEMA_ID('gold') AND (is_disabled = 1 OR is_not_trusted = 1)) AS VARCHAR(40))
    UNION ALL SELECT 'G4', N'every blood test falls in exactly one guideline level', '0', CAST(
        (SELECT COUNT(*) FROM silver.blood_test b WHERE (SELECT COUNT(*) FROM silver.guideline g WHERE g.measure = b.test AND (g.low IS NULL OR b.value >= g.low) AND (g.high IS NULL OR b.value < g.high)) <> 1) AS VARCHAR(40))
    UNION ALL SELECT 'G5', N'summary average steps recomputed from the facts (people with 3+ full days)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary s JOIN (SELECT person_key, CAST(ROUND(AVG(CAST(steps AS FLOAT)), 0) AS INT) AS a FROM gold.fact_watch_day WHERE full_day = 1
                                                          GROUP BY person_key HAVING COUNT(*) >= 3) f ON f.person_key = s.person_key WHERE ISNULL(s.avg_steps, -1) <> f.a) AS VARCHAR(40))
    UNION ALL SELECT 'G6', N'hidden high sugar follows rule H1 (diabetes range and told no)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary WHERE ISNULL(hidden_high_sugar, 0) <> IIF(sugar_hba1c >= 6.5 AND told_diabetes = 'no', 1, 0)) AS VARCHAR(40))
    UNION ALL SELECT 'G6', N'hidden high cholesterol follows rule H2 (high and told no)', '0', CAST(
        (SELECT COUNT(*) FROM gold.person_summary WHERE ISNULL(hidden_high_cholesterol, 0) <> IIF(cholesterol >= 240 AND told_high_cholesterol = 'no', 1, 0)) AS VARCHAR(40));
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
-- CUBE: hidden problems by age group and sex (NHANES adults with the test and an answer)
CREATE OR ALTER VIEW gold.vw_hidden_by_age_sex AS
SELECT CASE WHEN GROUPING(age_group) = 1 THEN 'all ages' ELSE age_group END AS age_group,
       CASE WHEN GROUPING(sex) = 1 THEN 'all' ELSE sex END AS sex,
       SUM(IIF(hidden_high_sugar IS NOT NULL, 1, 0)) AS sugar_tested,
       SUM(CAST(hidden_high_sugar AS INT)) AS hidden_high_sugar,
       CAST(100.0 * SUM(CAST(hidden_high_sugar AS INT)) / NULLIF(SUM(IIF(hidden_high_sugar IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_sugar_pct,
       SUM(IIF(hidden_high_cholesterol IS NOT NULL, 1, 0)) AS cholesterol_tested,
       SUM(CAST(hidden_high_cholesterol AS INT)) AS hidden_high_cholesterol,
       CAST(100.0 * SUM(CAST(hidden_high_cholesterol AS INT)) / NULLIF(SUM(IIF(hidden_high_cholesterol IS NOT NULL, 1, 0)), 0) AS DECIMAL(4,1)) AS hidden_cholesterol_pct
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
