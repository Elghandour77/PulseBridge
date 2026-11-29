-- PulseBridge, machine learning inside the warehouse.
--   gold.vw_ml_features  the feature table the models read: one row per NHANES adult with a watch week, every feature and every target
--   ml.run / ml.metric / ml.importance / ml.prediction   what each training run did and found (written by 7_ml/models.ipynb)
-- So the lineage goes on: source file -> Bronze -> Silver -> Gold -> feature view -> model -> ml.* tables -> app.
USE pulsebridge;
GO
IF SCHEMA_ID(N'ml') IS NULL EXEC (N'CREATE SCHEMA ml');
GO
-- The feature table. Targets are 1/0 (empty = not tested). Features never include the "told" answers (they would give the answer away).
CREATE OR ALTER VIEW gold.vw_ml_features AS
WITH watch AS (                      -- the shape of the week, from the full days of the watch (rule A1: 3 or more full days)
    SELECT f.person_key, STDEV(CAST(f.steps AS FLOAT)) AS steps_sd, MIN(f.steps) AS min_steps,
           AVG(CASE WHEN w.is_weekend = 1 THEN CAST(f.steps AS FLOAT) END) / NULLIF(AVG(CASE WHEN w.is_weekend = 0 THEN CAST(f.steps AS FLOAT) END), 0) AS weekend_ratio
    FROM gold.fact_watch_day f JOIN gold.dim_weekday w ON w.weekday_key = f.weekday_key
    WHERE f.full_day = 1 GROUP BY f.person_key HAVING COUNT(*) >= 3)
SELECT s.person_id, s.age, IIF(s.sex = 'male', 1, 0) AS male,
       -- at home: a scale and a tape
       s.bmi, s.waist_cm,
       -- the watch
       s.avg_steps, s.avg_sleep_hours, CAST(w.steps_sd AS DECIMAL(8,1)) AS steps_sd, CAST(w.weekend_ratio AS DECIMAL(6,3)) AS weekend_ratio, w.min_steps,
       -- one day of food
       s.kcal_eaten, s.sodium_mg, s.fiber_per_1000kcal, s.sat_fat_pct, s.sugar_g, s.carbs_pct, s.protein_pct,
       -- the check-up (used only to predict death)
       s.sugar_hba1c, s.cholesterol, s.hdl, s.egfr, s.urine_acr, s.hemoglobin, s.systolic_bp, s.diastolic_bp,
       -- what a doctor said (never a feature; used to find hidden cases)
       s.told_diabetes, s.told_high_cholesterol, s.told_high_bp, s.told_kidney_disease,
       -- the targets
       CASE WHEN s.sugar_level IS NULL THEN NULL WHEN s.sugar_level = 'diabetes' THEN 1 ELSE 0 END AS t_diabetes,
       CASE WHEN s.cholesterol_level IS NULL THEN NULL WHEN s.cholesterol_level = 'high' THEN 1 ELSE 0 END AS t_high_cholesterol,
       CASE WHEN s.hdl_level IS NULL THEN NULL WHEN s.hdl_level = 'low' THEN 1 ELSE 0 END AS t_low_hdl,
       CASE WHEN s.bp_level IS NULL THEN NULL WHEN s.bp_level = 'stage_2' THEN 1 ELSE 0 END AS t_high_bp,
       CAST(s.kidney_disease AS INT) AS t_kidney_disease,
       CASE WHEN s.hemoglobin_level IS NULL THEN NULL WHEN s.hemoglobin_level = 'anemia' THEN 1 ELSE 0 END AS t_anemia,
       CAST(s.metabolic_syndrome AS INT) AS t_metabolic_syndrome,
       CAST(s.died AS INT) AS t_died
FROM gold.person_summary s JOIN watch w ON w.person_key = s.person_key
WHERE s.dataset = 'NHANES' AND s.avg_steps IS NOT NULL;
GO
IF OBJECT_ID(N'ml.run') IS NULL
CREATE TABLE ml.run (
    run_id     INT IDENTITY(1,1) PRIMARY KEY,
    run_at     DATETIME2(0)  NOT NULL DEFAULT SYSDATETIME(),
    notebook   VARCHAR(40)   NOT NULL,
    people     INT           NOT NULL,
    folds      TINYINT       NOT NULL,
    seed       INT           NOT NULL,
    note       NVARCHAR(300) NULL );
IF OBJECT_ID(N'ml.metric') IS NULL
CREATE TABLE ml.metric (
    run_id       INT          NOT NULL REFERENCES ml.run (run_id),
    target       VARCHAR(30)  NOT NULL,
    rung         VARCHAR(40)  NOT NULL,
    model        VARCHAR(30)  NOT NULL,
    people       INT          NOT NULL,
    positives    INT          NOT NULL,
    roc_auc      DECIMAL(5,3) NOT NULL,
    roc_auc_low  DECIMAL(5,3) NOT NULL,
    roc_auc_high DECIMAL(5,3) NOT NULL,
    pr_auc       DECIMAL(5,3) NOT NULL,
    brier        DECIMAL(6,4) NOT NULL,
    CONSTRAINT pk_ml_metric PRIMARY KEY (run_id, target, rung, model) );
IF OBJECT_ID(N'ml.importance') IS NULL
CREATE TABLE ml.importance (
    run_id     INT           NOT NULL REFERENCES ml.run (run_id),
    target     VARCHAR(30)   NOT NULL,
    method     VARCHAR(30)   NOT NULL,
    feature    VARCHAR(40)   NOT NULL,
    importance DECIMAL(12,6) NOT NULL,
    CONSTRAINT pk_ml_importance PRIMARY KEY (run_id, target, method, feature) );
IF OBJECT_ID(N'ml.prediction') IS NULL
CREATE TABLE ml.prediction (
    run_id    INT          NOT NULL REFERENCES ml.run (run_id),
    person_id VARCHAR(20)  NOT NULL,
    target    VARCHAR(30)  NOT NULL,
    risk      DECIMAL(6,4) NOT NULL,                   -- out-of-fold: the model never saw this person while learning
    CONSTRAINT pk_ml_prediction PRIMARY KEY (run_id, person_id, target) );
GO
SELECT COUNT(*) AS feature_rows, SUM(t_diabetes) AS diabetes, SUM(t_died) AS deaths FROM gold.vw_ml_features;
GO
