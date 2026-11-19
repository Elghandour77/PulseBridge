-- PulseBridge Simple, dictionary: one plain sentence on every column of Bronze, Silver and Gold (MS_Description).
-- Read it with: SELECT * FROM audit.vw_dictionary ORDER BY layer_order, table_name, column_id;
USE pulsebridge_simple;
GO
SET NOCOUNT ON;
DECLARE @d TABLE (s SYSNAME, t SYSNAME, c SYSNAME, d NVARCHAR(300));
INSERT @d VALUES
-- Bronze: the publishers' own column names, exactly as delivered
('bronze','*','SEQN',N'NHANES person number (CDC''s id for each person)'),
('bronze','cdc_people','RIAGENDR',N'Sex as CDC codes it: 1 = male, 2 = female'),
('bronze','cdc_people','RIDAGEYR',N'Age in years at the interview (80 means 80 or older)'),
('bronze','cdc_sugar_test','LBXGH',N'HbA1c blood sugar test, in % (blank = not tested)'),
('bronze','cdc_cholesterol_test','LBXTC',N'Total cholesterol blood test, in mg/dL (blank = not tested)'),
('bronze','cdc_diabetes_question','DIQ010',N'Has a doctor ever told you that you have diabetes? 1 yes, 2 no, 3 borderline, 7 refused, 9 don''t know'),
('bronze','cdc_cholesterol_question','BPQ080',N'Has a doctor ever told you that your cholesterol is high? 1 yes, 2 no, 7 refused, 9 don''t know'),
('bronze','cdc_watch_days','PAXDAYD',N'Day of wear: the 1st to 9th day the watch was worn'),
('bronze','cdc_watch_days','PAXDAYWD',N'Day of the week: 1 = Sunday ... 7 = Saturday'),
('bronze','cdc_watch_days','PAXWWMD',N'Minutes the watch was worn while awake that day'),
('bronze','cdc_watch_days','PAXSWMD',N'Minutes the watch was worn while asleep that day'),
('bronze','cdc_watch_days','PAXQFD',N'Number of data-quality flags that day (0 = clean)'),
('bronze','physionet_daily_steps','PAXDAYM',N'Day of wear (the same as PAXDAYD in the CDC file)'),
('bronze','physionet_daily_steps','PAXDAYWM',N'Day of the week, 1 = Sunday (the same as PAXDAYWD in the CDC file)'),
('bronze','physionet_daily_steps','steps',N'Steps that day: the 1,440 minute counts of PhysioNet added up by the extract step'),
('bronze','physionet_daily_steps','minutes_with_data',N'Minutes of that day that have a step count'),
('bronze','nchs_deaths','ELIGSTAT',N'Linked to the death records? 1 = yes, 2 = under 18 (not linked), 3 = not enough information'),
('bronze','nchs_deaths','MORTSTAT',N'0 = alive, 1 = died by 31 Dec 2019 (a dot when not linked)'),
('bronze','nchs_deaths','PERMTH_EXM',N'Months from the exam to death or to 31 Dec 2019 (a dot when there was no exam)'),
('bronze','*','Id',N'Fitbit user number'),
('bronze','fitbit_daily_steps','ActivityDate',N'Date, month/day/year'),
('bronze','fitbit_daily_steps','TotalSteps',N'Steps that day'),
('bronze','*','export_file',N'Which of the 2 Fitbit export files the row came from'),
('bronze','fitbit_sleep','SleepDay',N'Date of the night'),
('bronze','fitbit_sleep','TotalMinutesAsleep',N'Minutes asleep that night'),
('bronze','guidelines','measure',N'What is measured: sugar_hba1c, cholesterol, steps or sleep_hours'),
('bronze','guidelines','level',N'Name of the level, e.g. normal, prediabetes, diabetes'),
('bronze','guidelines','low',N'The level starts at this value (empty = no lower limit)'),
('bronze','guidelines','high',N'The level ends below this value (empty = no upper limit)'),
('bronze','guidelines','unit',N'Unit of low and high'),
('bronze','guidelines','age_from',N'Youngest age the level applies to (empty = all ages)'),
('bronze','guidelines','age_to',N'Oldest age the level applies to (empty = all ages)'),
('bronze','guidelines','meaning',N'The level in plain words'),
('bronze','guidelines','source',N'The published guideline the level comes from'),
-- Silver
('silver','*','person_id',N'Person id: dataset + original id, e.g. NHANES-73557 or FITBIT-1503960366'),
('silver','person','dataset',N'NHANES (US survey) or FITBIT (real Fitbit users)'),
('silver','person','original_id',N'The id in the source: SEQN for NHANES, Id for Fitbit'),
('silver','person','age',N'Age in years (NHANES only; the study keeps 20 to 79)'),
('silver','person','sex',N'male or female (NHANES only)'),
('silver','person','told_diabetes',N'1 = a doctor said diabetes, 0 = no, empty = unknown (refused, don''t know, not asked)'),
('silver','person','told_high_cholesterol',N'1 = a doctor said high cholesterol, 0 = no, empty = unknown'),
('silver','*','batch_id',N'The load that wrote this row (audit.load_log)'),
('silver','*','loaded_at',N'When the row was written'),
('silver','blood_test','test',N'sugar_hba1c or cholesterol'),
('silver','blood_test','value',N'The test result'),
('silver','blood_test','unit',N'% for sugar (HbA1c), mg/dL for cholesterol'),
('silver','watch_day','day_no',N'1st, 2nd ... day the watch was worn'),
('silver','watch_day','activity_date',N'The date (Fitbit only; NHANES gives no dates)'),
('silver','watch_day','weekday',N'Sunday ... Saturday'),
('silver','watch_day','steps',N'Steps that day'),
('silver','watch_day','sleep_hours',N'Hours of sleep (NHANES: hours worn while asleep; Fitbit: hours asleep)'),
('silver','watch_day','worn_hours',N'Hours the watch was worn that day (NHANES only)'),
('silver','watch_day','full_day',N'1 = a complete day the watch was really worn (rules W2 and W3)'),
('silver','outcome','died',N'1 = died by 31 Dec 2019, 0 = alive'),
('silver','outcome','months_followed',N'Months from the exam to death or to the end of 2019'),
('silver','guideline','guideline_id',N'Row number of the guideline'),
('silver','guideline','measure',N'sugar_hba1c, cholesterol, steps or sleep_hours'),
('silver','guideline','level',N'Name of the level'),
('silver','guideline','low',N'The level starts at this value (empty = no lower limit)'),
('silver','guideline','high',N'The level ends below this value (empty = no upper limit)'),
('silver','guideline','unit',N'Unit of low and high'),
('silver','guideline','age_from',N'Youngest age the level applies to'),
('silver','guideline','age_to',N'Oldest age the level applies to'),
('silver','guideline','meaning',N'The level in plain words'),
('silver','guideline','source',N'The published guideline'),
('silver','reject_log','reject_id',N'Row number'),
('silver','reject_log','bronze_table',N'Bronze table of the rejected row'),
('silver','reject_log','record_key',N'Id of the rejected row'),
('silver','reject_log','rule_id',N'The rule that rejected it (meta.cleaning_rule)'),
('silver','reject_log','reason',N'Why, in plain words'),
('silver','reject_log','raw_value',N'The value as it was in Bronze'),
-- Gold
('gold','*','person_key',N'Short number for the person (gold.dim_person)'),
('gold','*','measure_key',N'Number of what was measured (gold.dim_measure)'),
('gold','*','level_key',N'Number of the guideline level (gold.dim_level)'),
('gold','*','weekday_key',N'Day of the week, 1 = Sunday (gold.dim_weekday)'),
('gold','*','dataset_key',N'Number of the dataset (gold.dim_dataset)'),
('gold','*','person_id',N'Person id, e.g. NHANES-73557'),
('gold','*','dataset',N'NHANES or FITBIT'),
('gold','dim_dataset','people',N'Who the people are'),
('gold','dim_dataset','sources',N'The sources the data of these people comes from'),
('gold','dim_person','age',N'Age in years (NHANES only)'),
('gold','*','age_group',N'20-39, 40-59, 60-79 or unknown'),
('gold','*','sex',N'male, female or unknown'),
('gold','*','told_diabetes',N'Did a doctor say diabetes? yes, no or unknown'),
('gold','*','told_high_cholesterol',N'Did a doctor say high cholesterol? yes, no or unknown'),
('gold','dim_measure','measure',N'sugar_hba1c, cholesterol, steps or sleep_hours'),
('gold','dim_measure','measure_name',N'The name in plain words'),
('gold','dim_measure','unit',N'Unit'),
('gold','dim_measure','measured_by',N'blood test or watch'),
('gold','dim_level','level',N'Name of the level, e.g. normal, prediabetes, diabetes'),
('gold','dim_level','low',N'The level starts at this value'),
('gold','dim_level','high',N'The level ends below this value'),
('gold','dim_level','age_from',N'Youngest age the level applies to'),
('gold','dim_level','age_to',N'Oldest age the level applies to'),
('gold','dim_level','meaning',N'The level in plain words'),
('gold','dim_level','source',N'The published guideline'),
('gold','dim_weekday','weekday',N'Sunday ... Saturday'),
('gold','dim_weekday','is_weekend',N'1 for Saturday and Sunday'),
('gold','fact_blood_test','value',N'The test result'),
('gold','fact_watch_day','day_no',N'1st, 2nd ... day the watch was worn'),
('gold','fact_watch_day','steps',N'Steps that day'),
('gold','fact_watch_day','sleep_hours',N'Hours of sleep'),
('gold','fact_watch_day','worn_hours',N'Hours the watch was worn (NHANES only)'),
('gold','fact_watch_day','full_day',N'1 = a complete day the watch was really worn'),
('gold','*','died',N'1 = died by 31 Dec 2019, 0 = alive'),
('gold','fact_outcome','months_followed',N'Months from the exam to death or to the end of 2019'),
('gold','*','years_followed',N'Years from the exam to death or to the end of 2019'),
('gold','person_summary','full_days',N'Number of complete days the watch was worn'),
('gold','person_summary','avg_steps',N'Average steps per full day (needs 3 or more full days)'),
('gold','person_summary','steps_level',N'below_target or at_target (8,000 steps under 60, 6,000 from 60; empty when age is unknown)'),
('gold','person_summary','avg_sleep_hours',N'Average hours of sleep per full day'),
('gold','person_summary','sleep_level',N'short (under 7 hours) or enough'),
('gold','person_summary','sugar_hba1c',N'HbA1c result, %'),
('gold','person_summary','sugar_level',N'normal, prediabetes or diabetes (ADA levels)'),
('gold','person_summary','cholesterol',N'Total cholesterol, mg/dL'),
('gold','person_summary','cholesterol_level',N'desirable, borderline_high or high (NCEP levels)'),
('gold','person_summary','hidden_high_sugar',N'1 = sugar in the diabetes range and no doctor ever said diabetes'),
('gold','person_summary','hidden_high_cholesterol',N'1 = high cholesterol and no doctor ever said so');

DECLARE @s SYSNAME, @t SYSNAME, @c SYSNAME, @txt NVARCHAR(300);
DECLARE x CURSOR LOCAL FAST_FORWARD FOR
    SELECT SCHEMA_NAME(tb.schema_id), tb.name, cl.name,
           COALESCE((SELECT d FROM @d WHERE s = SCHEMA_NAME(tb.schema_id) AND t = tb.name AND c = cl.name),
                    (SELECT d FROM @d WHERE s = SCHEMA_NAME(tb.schema_id) AND t = '*' AND c = cl.name))
    FROM sys.tables tb JOIN sys.columns cl ON cl.object_id = tb.object_id
    WHERE SCHEMA_NAME(tb.schema_id) IN ('bronze', 'silver', 'gold');
OPEN x;
FETCH NEXT FROM x INTO @s, @t, @c, @txt;
WHILE @@FETCH_STATUS = 0
BEGIN
    IF @txt IS NOT NULL
    BEGIN
        IF EXISTS (SELECT 1 FROM sys.extended_properties WHERE major_id = OBJECT_ID(@s + '.' + @t) AND minor_id = COLUMNPROPERTY(OBJECT_ID(@s + '.' + @t), @c, 'ColumnId') AND name = 'MS_Description')
            EXEC sp_dropextendedproperty 'MS_Description', 'SCHEMA', @s, 'TABLE', @t, 'COLUMN', @c;
        EXEC sp_addextendedproperty 'MS_Description', @txt, 'SCHEMA', @s, 'TABLE', @t, 'COLUMN', @c;
    END;
    FETCH NEXT FROM x INTO @s, @t, @c, @txt;
END;
CLOSE x; DEALLOCATE x;
GO
CREATE OR ALTER VIEW audit.vw_dictionary AS
SELECT CASE SCHEMA_NAME(t.schema_id) WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 ELSE 3 END AS layer_order,
       SCHEMA_NAME(t.schema_id) AS layer, t.name AS table_name, c.column_id, c.name AS column_name,
       TYPE_NAME(c.user_type_id) AS data_type, CAST(ep.value AS NVARCHAR(300)) AS meaning
FROM sys.tables t JOIN sys.columns c ON c.object_id = t.object_id
LEFT JOIN sys.extended_properties ep ON ep.major_id = c.object_id AND ep.minor_id = c.column_id AND ep.name = 'MS_Description'
WHERE SCHEMA_NAME(t.schema_id) IN ('bronze', 'silver', 'gold');
GO
SELECT layer, COUNT(*) AS columns, SUM(IIF(meaning IS NULL, 1, 0)) AS without_meaning FROM audit.vw_dictionary GROUP BY layer;
SELECT layer, table_name, column_name FROM audit.vw_dictionary WHERE meaning IS NULL;
GO
