-- PulseBridge: the data journey, live. Read-only. Select one block, then Ctrl+Shift+E (VS Code) or F5 (SSMS).
USE pulsebridge;
GO
-- 0) The warehouse at a glance: tables and rows per layer
SELECT s.name AS layer, COUNT(DISTINCT t.object_id) AS tables, SUM(p.rows) AS rows
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
WHERE s.name IN ('bronze', 'silver', 'gold', 'ml') GROUP BY s.name ORDER BY CASE s.name WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 WHEN 'gold' THEN 3 ELSE 4 END;

-- 1) One NHANES person, Bronze (text, CDC codes) -> Silver (plain words) -> Gold (keys and levels)
SELECT p.SEQN, p.RIAGENDR, p.RIDAGEYR, s.LBXGH, d.DIQ010
FROM bronze.cdc_people p LEFT JOIN bronze.cdc_sugar_test s ON s.SEQN = p.SEQN LEFT JOIN bronze.cdc_diabetes_question d ON d.SEQN = p.SEQN
WHERE p.SEQN = '73595';
SELECT * FROM silver.person WHERE person_id = 'NHANES-73595';
SELECT * FROM silver.checkup WHERE person_id = 'NHANES-73595' ORDER BY measure;          -- the whole check-up, one row per measure
SELECT p.person_id, m.measure_name, m.measured_by, f.value, l.level, l.meaning
FROM gold.fact_checkup f JOIN gold.dim_person p ON p.person_key = f.person_key
JOIN gold.dim_measure m ON m.measure_key = f.measure_key LEFT JOIN gold.dim_level l ON l.level_key = f.level_key
WHERE p.person_id = 'NHANES-73595' ORDER BY m.measured_by, m.measure;
SELECT * FROM silver.food_day WHERE person_id = 'NHANES-73595';                          -- one day of food

-- 2) The same person's week on the watch: PhysioNet steps + CDC wear and sleep -> one Silver day -> one Gold summary
SELECT SEQN, PAXDAYM, steps FROM bronze.physionet_daily_steps WHERE SEQN = '73595' ORDER BY TRY_CONVERT(INT, PAXDAYM);
SELECT SEQN, PAXDAYD, PAXWWMD, PAXSWMD, PAXQFD FROM bronze.cdc_watch_days WHERE SEQN = '73595' ORDER BY TRY_CONVERT(INT, PAXDAYD);
SELECT day_no, weekday, steps, sleep_hours, worn_hours, full_day FROM silver.watch_day WHERE person_id = 'NHANES-73595' ORDER BY day_no;
SELECT * FROM gold.person_summary WHERE person_id = 'NHANES-73595';   -- 17,637 steps a day, yet sugar in the diabetes range and never told

-- 3) A real Fitbit user: the same day in both exports (Bronze keeps both, Silver keeps the complete one)
SELECT Id, ActivityDate, TotalSteps, export_file FROM bronze.fitbit_daily_steps WHERE Id = '1503960366' AND ActivityDate = '4/12/2016';
SELECT person_id, day_no, activity_date, steps, sleep_hours, full_day FROM silver.watch_day WHERE person_id = 'FITBIT-1503960366' AND activity_date = '2016-04-12';

-- 4) Every row accounted for, and the quality gates
SELECT * FROM audit.vw_reconciliation ORDER BY ord;
SELECT layer, gate_id, check_text, expected, actual, passed FROM audit.quality_gate
WHERE batch_id IN (SELECT TOP (2) batch_id FROM audit.quality_gate GROUP BY batch_id ORDER BY MAX(gate_row) DESC) ORDER BY gate_row;

-- 5) The questions Gold answers
SELECT * FROM gold.vw_bus_matrix;
SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all';
SELECT * FROM gold.vw_steps_vs_sugar;
SELECT * FROM gold.vw_steps_vs_death;
SELECT * FROM gold.vw_weekday_steps;
SELECT * FROM gold.vw_checkup_by_steps ORDER BY problem_pct_below_target - problem_pct_at_target DESC;
SELECT * FROM gold.vw_diet_by_age;

-- 5b) The semantic layer: one value becomes one guideline level, in one place
SELECT * FROM gold.fn_level('systolic_bp', 142, 50, 'male');
SELECT * FROM gold.fn_level('hdl', 45, 50, 'female');                                    -- the same 45 is normal for a man, low for a woman

-- 5c) Machine learning in the warehouse: the feature view and the latest run
SELECT TOP (5) * FROM gold.vw_ml_features;
SELECT target, rung, model, roc_auc, roc_auc_low, roc_auc_high FROM ml.metric
WHERE run_id = (SELECT MAX(run_id) FROM ml.run) AND model = 'xgboost' ORDER BY target, rung;
SELECT target, risk FROM ml.prediction WHERE run_id = (SELECT MAX(run_id) FROM ml.run) AND person_id = 'NHANES-73595';

-- 6) What any column means
SELECT layer, table_name, column_name, meaning FROM audit.vw_dictionary ORDER BY layer_order, table_name, column_id;
GO

-- 7) How we know it is the same person in 3 sources: the same SEQN (CDC number) in CDC, PhysioNet and NCHS
SELECT 'CDC people' AS source, SEQN FROM bronze.cdc_people WHERE SEQN = '73595'
UNION ALL SELECT 'CDC sugar test', SEQN FROM bronze.cdc_sugar_test WHERE SEQN = '73595'
UNION ALL SELECT 'PhysioNet steps', SEQN FROM bronze.physionet_daily_steps WHERE SEQN = '73595' AND PAXDAYM = '1'
UNION ALL SELECT 'NCHS deaths', SEQN FROM bronze.nchs_deaths WHERE SEQN = '73595';
SELECT gate_id, check_text, actual FROM audit.quality_gate WHERE gate_id = 'S6'
  AND batch_id = (SELECT TOP (1) batch_id FROM audit.quality_gate WHERE layer = 'SILVER' ORDER BY gate_row DESC);   -- 0 = the two sources agree on every day
GO