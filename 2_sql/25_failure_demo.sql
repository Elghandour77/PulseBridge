-- Rollback demo (Lab 4): Silver stops on purpose in the middle of its transaction. Nothing changes, and the audit
-- still shows how far it got. Then a normal load runs.
USE pulsebridge;
GO
SET NOCOUNT ON;
DROP TABLE IF EXISTS #before;
SELECT 'silver.person' AS table_name, COUNT(*) AS rows INTO #before FROM silver.person
UNION ALL SELECT 'silver.checkup', COUNT(*) FROM silver.checkup
UNION ALL SELECT 'silver.food_day', COUNT(*) FROM silver.food_day
UNION ALL SELECT 'silver.watch_day', COUNT(*) FROM silver.watch_day
UNION ALL SELECT 'silver.outcome', COUNT(*) FROM silver.outcome;
PRINT '1) Rows before';
SELECT * FROM #before;

PRINT '2) Load Silver with @force_fail = 1 (it stops after person and checkup)';
BEGIN TRY
    EXEC silver.load_silver @force_fail = 1;
END TRY
BEGIN CATCH
    PRINT CONCAT('Stopped: ', ERROR_MESSAGE());
END CATCH;

PRINT '3) Rows after the failure: the same as before (everything was rolled back)';
SELECT b.table_name, b.rows AS before_failure, a.rows AS after_failure, IIF(a.rows = b.rows, 'IDENTICAL', 'CHANGED') AS result
FROM #before b JOIN (SELECT 'silver.person' AS table_name, COUNT(*) AS rows FROM silver.person
                     UNION ALL SELECT 'silver.checkup', COUNT(*) FROM silver.checkup
                     UNION ALL SELECT 'silver.food_day', COUNT(*) FROM silver.food_day
UNION ALL SELECT 'silver.watch_day', COUNT(*) FROM silver.watch_day
                     UNION ALL SELECT 'silver.outcome', COUNT(*) FROM silver.outcome) a ON a.table_name = b.table_name;

PRINT '4) What the audit kept: the steps that ran (ROLLED_BACK) and the ROLLBACK itself';
DECLARE @failed UNIQUEIDENTIFIER = (SELECT TOP (1) batch_id FROM audit.load_log WHERE layer = 'SILVER' AND status = 'FAILED' ORDER BY load_id DESC);
SELECT step_no, table_name, action, rule_id, rows_count, status, detail FROM audit.event_log WHERE batch_id = @failed ORDER BY step_no;
GO
