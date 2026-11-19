-- PulseBridge Simple, Silver: 5 clean tables with plain column names, loaded in ONE transaction (Lab 4).
--   person      one row per person (NHANES adults 20-79 and the Fitbit users)
--   blood_test  one row per person and test (sugar_hba1c, cholesterol)
--   watch_day   one row per person and day the watch was worn (steps, sleep, hours worn, full day or not)
--   outcome     one row per NHANES person linked to the death records (alive or died by 2019)
--   guideline   what counts as normal, with its source
-- plus reject_log: every rejected row with its rule and reason. Rules are in meta.cleaning_rule; the code cites them.
USE pulsebridge_simple;
GO
DROP TABLE IF EXISTS silver.person, silver.blood_test, silver.watch_day, silver.outcome, silver.guideline, silver.reject_log;
GO
CREATE TABLE silver.person (
    person_id             VARCHAR(20)  NOT NULL PRIMARY KEY,   -- NHANES-73557, FITBIT-1503960366
    dataset               VARCHAR(10)  NOT NULL,               -- NHANES or FITBIT
    original_id           VARCHAR(20)  NOT NULL,               -- SEQN or Fitbit Id, as in Bronze
    age                   TINYINT      NULL,                   -- years (NHANES only)
    sex                   VARCHAR(6)   NULL,                   -- male / female (NHANES only)
    told_diabetes         BIT          NULL,                   -- 1 a doctor said diabetes, 0 no, NULL unknown
    told_high_cholesterol BIT          NULL,                   -- 1 a doctor said high cholesterol, 0 no, NULL unknown
    batch_id              UNIQUEIDENTIFIER NOT NULL,
    loaded_at             DATETIME2(0) NOT NULL DEFAULT SYSDATETIME() );
CREATE TABLE silver.blood_test (
    person_id  VARCHAR(20)  NOT NULL,
    test       VARCHAR(12)  NOT NULL,                          -- sugar_hba1c or cholesterol
    value      DECIMAL(6,1) NOT NULL,
    unit       VARCHAR(6)   NOT NULL,                          -- % or mg/dL
    batch_id   UNIQUEIDENTIFIER NOT NULL,
    loaded_at  DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT pk_blood_test PRIMARY KEY (person_id, test) );
CREATE TABLE silver.watch_day (
    person_id     VARCHAR(20)  NOT NULL,
    day_no        TINYINT      NOT NULL,                       -- 1st, 2nd ... day of wear
    activity_date DATE         NULL,                           -- Fitbit only (NHANES gives no dates)
    weekday       VARCHAR(9)   NOT NULL,                       -- Sunday ... Saturday
    steps         INT          NOT NULL,
    sleep_hours   DECIMAL(4,1) NULL,
    worn_hours    DECIMAL(4,1) NULL,                           -- NHANES only
    full_day      BIT          NOT NULL,                       -- 1 = a complete day the watch was really worn
    batch_id      UNIQUEIDENTIFIER NOT NULL,
    loaded_at     DATETIME2(0) NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT pk_watch_day PRIMARY KEY (person_id, day_no) );
CREATE TABLE silver.outcome (
    person_id       VARCHAR(20)  NOT NULL PRIMARY KEY,
    died            BIT          NOT NULL,                     -- 1 died by 31 Dec 2019, 0 alive
    months_followed SMALLINT     NOT NULL,                     -- months from the exam to death or to the end of 2019
    batch_id        UNIQUEIDENTIFIER NOT NULL,
    loaded_at       DATETIME2(0) NOT NULL DEFAULT SYSDATETIME() );
CREATE TABLE silver.guideline (
    guideline_id TINYINT      NOT NULL PRIMARY KEY,
    measure      VARCHAR(12)  NOT NULL,                        -- sugar_hba1c, cholesterol, steps, sleep_hours
    level        VARCHAR(16)  NOT NULL,                        -- normal, prediabetes, diabetes, ...
    low          DECIMAL(8,1) NULL,                            -- the level starts here (inclusive); NULL = no lower limit
    high         DECIMAL(8,1) NULL,                            -- and ends below this; NULL = no upper limit
    unit         VARCHAR(16)  NOT NULL,
    age_from     TINYINT      NULL,
    age_to       TINYINT      NULL,
    meaning      VARCHAR(200) NOT NULL,
    source       VARCHAR(300) NOT NULL,
    batch_id     UNIQUEIDENTIFIER NOT NULL );
CREATE TABLE silver.reject_log (
    reject_id    INT IDENTITY(1,1) PRIMARY KEY,
    batch_id     UNIQUEIDENTIFIER NOT NULL,
    bronze_table VARCHAR(40)  NOT NULL,
    record_key   VARCHAR(60)  NOT NULL,
    rule_id      VARCHAR(4)   NOT NULL,
    reason       VARCHAR(100) NOT NULL,
    raw_value    VARCHAR(100) NULL );
GO

CREATE OR ALTER PROCEDURE silver.load_silver @force_fail BIT = 0     -- 1 = stop on purpose after person and blood_test (rollback demo)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @batch UNIQUEIDENTIFIER = NEWID(), @t0 DATETIME2(0) = SYSDATETIME(), @n INT, @msg NVARCHAR(400);
    -- events go to a table variable first: a ROLLBACK does not erase a table variable, so a failed run still shows how far it got
    DECLARE @ev TABLE (step_no INT IDENTITY(1,1), table_name VARCHAR(60), action VARCHAR(20), rule_id VARCHAR(4), rows_count INT, detail NVARCHAR(300));
    BEGIN TRY
        IF EXISTS (SELECT 1 FROM audit.load_log WHERE layer = 'BRONZE' AND batch_id = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'BRONZE' ORDER BY load_id DESC) AND status <> 'SUCCESS')
            THROW 50010, 'The latest Bronze load did not succeed: Silver is not loaded', 1;
        BEGIN TRAN;
        TRUNCATE TABLE silver.person; TRUNCATE TABLE silver.blood_test; TRUNCATE TABLE silver.watch_day;
        TRUNCATE TABLE silver.outcome; TRUNCATE TABLE silver.guideline; TRUNCATE TABLE silver.reject_log;
        INSERT @ev VALUES ('silver.*', 'EMPTY', NULL, 0, N'all Silver tables emptied (one transaction from here to COMMIT)');

        ------------------------------------------------------------------ person
        INSERT silver.person (person_id, dataset, original_id, age, sex, told_diabetes, told_high_cholesterol, batch_id)
        SELECT CONCAT('NHANES-', p.SEQN), 'NHANES', p.SEQN, CAST(p.RIDAGEYR AS TINYINT),
               CASE p.RIAGENDR WHEN '1' THEN 'male' WHEN '2' THEN 'female' END,
               CASE d.DIQ010 WHEN '1' THEN 1 WHEN '2' THEN 0 WHEN '3' THEN 0 END,
               CASE c.BPQ080 WHEN '1' THEN 1 WHEN '2' THEN 0 END, @batch
        FROM bronze.cdc_people p
        LEFT JOIN bronze.cdc_diabetes_question d ON d.SEQN = p.SEQN
        LEFT JOIN bronze.cdc_cholesterol_question c ON c.SEQN = p.SEQN
        WHERE TRY_CONVERT(INT, p.SEQN) IS NOT NULL AND TRY_CONVERT(INT, p.RIDAGEYR) BETWEEN 20 AND 79;
        INSERT @ev VALUES ('silver.person', 'LOAD', 'P1', @@ROWCOUNT, N'NHANES adults 20-79, person_id = NHANES-<SEQN>');
        INSERT @ev SELECT 'silver.person', 'SCOPE', 'P2', COUNT(*), N'NHANES people younger than 20 or 80 and older: counted, not loaded'
                   FROM bronze.cdc_people WHERE TRY_CONVERT(INT, RIDAGEYR) NOT BETWEEN 20 AND 79;
        INSERT @ev SELECT 'silver.person', 'CLEAN', 'P3', COUNT(*), N'sex codes 1/2 written as male/female' FROM silver.person WHERE dataset = 'NHANES';
        INSERT @ev SELECT 'silver.person', 'CLEAN', 'P4', SUM(IIF(told_diabetes IS NULL, 1, 0)),
                          N'told_diabetes: rows left unknown (refused, don''t know or not asked); 3 borderline = no' FROM silver.person WHERE dataset = 'NHANES';
        INSERT @ev SELECT 'silver.person', 'CLEAN', 'P5', SUM(IIF(told_high_cholesterol IS NULL, 1, 0)),
                          N'told_high_cholesterol: rows left unknown (refused, don''t know or not asked)' FROM silver.person WHERE dataset = 'NHANES';
        INSERT silver.person (person_id, dataset, original_id, batch_id)
        SELECT DISTINCT CONCAT('FITBIT-', Id), 'FITBIT', Id, @batch FROM bronze.fitbit_daily_steps;
        INSERT @ev VALUES ('silver.person', 'LOAD', 'P1', @@ROWCOUNT, N'Fitbit users, person_id = FITBIT-<Id>; age, sex and doctor answers are not in this source');

        ------------------------------------------------------------------ blood_test
        DECLARE @tests TABLE (bronze_table VARCHAR(40), test VARCHAR(12), unit VARCHAR(6), low DECIMAL(6,1), high DECIMAL(6,1));
        INSERT @tests VALUES ('cdc_sugar_test', 'sugar_hba1c', '%', 2, 20), ('cdc_cholesterol_test', 'cholesterol', 'mg/dL', 20, 1500);
        DECLARE @raw TABLE (bronze_table VARCHAR(40), SEQN VARCHAR(20), raw_value VARCHAR(20));
        INSERT @raw SELECT 'cdc_sugar_test', SEQN, LBXGH FROM bronze.cdc_sugar_test;
        INSERT @raw SELECT 'cdc_cholesterol_test', SEQN, LBXTC FROM bronze.cdc_cholesterol_test;
        INSERT silver.reject_log (batch_id, bronze_table, record_key, rule_id, reason, raw_value)
        SELECT @batch, r.bronze_table, r.SEQN, 'T2', IIF(TRY_CONVERT(DECIMAL(6,1), r.raw_value) IS NULL, 'not a number', 'outside the plausible range'), r.raw_value
        FROM @raw r JOIN @tests t ON t.bronze_table = r.bronze_table
        WHERE NULLIF(r.raw_value, '') IS NOT NULL AND EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', r.SEQN))
          AND ISNULL(TRY_CONVERT(DECIMAL(6,1), r.raw_value), -1) NOT BETWEEN t.low AND t.high;
        INSERT @ev VALUES ('silver.blood_test', 'REJECT', 'T2', @@ROWCOUNT, N'results that are not a number or outside the plausible range');
        INSERT silver.blood_test (person_id, test, value, unit, batch_id)
        SELECT CONCAT('NHANES-', r.SEQN), t.test, TRY_CONVERT(DECIMAL(6,1), r.raw_value), t.unit, @batch
        FROM @raw r JOIN @tests t ON t.bronze_table = r.bronze_table
        WHERE NULLIF(r.raw_value, '') IS NOT NULL AND EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', r.SEQN))
          AND TRY_CONVERT(DECIMAL(6,1), r.raw_value) BETWEEN t.low AND t.high;
        INSERT @ev VALUES ('silver.blood_test', 'LOAD', 'T2', @@ROWCOUNT, N'sugar and cholesterol results of study people');
        INSERT @ev SELECT 'silver.blood_test', 'CLEAN', 'T1', COUNT(*), N'blank results = not tested: no row' FROM @raw WHERE NULLIF(raw_value, '') IS NULL;
        INSERT @ev SELECT 'silver.blood_test', 'SCOPE', 'K1', COUNT(*), N'results of people outside the study: counted, not loaded'
                   FROM @raw r WHERE NULLIF(r.raw_value, '') IS NOT NULL AND NOT EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', r.SEQN));

        IF @force_fail = 1 THROW 50099, 'Forced failure (demo): person and blood_test are loaded, nothing is committed yet', 1;

        ------------------------------------------------------------------ watch_day: NHANES (PhysioNet steps + CDC wear and sleep)
        INSERT silver.watch_day (person_id, day_no, activity_date, weekday, steps, sleep_hours, worn_hours, full_day, batch_id)
        SELECT CONCAT('NHANES-', s.SEQN), CAST(s.PAXDAYM AS TINYINT), NULL,
               CASE w.PAXDAYWD WHEN '1' THEN 'Sunday' WHEN '2' THEN 'Monday' WHEN '3' THEN 'Tuesday' WHEN '4' THEN 'Wednesday'
                               WHEN '5' THEN 'Thursday' WHEN '6' THEN 'Friday' WHEN '7' THEN 'Saturday' END,
               CAST(s.steps AS INT),
               CAST(ROUND(CAST(w.PAXSWMD AS INT) / 60.0, 1) AS DECIMAL(4,1)),
               CAST(ROUND((CAST(w.PAXWWMD AS INT) + CAST(w.PAXSWMD AS INT)) / 60.0, 1) AS DECIMAL(4,1)),
               CAST(IIF(CAST(s.PAXDAYM AS INT) BETWEEN 2 AND 8 AND CAST(w.PAXWWMD AS INT) + CAST(w.PAXSWMD AS INT) >= 1368
                        AND CAST(w.PAXWWMD AS INT) >= 600 AND CAST(w.PAXQFD AS INT) <= 10, 1, 0) AS BIT), @batch
        FROM bronze.physionet_daily_steps s
        JOIN bronze.cdc_watch_days w ON w.SEQN = s.SEQN AND w.PAXDAYD = s.PAXDAYM
        WHERE EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', s.SEQN));
        INSERT @ev VALUES ('silver.watch_day', 'LOAD', 'W1', @@ROWCOUNT, N'NHANES days: PhysioNet steps joined to CDC wear and sleep minutes');
        INSERT @ev SELECT 'silver.watch_day', 'CLEAN', 'W6', COUNT(*), N'minutes turned into hours (sleep_hours, worn_hours)' FROM silver.watch_day WHERE person_id LIKE 'NHANES-%';
        INSERT @ev SELECT 'silver.watch_day', 'CLEAN', 'W2', SUM(CAST(full_day AS INT)), N'NHANES full days (day 2-8, worn 95 % of the day, 10 hours awake, few flags)'
                   FROM silver.watch_day WHERE person_id LIKE 'NHANES-%';
        INSERT @ev SELECT 'silver.watch_day', 'SCOPE', 'K1', COUNT(*), N'NHANES days of people outside the study: counted, not loaded'
                   FROM bronze.physionet_daily_steps s WHERE NOT EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', s.SEQN));

        ------------------------------------------------------------------ watch_day: Fitbit (dedup, dates, sleep)
        WITH steps AS (
            SELECT Id, TRY_PARSE(ActivityDate AS DATE USING 'en-US') AS d, CAST(TotalSteps AS INT) AS steps,
                   ROW_NUMBER() OVER (PARTITION BY Id, ActivityDate ORDER BY export_file DESC) AS version
            FROM bronze.fitbit_daily_steps),
        sleep AS (
            SELECT DISTINCT Id, TRY_PARSE(SleepDay AS DATETIME USING 'en-US') AS night, CAST(TotalMinutesAsleep AS INT) AS minutes
            FROM bronze.fitbit_sleep)
        INSERT silver.watch_day (person_id, day_no, activity_date, weekday, steps, sleep_hours, worn_hours, full_day, batch_id)
        SELECT CONCAT('FITBIT-', s.Id), ROW_NUMBER() OVER (PARTITION BY s.Id ORDER BY s.d), s.d, DATENAME(WEEKDAY, s.d), s.steps,
               CAST(ROUND(sl.minutes / 60.0, 1) AS DECIMAL(4,1)), NULL, CAST(IIF(s.steps > 0, 1, 0) AS BIT), @batch
        FROM steps s LEFT JOIN sleep sl ON sl.Id = s.Id AND CAST(sl.night AS DATE) = s.d
        WHERE s.version = 1;
        INSERT @ev VALUES ('silver.watch_day', 'LOAD', 'W3', @@ROWCOUNT, N'Fitbit days; a day with 0 steps is full_day = 0 (watch not worn)');
        INSERT @ev SELECT 'silver.watch_day', 'DEDUP', 'W4', COUNT(*) - COUNT(DISTINCT CONCAT(Id, '|', ActivityDate)),
                          N'Fitbit days found in both exports: the older (cut short) copy is dropped' FROM bronze.fitbit_daily_steps;
        INSERT @ev SELECT 'silver.watch_day', 'DEDUP', 'W5', (SELECT COUNT(*) FROM bronze.fitbit_sleep) - COUNT(*),
                          N'Fitbit sleep rows that were exact copies: kept once'
                   FROM (SELECT DISTINCT Id, SleepDay, TotalMinutesAsleep FROM bronze.fitbit_sleep) x;

        ------------------------------------------------------------------ outcome
        INSERT silver.reject_log (batch_id, bronze_table, record_key, rule_id, reason, raw_value)
        SELECT @batch, 'nchs_deaths', n.SEQN, 'O2',
               IIF(n.MORTSTAT NOT IN ('0', '1'), 'died is not 0 or 1', 'no months from the exam (PERMTH_EXM = .): the person skipped the exam'),
               CONCAT('MORTSTAT=', n.MORTSTAT, ' PERMTH_EXM=', n.PERMTH_EXM)
        FROM bronze.nchs_deaths n
        WHERE n.ELIGSTAT = '1' AND EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', n.SEQN))
          AND (n.MORTSTAT NOT IN ('0', '1') OR TRY_CONVERT(SMALLINT, n.PERMTH_EXM) IS NULL);
        INSERT @ev VALUES ('silver.outcome', 'REJECT', 'O2', @@ROWCOUNT, N'linked people whose death fields cannot be read');
        INSERT silver.outcome (person_id, died, months_followed, batch_id)
        SELECT CONCAT('NHANES-', n.SEQN), CAST(n.MORTSTAT AS BIT), CAST(n.PERMTH_EXM AS SMALLINT), @batch
        FROM bronze.nchs_deaths n
        WHERE n.ELIGSTAT = '1' AND EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', n.SEQN))
          AND n.MORTSTAT IN ('0', '1') AND TRY_CONVERT(SMALLINT, n.PERMTH_EXM) IS NOT NULL;
        INSERT @ev VALUES ('silver.outcome', 'LOAD', 'O2', @@ROWCOUNT, N'study people linked to the death records');
        INSERT @ev SELECT 'silver.outcome', 'SCOPE', 'O1', COUNT(*), N'study people not linked to the death records (ELIGSTAT not 1)'
                   FROM bronze.nchs_deaths n WHERE ISNULL(n.ELIGSTAT, '') <> '1' AND EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = CONCAT('NHANES-', n.SEQN));

        ------------------------------------------------------------------ guideline
        INSERT silver.guideline (guideline_id, measure, level, low, high, unit, age_from, age_to, meaning, source, batch_id)
        SELECT ROW_NUMBER() OVER (ORDER BY (SELECT NULL)), measure, level, TRY_CONVERT(DECIMAL(8,1), NULLIF(low, '')), TRY_CONVERT(DECIMAL(8,1), NULLIF(high, '')),
               unit, TRY_CONVERT(TINYINT, NULLIF(age_from, '')), TRY_CONVERT(TINYINT, NULLIF(age_to, '')), meaning, source, @batch
        FROM bronze.guidelines;
        INSERT @ev VALUES ('silver.guideline', 'LOAD', NULL, @@ROWCOUNT, N'guideline levels with their sources, numbers typed');

        COMMIT;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        SELECT @batch, 'SILVER', step_no, table_name, action, rule_id, rows_count, detail, 'SUCCESS' FROM @ev;
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        SELECT @batch, 'SILVER', t, n, 'SUCCESS', 'one transaction, committed', @t0, SYSDATETIME()
        FROM (VALUES ('silver.person', (SELECT COUNT(*) FROM silver.person)), ('silver.blood_test', (SELECT COUNT(*) FROM silver.blood_test)),
                     ('silver.watch_day', (SELECT COUNT(*) FROM silver.watch_day)), ('silver.outcome', (SELECT COUNT(*) FROM silver.outcome)),
                     ('silver.guideline', (SELECT COUNT(*) FROM silver.guideline)), ('silver.reject_log', (SELECT COUNT(*) FROM silver.reject_log))) v(t, n);
        SELECT table_name, rows_loaded, status FROM audit.load_log WHERE batch_id = @batch ORDER BY load_id;
    END TRY
    BEGIN CATCH
        SET @msg = ERROR_MESSAGE();
        IF @@TRANCOUNT > 0 ROLLBACK;                       -- 1) undo everything of this run
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)   -- 2) keep the evidence
        SELECT @batch, 'SILVER', step_no, table_name, action, rule_id, rows_count, detail, 'ROLLED_BACK' FROM @ev;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        VALUES (@batch, 'SILVER', (SELECT ISNULL(MAX(step_no), 0) + 1 FROM @ev), 'silver.*', 'ROLLBACK', NULL, NULL, LEFT(@msg, 300), 'FAILED');
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        VALUES (@batch, 'SILVER', 'silver.load_silver', NULL, 'FAILED', LEFT(@msg, 400), @t0, SYSDATETIME());
        THROW;                                             -- 3) tell the caller
    END CATCH
END;
GO

-- Reconciliation: every Bronze row is in Silver or counted with its reason. balance must be 0.
CREATE OR ALTER VIEW audit.vw_reconciliation AS
WITH study AS (SELECT original_id AS SEQN FROM silver.person WHERE dataset = 'NHANES'),
r AS (
    SELECT 1 AS ord, 'cdc_people' AS bronze_table, 'silver.person (NHANES)' AS silver_table,
           (SELECT COUNT(*) FROM bronze.cdc_people) AS bronze_rows,
           (SELECT COUNT(*) FROM silver.person WHERE dataset = 'NHANES') AS silver_rows,
           0 AS not_applicable,
           (SELECT COUNT(*) FROM bronze.cdc_people WHERE TRY_CONVERT(INT, RIDAGEYR) NOT BETWEEN 20 AND 79) AS out_of_study,
           0 AS duplicates, 0 AS rejected, 'not applicable = -' AS not_applicable_means
    UNION ALL SELECT 2, 'cdc_sugar_test', 'silver.blood_test (sugar)', (SELECT COUNT(*) FROM bronze.cdc_sugar_test),
           (SELECT COUNT(*) FROM silver.blood_test WHERE test = 'sugar_hba1c'),
           (SELECT COUNT(*) FROM bronze.cdc_sugar_test WHERE NULLIF(LBXGH, '') IS NULL),
           (SELECT COUNT(*) FROM bronze.cdc_sugar_test b WHERE NULLIF(LBXGH, '') IS NOT NULL AND b.SEQN NOT IN (SELECT SEQN FROM study)),
           0, (SELECT COUNT(*) FROM silver.reject_log WHERE bronze_table = 'cdc_sugar_test'), 'blank result = not tested'
    UNION ALL SELECT 3, 'cdc_cholesterol_test', 'silver.blood_test (cholesterol)', (SELECT COUNT(*) FROM bronze.cdc_cholesterol_test),
           (SELECT COUNT(*) FROM silver.blood_test WHERE test = 'cholesterol'),
           (SELECT COUNT(*) FROM bronze.cdc_cholesterol_test WHERE NULLIF(LBXTC, '') IS NULL),
           (SELECT COUNT(*) FROM bronze.cdc_cholesterol_test b WHERE NULLIF(LBXTC, '') IS NOT NULL AND b.SEQN NOT IN (SELECT SEQN FROM study)),
           0, (SELECT COUNT(*) FROM silver.reject_log WHERE bronze_table = 'cdc_cholesterol_test'), 'blank result = not tested'
    UNION ALL SELECT 4, 'cdc_diabetes_question', 'silver.person.told_diabetes', (SELECT COUNT(*) FROM bronze.cdc_diabetes_question),
           (SELECT COUNT(*) FROM bronze.cdc_diabetes_question WHERE SEQN IN (SELECT SEQN FROM study)), 0,
           (SELECT COUNT(*) FROM bronze.cdc_diabetes_question WHERE SEQN NOT IN (SELECT SEQN FROM study)), 0, 0, 'answers of study people become told_diabetes'
    UNION ALL SELECT 5, 'cdc_cholesterol_question', 'silver.person.told_high_cholesterol', (SELECT COUNT(*) FROM bronze.cdc_cholesterol_question),
           (SELECT COUNT(*) FROM bronze.cdc_cholesterol_question WHERE SEQN IN (SELECT SEQN FROM study)), 0,
           (SELECT COUNT(*) FROM bronze.cdc_cholesterol_question WHERE SEQN NOT IN (SELECT SEQN FROM study)), 0, 0, 'answers of study people become told_high_cholesterol'
    UNION ALL SELECT 6, 'physionet_daily_steps', 'silver.watch_day (NHANES)', (SELECT COUNT(*) FROM bronze.physionet_daily_steps),
           (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%'),
           (SELECT COUNT(*) FROM bronze.physionet_daily_steps s WHERE s.SEQN IN (SELECT SEQN FROM study)
              AND NOT EXISTS (SELECT 1 FROM bronze.cdc_watch_days w WHERE w.SEQN = s.SEQN AND w.PAXDAYD = s.PAXDAYM)),
           (SELECT COUNT(*) FROM bronze.physionet_daily_steps WHERE SEQN NOT IN (SELECT SEQN FROM study)), 0, 0, 'day with no CDC wear row'
    UNION ALL SELECT 7, 'cdc_watch_days', 'silver.watch_day (NHANES)', (SELECT COUNT(*) FROM bronze.cdc_watch_days),
           (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'NHANES-%'),
           (SELECT COUNT(*) FROM bronze.cdc_watch_days w WHERE w.SEQN IN (SELECT SEQN FROM study)
              AND NOT EXISTS (SELECT 1 FROM bronze.physionet_daily_steps s WHERE s.SEQN = w.SEQN AND s.PAXDAYM = w.PAXDAYD)),
           (SELECT COUNT(*) FROM bronze.cdc_watch_days WHERE SEQN NOT IN (SELECT SEQN FROM study)), 0, 0, 'day with no PhysioNet steps row'
    UNION ALL SELECT 8, 'nchs_deaths', 'silver.outcome', (SELECT COUNT(*) FROM bronze.nchs_deaths),
           (SELECT COUNT(*) FROM silver.outcome),
           (SELECT COUNT(*) FROM bronze.nchs_deaths WHERE ISNULL(ELIGSTAT, '') <> '1' AND SEQN IN (SELECT SEQN FROM study)),
           (SELECT COUNT(*) FROM bronze.nchs_deaths WHERE SEQN NOT IN (SELECT SEQN FROM study)), 0,
           (SELECT COUNT(*) FROM silver.reject_log WHERE bronze_table = 'nchs_deaths'), 'not linked to the death records (ELIGSTAT not 1)'
    UNION ALL SELECT 9, 'fitbit_daily_steps', 'silver.watch_day (Fitbit)', (SELECT COUNT(*) FROM bronze.fitbit_daily_steps),
           (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'FITBIT-%'), 0, 0,
           (SELECT COUNT(*) - COUNT(DISTINCT CONCAT(Id, '|', ActivityDate)) FROM bronze.fitbit_daily_steps), 0, 'not applicable = -'
    UNION ALL SELECT 10, 'fitbit_sleep', 'silver.watch_day.sleep_hours (Fitbit)', (SELECT COUNT(*) FROM bronze.fitbit_sleep),
           (SELECT COUNT(*) FROM silver.watch_day WHERE person_id LIKE 'FITBIT-%' AND sleep_hours IS NOT NULL),
           (SELECT COUNT(*) FROM (SELECT DISTINCT Id, SleepDay, TotalMinutesAsleep FROM bronze.fitbit_sleep) s
              WHERE NOT EXISTS (SELECT 1 FROM silver.watch_day w WHERE w.person_id = CONCAT('FITBIT-', s.Id)
                                AND w.activity_date = CAST(TRY_PARSE(s.SleepDay AS DATETIME USING 'en-US') AS DATE))), 0,
           (SELECT COUNT(*) FROM bronze.fitbit_sleep) - (SELECT COUNT(*) FROM (SELECT DISTINCT Id, SleepDay, TotalMinutesAsleep FROM bronze.fitbit_sleep) x), 0,
           'night with no Fitbit step day'
    UNION ALL SELECT 11, 'guidelines', 'silver.guideline', (SELECT COUNT(*) FROM bronze.guidelines), (SELECT COUNT(*) FROM silver.guideline), 0, 0, 0, 0, 'not applicable = -')
SELECT ord, bronze_table, silver_table, bronze_rows, silver_rows, not_applicable, out_of_study, duplicates, rejected,
       bronze_rows - silver_rows - not_applicable - out_of_study - duplicates - rejected AS balance, not_applicable_means
FROM r;
GO

-- Silver quality gates: recomputed from the tables; a failed blocking gate stops the run.
CREATE OR ALTER PROCEDURE audit.run_silver_gates
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @batch UNIQUEIDENTIFIER = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'SILVER' AND status = 'SUCCESS' ORDER BY load_id DESC);
    DECLARE @g TABLE (ord INT IDENTITY(1,1), gate_id VARCHAR(4), check_text NVARCHAR(200), expected VARCHAR(40), actual VARCHAR(40));
    INSERT @g (gate_id, check_text, expected, actual)
    SELECT 'S1', N'no duplicate keys (person, test, day, outcome)', '0', CAST(
        (SELECT COUNT(*) - COUNT(DISTINCT person_id) FROM silver.person) + (SELECT COUNT(*) - COUNT(DISTINCT CONCAT(person_id, test)) FROM silver.blood_test)
      + (SELECT COUNT(*) - COUNT(DISTINCT CONCAT(person_id, '|', day_no)) FROM silver.watch_day) + (SELECT COUNT(*) - COUNT(DISTINCT person_id) FROM silver.outcome) AS VARCHAR(40))
    UNION ALL SELECT 'S2', N'every test, watch day and outcome belongs to a person in silver.person', '0', CAST(
        (SELECT COUNT(*) FROM silver.blood_test t WHERE NOT EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = t.person_id))
      + (SELECT COUNT(*) FROM silver.watch_day t WHERE NOT EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = t.person_id))
      + (SELECT COUNT(*) FROM silver.outcome t WHERE NOT EXISTS (SELECT 1 FROM silver.person p WHERE p.person_id = t.person_id)) AS VARCHAR(40))
    UNION ALL SELECT 'S3', N'codes are words from the allowed list (dataset, sex, test, weekday)', '0', CAST(
        (SELECT COUNT(*) FROM silver.person WHERE dataset NOT IN ('NHANES', 'FITBIT') OR (dataset = 'NHANES' AND ISNULL(sex, '') NOT IN ('male', 'female')))
      + (SELECT COUNT(*) FROM silver.blood_test WHERE test NOT IN ('sugar_hba1c', 'cholesterol'))
      + (SELECT COUNT(*) FROM silver.watch_day WHERE weekday NOT IN ('Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday')) AS VARCHAR(40))
    UNION ALL SELECT 'S4', N'numbers inside their ranges (age 20-79, HbA1c 2-20, cholesterol 20-1500, steps >= 0, hours 0-24)', '0', CAST(
        (SELECT COUNT(*) FROM silver.person WHERE dataset = 'NHANES' AND age NOT BETWEEN 20 AND 79)
      + (SELECT COUNT(*) FROM silver.blood_test WHERE (test = 'sugar_hba1c' AND value NOT BETWEEN 2 AND 20) OR (test = 'cholesterol' AND value NOT BETWEEN 20 AND 1500))
      + (SELECT COUNT(*) FROM silver.watch_day WHERE steps < 0 OR sleep_hours NOT BETWEEN 0 AND 24 OR worn_hours NOT BETWEEN 0 AND 24) AS VARCHAR(40))
    UNION ALL SELECT 'S5', N'full_day recomputed from Bronze agrees with Silver (rule W2)', '0', CAST(
        (SELECT COUNT(*) FROM silver.watch_day d JOIN bronze.cdc_watch_days w ON CONCAT('NHANES-', w.SEQN) = d.person_id AND CAST(w.PAXDAYD AS TINYINT) = d.day_no
         WHERE d.full_day <> IIF(d.day_no BETWEEN 2 AND 8 AND CAST(w.PAXWWMD AS INT) + CAST(w.PAXSWMD AS INT) >= 1368 AND CAST(w.PAXWWMD AS INT) >= 600
                                 AND CAST(w.PAXQFD AS INT) <= 10, 1, 0)) AS VARCHAR(40))
    UNION ALL SELECT 'S6', N'the weekday in PhysioNet equals the weekday in CDC for every NHANES day (two sources agree)', '0', CAST(
        (SELECT COUNT(*) FROM bronze.physionet_daily_steps s JOIN bronze.cdc_watch_days w ON w.SEQN = s.SEQN AND w.PAXDAYD = s.PAXDAYM WHERE s.PAXDAYWM <> w.PAXDAYWD) AS VARCHAR(40))
    UNION ALL SELECT 'S7', N'every rejected row has a rule and a reason', '0', CAST(
        (SELECT COUNT(*) FROM silver.reject_log r WHERE r.reason = '' OR NOT EXISTS (SELECT 1 FROM meta.cleaning_rule c WHERE c.rule_id = r.rule_id)) AS VARCHAR(40))
    UNION ALL SELECT 'S8', CONCAT(N'reconciliation balance = 0: ', bronze_table), '0', CAST(balance AS VARCHAR(40)) FROM audit.vw_reconciliation
    UNION ALL SELECT 'S9', N'every Silver row carries the batch that wrote it', '0', CAST(
        (SELECT COUNT(*) FROM silver.person WHERE batch_id <> @batch) + (SELECT COUNT(*) FROM silver.blood_test WHERE batch_id <> @batch)
      + (SELECT COUNT(*) FROM silver.watch_day WHERE batch_id <> @batch) + (SELECT COUNT(*) FROM silver.outcome WHERE batch_id <> @batch) AS VARCHAR(40));
    INSERT audit.quality_gate (batch_id, layer, gate_id, check_text, expected, actual, passed)
    SELECT @batch, 'SILVER', gate_id, check_text, expected, actual, IIF(expected = actual, 1, 0) FROM @g ORDER BY ord;
    SELECT gate_id, IIF(expected = actual, 'PASS', 'FAIL') AS result, check_text, expected, actual FROM @g ORDER BY ord;
    IF EXISTS (SELECT 1 FROM @g WHERE expected <> actual) THROW 50020, 'A Silver quality gate failed: see audit.quality_gate', 1;
END;
GO
