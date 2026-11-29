-- PulseBridge, Bronze: the 21 landing files exactly as they are, every column text.
-- Column names are the publishers' own (SEQN, LBXGH, ...); what each one means is in the column descriptions (40_dictionary.sql).
USE pulsebridge;
GO
DROP TABLE IF EXISTS bronze.cdc_people, bronze.cdc_sugar_test, bronze.cdc_fasting_sugar_test, bronze.cdc_cholesterol_test, bronze.cdc_hdl_test,
    bronze.cdc_triglyceride_test, bronze.cdc_kidney_blood_test, bronze.cdc_kidney_urine_test, bronze.cdc_blood_count, bronze.cdc_body,
    bronze.cdc_blood_pressure, bronze.cdc_diabetes_question, bronze.cdc_cholesterol_question, bronze.cdc_bp_cholesterol_questions,
    bronze.cdc_kidney_question, bronze.cdc_food_day, bronze.cdc_watch_days, bronze.physionet_daily_steps, bronze.nchs_deaths,
    bronze.fitbit_daily_steps, bronze.fitbit_sleep, bronze.guidelines;
GO
CREATE TABLE bronze.cdc_people                   (SEQN VARCHAR(20), RIAGENDR VARCHAR(20), RIDAGEYR VARCHAR(20));
CREATE TABLE bronze.cdc_sugar_test               (SEQN VARCHAR(20), LBXGH VARCHAR(20));
CREATE TABLE bronze.cdc_fasting_sugar_test       (SEQN VARCHAR(20), LBXGLU VARCHAR(20));
CREATE TABLE bronze.cdc_cholesterol_test         (SEQN VARCHAR(20), LBXTC VARCHAR(20));
CREATE TABLE bronze.cdc_hdl_test                 (SEQN VARCHAR(20), LBDHDD VARCHAR(20));
CREATE TABLE bronze.cdc_triglyceride_test        (SEQN VARCHAR(20), LBXTR VARCHAR(20), LBDLDL VARCHAR(20));
CREATE TABLE bronze.cdc_kidney_blood_test        (SEQN VARCHAR(20), LBXSCR VARCHAR(20));
CREATE TABLE bronze.cdc_kidney_urine_test        (SEQN VARCHAR(20), URDACT VARCHAR(20));
CREATE TABLE bronze.cdc_blood_count              (SEQN VARCHAR(20), LBXHGB VARCHAR(20));
CREATE TABLE bronze.cdc_body                     (SEQN VARCHAR(20), BMXWT VARCHAR(20), BMXHT VARCHAR(20), BMXBMI VARCHAR(20), BMXWAIST VARCHAR(20));
CREATE TABLE bronze.cdc_blood_pressure           (SEQN VARCHAR(20), BPXSY1 VARCHAR(20), BPXDI1 VARCHAR(20), BPXSY2 VARCHAR(20), BPXDI2 VARCHAR(20),
                                                  BPXSY3 VARCHAR(20), BPXDI3 VARCHAR(20), BPXSY4 VARCHAR(20), BPXDI4 VARCHAR(20));
CREATE TABLE bronze.cdc_diabetes_question        (SEQN VARCHAR(20), DIQ010 VARCHAR(20));
CREATE TABLE bronze.cdc_bp_cholesterol_questions (SEQN VARCHAR(20), BPQ020 VARCHAR(20), BPQ080 VARCHAR(20));
CREATE TABLE bronze.cdc_kidney_question          (SEQN VARCHAR(20), KIQ022 VARCHAR(20));
CREATE TABLE bronze.cdc_food_day                 (SEQN VARCHAR(20), DR1DRSTZ VARCHAR(20), DR1TKCAL VARCHAR(30), DR1TPROT VARCHAR(30), DR1TCARB VARCHAR(30),
                                                  DR1TSUGR VARCHAR(30), DR1TFIBE VARCHAR(30), DR1TTFAT VARCHAR(30), DR1TSFAT VARCHAR(30), DR1TSODI VARCHAR(30));
CREATE TABLE bronze.cdc_watch_days               (SEQN VARCHAR(20), PAXDAYD VARCHAR(20), PAXDAYWD VARCHAR(20), PAXWWMD VARCHAR(20),
                                                  PAXSWMD VARCHAR(20), PAXQFD VARCHAR(20));
CREATE TABLE bronze.physionet_daily_steps        (SEQN VARCHAR(20), PAXDAYM VARCHAR(20), PAXDAYWM VARCHAR(20), steps VARCHAR(20),
                                                  minutes_with_data VARCHAR(20));
CREATE TABLE bronze.nchs_deaths                  (SEQN VARCHAR(20), ELIGSTAT VARCHAR(20), MORTSTAT VARCHAR(20), PERMTH_EXM VARCHAR(20));
CREATE TABLE bronze.fitbit_daily_steps           (Id VARCHAR(20), ActivityDate VARCHAR(20), TotalSteps VARCHAR(20), export_file VARCHAR(60));
CREATE TABLE bronze.fitbit_sleep                 (Id VARCHAR(20), SleepDay VARCHAR(30), TotalMinutesAsleep VARCHAR(20), export_file VARCHAR(60));
CREATE TABLE bronze.guidelines                   (measure VARCHAR(20), level VARCHAR(20), severity VARCHAR(20), sex VARCHAR(20), low VARCHAR(20),
                                                  high VARCHAR(20), unit VARCHAR(20), age_from VARCHAR(20), age_to VARCHAR(20), factor VARCHAR(20),
                                                  meaning VARCHAR(200), source VARCHAR(300));
GO

-- Load every file of meta.landing_file: EMPTY the table, LOAD the CSV, CHECK rows and columns against the manifest.
CREATE OR ALTER PROCEDURE bronze.load_bronze @landing NVARCHAR(260)
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @batch UNIQUEIDENTIFIER = NEWID(), @step INT = 0, @order TINYINT, @file VARCHAR(40), @table VARCHAR(60),
            @sql NVARCHAR(MAX), @n INT, @expected INT, @cols INT, @exp_cols INT, @t0 DATETIME2(0), @msg NVARCHAR(400);
    DECLARE @opts NVARCHAR(200) = N' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'', FIELDQUOTE = ''"'', ROWTERMINATOR = ''0x0a'', TABLOCK)';

    -- the manifest and the CDC codebook counts written by the extract step
    TRUNCATE TABLE audit.extract_manifest;
    SET @sql = N'BULK INSERT audit.extract_manifest FROM ''' + @landing + N'\_manifest.csv''' + @opts;
    EXEC (@sql);
    TRUNCATE TABLE audit.cdc_published;
    SET @sql = N'BULK INSERT audit.cdc_published FROM ''' + @landing + N'\_cdc_published.csv''' + @opts;
    EXEC (@sql);

    DECLARE f CURSOR LOCAL FAST_FORWARD FOR SELECT load_order, landing_file, bronze_table FROM meta.landing_file ORDER BY load_order;
    OPEN f;
    FETCH NEXT FROM f INTO @order, @file, @table;
    WHILE @@FETCH_STATUS = 0
    BEGIN
        SET @t0 = SYSDATETIME();
        EXEC (N'TRUNCATE TABLE ' + @table);
        SET @step += 1;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        VALUES (@batch, 'BRONZE', @step, @table, 'EMPTY', NULL, 0, N'table emptied before the load', 'SUCCESS');

        SET @sql = N'BULK INSERT ' + @table + N' FROM ''' + @landing + N'\' + @file + N'''' + @opts;
        EXEC (@sql);
        SET @sql = N'SELECT @c = COUNT(*) FROM ' + @table;
        EXEC sp_executesql @sql, N'@c INT OUTPUT', @c = @n OUTPUT;
        SET @step += 1;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        VALUES (@batch, 'BRONZE', @step, @table, 'LOAD', 'B1', @n, CONCAT(N'BULK INSERT of ', @file), 'SUCCESS');

        SELECT @expected = row_count, @exp_cols = column_count FROM audit.extract_manifest WHERE landing_file = @file;
        SET @cols = (SELECT COUNT(*) FROM sys.columns WHERE object_id = OBJECT_ID(@table));
        SET @msg = CONCAT(N'rows ', @n, N' (manifest ', @expected, N'), columns ', @cols, N' (manifest ', @exp_cols, N')');
        SET @step += 1;
        INSERT audit.event_log (batch_id, layer, step_no, table_name, action, rule_id, rows_count, detail, status)
        VALUES (@batch, 'BRONZE', @step, @table, 'CHECK', 'B1', @n, @msg, IIF(@n = @expected AND @cols = @exp_cols, 'SUCCESS', 'FAILED'));
        INSERT audit.load_log (batch_id, layer, table_name, rows_loaded, status, message, started_at, ended_at)
        VALUES (@batch, 'BRONZE', @table, @n, IIF(@n = @expected AND @cols = @exp_cols, 'SUCCESS', 'FAILED'), @msg, @t0, SYSDATETIME());
        IF @n <> @expected OR @cols <> @exp_cols
        BEGIN
            SET @msg = CONCAT(@table, N': ', @msg);
            THROW 50001, @msg, 1;
        END;
        FETCH NEXT FROM f INTO @order, @file, @table;
    END;
    CLOSE f; DEALLOCATE f;
    SELECT table_name, rows_loaded, status, message FROM audit.load_log WHERE batch_id = @batch ORDER BY load_id;
END;
GO

-- Publisher check: every count CDC prints in its codebook for our columns, against the same count in Bronze.
CREATE OR ALTER PROCEDURE bronze.check_publisher
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @batch UNIQUEIDENTIFIER = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'BRONZE' ORDER BY load_id DESC);
    DECLARE @file VARCHAR(10), @var VARCHAR(10), @code VARCHAR(20), @desc VARCHAR(60), @pub INT, @n INT, @table SYSNAME, @where NVARCHAR(300), @sql NVARCHAR(MAX);
    DELETE audit.publisher_check WHERE batch_id = @batch;
    DECLARE c CURSOR LOCAL FAST_FORWARD FOR SELECT cdc_file, variable, code, description, published_count FROM audit.cdc_published;
    OPEN c;
    FETCH NEXT FROM c INTO @file, @var, @code, @desc, @pub;
    WHILE @@FETCH_STATUS = 0
    BEGIN
        SET @table = (SELECT bronze_table FROM meta.landing_file WHERE cdc_file = @file);   -- which Bronze table holds this CDC file
        SET @where = CASE
            WHEN @code IN ('.', '< blank >') THEN QUOTENAME(@var) + N' IS NULL OR ' + QUOTENAME(@var) + N' = '''''
            -- a range: the codebook prints its ends rounded (1423.87) while the file keeps the full number (1423.8700000000001),
            -- so the ends are widened by one millionth
            WHEN @code LIKE '% to %' THEN N'TRY_CONVERT(FLOAT, ' + QUOTENAME(@var) + N') BETWEEN ' + LEFT(@code, CHARINDEX(' to ', @code) - 1)
                                          + N' - 0.000001 AND ' + SUBSTRING(@code, CHARINDEX(' to ', @code) + 4, 20) + N' + 0.000001'
            ELSE QUOTENAME(@var) + N' = ''' + @code + N'''' END;
        SET @sql = N'SELECT @c = COUNT(*) FROM ' + @table + N' WHERE ' + @where;
        EXEC sp_executesql @sql, N'@c INT OUTPUT', @c = @n OUTPUT;
        INSERT audit.publisher_check VALUES (@batch, @file, @var, @code, @desc, @pub, @n, IIF(@n = @pub, 1, 0));
        FETCH NEXT FROM c INTO @file, @var, @code, @desc, @pub;
    END;
    CLOSE c; DEALLOCATE c;
    SELECT cdc_file, variable, code, description, published_count, bronze_count, IIF(matched = 1, 'MATCH', 'MISMATCH') AS result
    FROM audit.publisher_check WHERE batch_id = @batch ORDER BY cdc_file, variable, code;
    SELECT COUNT(*) AS codebook_lines, SUM(CAST(matched AS INT)) AS matched FROM audit.publisher_check WHERE batch_id = @batch;
END;
GO
