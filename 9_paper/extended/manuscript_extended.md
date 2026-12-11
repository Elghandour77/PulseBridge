% TITLE: Can a Wrist Accelerometer See the Annual Check-Up? A Lineage-Preserving Medallion Data Warehouse and Machine-Learning Evaluation Linking Wearable Activity, Clinical Markers, Diet, and Mortality in NHANES 2013–2014
% AUTHORS: [Author 1 First Last]¹, [Author 2 First Last]¹, [Author 3 First Last]¹, Omar M. Elzeki¹
% AFFILIATION: ¹Department of Cybersecurity Engineering, Faculty of Computer Science and Engineering, New Mansoura University, New Mansoura, Egypt
% CORRESPONDING: Corresponding author: [name], [university e-mail]

## Abstract

Consumer wrist devices record physical activity and sleep every day, whereas the laboratory and examination results of a periodic check-up are obtained rarely, and many abnormal results are never communicated to the person concerned. This study asks how much of a standard annual check-up can be inferred from wrist-worn accelerometry once information that anyone can measure at home is already known. We designed PulseBridge, a medallion (Bronze–Silver–Gold) data warehouse on SQL Server that integrates five public sources: the U.S. National Health and Nutrition Examination Survey (NHANES) 2013–2014, minute-level step counts derived from the same NHANES wrist accelerometer, the National Center for Health Statistics linked mortality file (follow-up to 31 December 2019), crowd-sourced Fitbit records, and published clinical and dietary guidelines encoded as data. The warehouse reconciles every source row to the Gold layer, passed all 51 automated quality gates, reproduced all 114 frequency counts published in the NHANES codebooks, and exposes a semantic layer that turns each laboratory value into a guideline level. Among {{N:model_people}} adults with at least three complete wear days, we trained logistic regression, random forest, XGBoost, and a multilayer perceptron on a nested feature ladder (age and sex; + body mass index and waist; + wrist-derived activity and sleep; + one-day dietary record) to predict eight outcomes, using stratified cross-validation with bootstrap confidence intervals. Body measures raised the discrimination of diabetes-range HbA1c from an area under the ROC curve (AUC) of 0.725 to 0.788, but adding the wrist did not improve any of the eight outcomes with 95 % confidence; for high total cholesterol it made the best model worse (ΔAUC −0.031, 95 % CI −0.055 to −0.007). Logistic regression matched or outperformed the non-linear models, and the neural network overfitted (training AUC 0.984 versus 0.713 held out). The wrist-informed model nevertheless ranked adults for testing usefully: screening the top 20 % found 39 of 79 hidden diabetes cases, against 34 when screening the oldest 20 %. A sign of chronic kidney disease was the most frequently unrecognized condition (684 of 4,997 adults tested). These results argue that wrist activity complements, but does not replace, laboratory screening, and that a warehouse that keeps lineage, rules, and model results together makes such claims auditable.

**Keywords:** wearable devices; accelerometry; NHANES; data warehouse; medallion architecture; data lineage; semantic layer; machine learning; screening; undiagnosed disease; explainable AI

## 1. Introduction

Wearable sensors have moved health measurement from the clinic into daily life. Advances in sensing and miniaturization have made continuous, unobtrusive monitoring an established route towards pervasive and personalized healthcare [@andreuperez2015; @dunn2018], and consumer smartwatches and fitness trackers are now carried by a large share of adults in high-income countries [@bayoumy2021]. Machine learning has accelerated the use of these signals: models built on routinely collected data now support diagnosis and risk prediction across medicine [@rajkomar2019; @topol2019]. The scale of what wearables can detect has been demonstrated in large studies. A smartwatch application screened 419,297 participants for atrial fibrillation in eight months [@perez2019], and combining smartwatch sensor data with self-reported symptoms discriminated symptomatic individuals with and without COVID-19 with an AUC of 0.80 [@quer2021].

Physical activity is the quantity that wrist devices measure most directly, and step counts are associated with health outcomes. In a meta-analysis of 15 international cohorts, more daily steps were associated with progressively lower all-cause mortality until a plateau that depended on age [@paluch2022]. In U.S. adults followed after wearing an accelerometer in NHANES 2003–2006, a higher daily step count was associated with lower all-cause mortality [@saintmaurice2020], and accelerometry-derived activity measures were among the strongest single predictors of five-year mortality in older adults, with the total activity count reaching an AUC of 0.771 [@smirnova2020].

At the same time, much disease that matters for prevention is silent and is detected only by laboratory tests. National estimates of undiagnosed diabetes in U.S. adults have remained stable for three decades, with persistent undiagnosed diabetes at 2.53 % in 2017–2020 [@fang2022; @menke2015]. Awareness of chronic kidney disease (CKD) is low: in NHANES 2003–2004 only 9.2 % of adults with stage 3 CKD reported having been told they had weak or failing kidneys [@plantinga2008], and in 2011–2016 awareness ranged from 9.6 % to 49.0 % depending on the predicted risk of kidney failure [@chu2020]. Blood pressure control among adults with hypertension was 53.8 % in 2013–2014 [@muntner2020]. Because wrist devices are worn daily and check-ups are not, a natural question arises: can the signals a wrist device already records reveal which laboratory abnormality a person is likely to have, and so tell them which test to request first?

Several lines of work suggest a positive answer. Consumer wearables predicted several clinical laboratory measurements with lower error than vital signs measured in the clinic [@dunn2021]; wearable biosensors distinguished insulin-sensitive from insulin-resistant individuals [@li2017]; a deep network applied to smartphone photoplethysmography detected prevalent diabetes with an AUC of 0.766 [@avram2020]; and a semi-supervised sequence model trained on wearable heart-rate data reported an AUC of 0.845 for diabetes, 0.744 for high cholesterol, and 0.809 for high blood pressure [@ballinger2018]. Separately, classical and machine-learning risk scores built from questionnaire and anthropometric information screen for undiagnosed diabetes [@bang2009; @yu2010; @dinh2019], tuned classifiers diagnose diabetes and heart disease from clinical attributes [@salem2022; @elhasnony2022], and regression models have related the composition of the diet to COVID-19 mortality [@shams2021].

Three gaps limit what these studies tell a person who already knows their age, sex, weight, and waist. First, few studies quantify the incremental value of the wrist signal beyond information that anyone can measure at home; when Avram et al. added age, sex, race and body mass index to their smartphone score, the AUC rose from 0.766 to 0.830 [@avram2020], which shows that anthropometrics carry much of the signal. Second, many machine-learning comparisons are made on small benchmark datasets and report accuracy without calibration or confidence intervals; a systematic review of 71 studies found no performance benefit of machine learning over logistic regression once comparisons at high risk of bias were set aside [@christodoulou2019], and deep models rarely outperform tree ensembles on medium-sized tabular data [@grinsztajn2022; @shwartzziv2022]. Third, the data pipelines behind such studies are seldom auditable: the provenance of each number, the rules that transformed it, and the checks it passed are usually invisible to the reader, although data provenance and data quality are long-standing concerns of data management [@simmhan2005; @wang1996; @weiskopf2013].

This paper addresses these gaps with PulseBridge, a medallion data warehouse and an evaluation protocol built on public U.S. data in which the same people wore a wrist accelerometer for a week, underwent a full examination and laboratory panel, reported one day of food intake, and were followed for mortality. The contributions are:

- **A lineage-preserving medallion warehouse for linked public health data.** Five heterogeneous sources are integrated through Bronze, Silver, and Gold layers with plain-language cleaning rules, a row-level reconciliation in which every source row is accounted for, 51 automated quality gates, a reproduction of 114 publisher-printed frequency counts, a column-level lineage from each original file to each Gold feature, and model results stored back in the warehouse.
- **A semantic layer that encodes clinical guidelines as data.** Sixty-six guideline levels from twelve published guidelines are stored with their sources, and one function assigns every laboratory, examination, activity, and dietary value to its level, which makes derived concepts such as an unrecognized abnormality, a sign of CKD, or the metabolic syndrome explicit, testable business rules.
- **A feature-ladder evaluation of what the wrist adds.** For eight outcomes we measure the discrimination gained by each information source in turn (demographics, home body measures, wrist activity and sleep, diet, and for mortality the laboratory check-up), with paired bootstrap confidence intervals for the gain.
- **A rigorous comparison of four model families** with eight complementary metrics, repeated cross-validation, calibration, a convergence and generalization analysis, explicit leakage controls, and SHAP explanations.
- **A screening application** that ranks the tests a person should request first and computes calorie and dietary targets from guidelines, demonstrating how the warehouse serves an end-user tool.

The remainder of the paper is organized as follows. Section 2 reviews related work. Section 3 describes the data, the warehouse, the models with their mathematical preliminaries, and the evaluation protocol. Section 4 presents the dataset statistics and the exploratory analysis, with the objective, observations, anomalies, and modelling implications of each figure. Section 5 reports the results, Section 6 discusses them, Section 7 examines limitations and threats to validity, and Section 8 concludes.

## 2. Related Work

### 2.1 Wearable signals and health outcomes

Research on wearable health has progressed from activity recognition to clinical prediction. Li et al. recorded more than 250,000 daily measurements from up to 43 individuals and showed that portable biosensors identified early signs of Lyme disease and distinguished physiological differences between insulin-sensitive and insulin-resistant individuals [@li2017]. Dunn et al. showed that heart rate, skin temperature, electrodermal activity, and movement measured by consumer wearables predicted several clinical laboratory measurements with random forest and Lasso models, and that the length and recency of monitoring were critical to performance [@dunn2021]. Avram et al. trained a deep neural network on smartphone photoplethysmography from 53,870 individuals and obtained an AUC of 0.766 for prevalent diabetes, which reached 0.830 when combined with age, gender, race and body mass index [@avram2020]. Ballinger et al. reported AUCs of 0.845, 0.744, and 0.809 for diabetes, high cholesterol, and high blood pressure from 57,675 person-weeks of wearable heart-rate data [@ballinger2018]. Deep learning has also been applied to continuous glucose prediction from sensor streams [@li2019glucose], and reviews of deep learning in health informatics summarize these architectures and their challenges [@ravi2017].

Accelerometry in NHANES has a dedicated literature. Leroux et al. described how to organize and analyze the NHANES activity data [@leroux2019], John et al. introduced the monitor-independent movement summary used to process the 2011–2014 wrist accelerometer [@john2019], and Small et al. developed and externally validated a self-supervised step-detection model for wrist accelerometers, noting that step-count error routinely exceeds 20 % in wrist-worn devices without such methods [@small2024]. The minute-level step counts that this study uses were produced with that self-supervised model and released for NHANES 2011–2014 [@koffman2024]. Activity in NHANES has predicted mortality: accelerometry measures dominated the top predictors of five-year mortality among adults aged 50–85 years [@smirnova2020], and step count was inversely associated with mortality [@saintmaurice2020; @paluch2022].

### 2.2 Machine learning for screening diabetes, kidney disease, and cardiometabolic risk

Risk scores for undiagnosed diabetes predate machine learning. Bang et al. used logistic regression on NHANES 1999–2004 to build a self-assessment score from age, sex, family history, history of hypertension, obesity, and physical activity [@bang2009]. Yu et al. applied support vector machines to NHANES 1999–2004 and reported AUCs of 0.835 for diagnosed or undiagnosed diabetes and 0.732 for undiagnosed diabetes or prediabetes using family history, age, race and ethnicity, weight, height, waist circumference, body mass index, and hypertension [@yu2010]. Dinh et al. searched all NHANES variables, including laboratory results, with logistic regression, support vector machines, random forest, gradient boosting, and a weighted ensemble [@dinh2019].

Most machine-learning studies of diabetes use small clinical datasets. On the Pima Indian Diabetes Dataset, Hasan et al. combined outlier rejection, imputation, feature selection, and a weighted ensemble of classifiers tuned to maximize AUC [@hasan2020]; Joshi and Dhakal identified glucose, pregnancy, body mass index, diabetes pedigree function, and age as predictors with logistic regression and decision trees [@joshi2021]; Wang et al. addressed missing values with naïve Bayes imputation and class imbalance with adaptive synthetic sampling before a random forest [@wang2019dmp]; Ahmed et al. fused support vector machine and artificial neural network outputs with fuzzy logic [@ahmed2022]; and Salem et al. combined outlier rejection, imputation, standardization, and feature selection with a fuzzy k-nearest-neighbour classifier whose membership function follows uncertainty theory and whose hyperparameters were tuned by grid search, reaching an accuracy of 90.63 % and an average AUC of 94.13 %, and reported its time complexity as O(kn²d) [@salem2022]. Zou et al. used hospital examination data with decision trees, random forests, and neural networks, reaching an accuracy of 0.8084 with random forest [@zou2018]. For CKD, Chittora et al. compared seven classifiers with several feature-selection strategies and oversampling on the UCI dataset [@chittora2021], and Khan et al. evaluated seven techniques on the same kind of data [@khan2020ckd]. For heart disease, El-Hasnony et al. applied five selection strategies of multi-label active learning with a label-ranking classifier optimized by grid search, so as to reduce the cost of labelling clinical records [@elhasnony2022]. These datasets contain laboratory variables such as plasma glucose or serum creatinine, so they answer a different question from ours: they predict a laboratory-defined condition from laboratory data. Diet has also served as a predictor: Shams et al. predicted the COVID-19 death rates of 170 countries from the food categories of their diet with ridge, elastic-net, and AdaBoost regression under 20-fold cross-validation, found elastic net the most efficient, and associated animal products and sugar with higher death rates [@shams2021], although at the level of countries rather than individuals.

### 2.3 Model comparison, evaluation, and explainability

The value of flexible models on clinical tabular data is contested. A systematic review found no evidence of superior performance of machine learning over logistic regression in 145 comparisons at low risk of bias, and noted that calibration was not addressed in 79 % of studies [@christodoulou2019]. Benchmarks on tabular data found tree ensembles to remain state of the art on medium-sized datasets [@grinsztajn2022] and XGBoost to outperform recent deep models while needing less tuning [@shwartzziv2022]. Reporting guidelines for prediction models ask for discrimination, calibration, and transparent validation [@collins2015; @collins2024; @steyerberg2014], and sample-size considerations for model development have been formalized [@riley2020]. For imbalanced outcomes, precision–recall curves are more informative than ROC curves [@saito2015], the Matthews correlation coefficient is more reliable than accuracy and F1 [@chicco2020], and calibration is the Achilles heel of predictive analytics [@vancalster2019]. Leakage of information about the target into the features is a recurrent source of over-optimistic results [@kaufman2012]. Interpretability has been argued to matter most in high-stakes decisions, where inherently interpretable models should be preferred when they perform comparably [@rudin2019], and in medical imaging the black-box nature of deep models has restricted their clinical use [@singh2020]; post-hoc methods such as SHAP explain model outputs [@lundberg2017; @lundberg2020] and have been surveyed broadly [@adadi2018]. In health prediction, SHAP and LIME have been compared for diabetes models trained on 253,680 survey responses [@ahmed2024], Shapley values have explained myocardial infarction predictions [@ibrahim2020], and local interpretability techniques have been compared on clinical data [@elshawi2019].

### 2.4 Data warehousing, lineage, and data quality for analytics

Dimensional modelling organizes analytical data as facts surrounded by dimensions [@kimball2013], and the online analytical processing operators that aggregate such data, including CUBE and ROLLUP, were formalized by Gray et al. [@gray1997; @chaudhuri1997]. Extract–transform–load processes move and clean data between layers [@vassiliadis2009]. Lakehouse platforms unify warehousing and advanced analytics on open storage with transactional tables [@armbrust2021; @armbrust2020], data lakes, which keep raw data in its original formats behind a common access interface, have been surveyed by their functions and systems [@hai2023], and machine-learning-based warehousing has been proposed for healthcare services [@sakib2022]. Provenance, which records where data came from and how it was derived, has been characterized by why- and where-provenance [@buneman2001], surveyed for e-science [@simmhan2005] and big data [@wang2015prov], and implemented as lineage tracking in big-data engines [@tang2019sac]. Data quality is multi-dimensional [@wang1996; @batini2009], and frameworks for electronic health record data quality define dimensions such as completeness, correctness, and plausibility [@weiskopf2013; @kahn2016]. The FAIR principles [@wilkinson2016] and rules for reproducible computational research [@sandve2013; @akhlaghi2021] motivate pipelines that can be re-run end to end.

### 2.5 Summary and research gap

{{TAB:related|Summary of related studies on wearables and machine learning for cardiometabolic screening.}}

{{T:related}} summarizes, for each study, the data, inputs, method, outcome, and reported result, together with the limitation that matters for the present question. It shows that wearable studies report promising discrimination but rarely separate the contribution of the wearable from that of age and body size, while screening studies rarely include wearable data at all, and neither group reports the provenance of its data. This study joins the two lines on one population, isolates the incremental value of the wrist with a paired statistical test, and embeds the analysis in an auditable warehouse.

## 3. Materials and Methods

### 3.1 Data sources

Five public sources were integrated ({{T:sources}}). NHANES 2013–2014 is a cross-sectional survey of the civilian non-institutionalized U.S. population with a complex multistage design [@johnson2014; @nhanes2013]; this study uses its demographics, laboratory panel (glycated hemoglobin, fasting plasma glucose, total and high-density lipoprotein cholesterol, triglycerides and low-density lipoprotein cholesterol, serum creatinine, urine albumin-to-creatinine ratio, complete blood count), body measures, blood pressure, four questionnaire items on previously diagnosed conditions, the first 24-hour dietary recall [@ahluwalia2016], and the daily summaries of the wrist accelerometer worn for up to nine days. Step counts per minute for the same participants were obtained from the PhysioNet release of NHANES 2011–2014 step counts [@koffman2024], distributed through PhysioNet [@goldberger2000], which applies a self-supervised step-detection model [@small2024], and were summed into daily steps. Mortality status to 31 December 2019 came from the public-use NCHS linked mortality file [@nchs2019]. Daily steps and sleep of 35 real Fitbit users came from a crowd-sourced Zenodo dataset [@furberg2016] and were kept as a separate group. Clinical thresholds were taken from published guidelines [@ada2024; @ncep2002; @grundy2005; @kdigo2013; @who2011; @who2000; @whelton2018; @paluch2022; @watson2015; @tudorlocke2004; @nhlbi1998; @dga2020] and stored as data.

{{TAB:sources|The five data sources integrated by PulseBridge.}}

### 3.2 Warehouse architecture

PulseBridge follows the medallion pattern ({{F:system}}), in which data are refined through three layers with increasing structure and quality, an organization popularized by lakehouse platforms [@armbrust2021]. All layers live in one SQL Server 2022 database with five schemas (bronze, silver, gold, audit, meta) and an additional ml schema for model results.

{{FIG:system|diagrams/01_proposed_system.png|Proposed system. Five public sources are extracted into 21 landing files, loaded unchanged into Bronze, cleaned in one transaction into Silver, and modelled as a star schema with a semantic layer in Gold; the feature view feeds the models, whose results are written back to the ml schema and served to the reports and the application.}}

**Extract.** A Python step reads the original files (SAS transport, fixed-width text, compressed CSV, and ZIP archives) and writes 21 landing CSV files that keep only the columns used and never change a value; numeric values are written in shortest round-trip form. Minute-level steps (1,440 columns per day, more than a SQL Server table allows) are summed to daily steps at this stage. A manifest records the row and column counts and the SHA-256 digest of every original and landing file.

**Bronze.** Each landing file is bulk-loaded into one text table exactly as delivered (21 tables, {{N:bronze_rows}} rows). The load is idempotent (every table is emptied first), is checked against the manifest, and is followed by a publisher check that recomputes, from Bronze, each frequency count printed in the CDC codebooks for the variables used. All {{N:codebook_lines}} counts were reproduced; one range check required a tolerance of 10⁻⁶ because the codebook prints rounded range limits.

**Silver.** Six typed tables with plain names (person, checkup, food_day, watch_day, outcome, guideline) and a reject log are loaded inside a single transaction with XACT_ABORT, so a failure leaves the layer unchanged; the steps are recorded in a table variable, which survives the rollback and is then written to the audit log, and a forced-failure demonstration confirms both behaviours. Every transformation cites one of {{N:silver_rules}} plain-language cleaning and business rules, all listed in {{T:rules}}. The check-up is stored in long form, one row per person and measure, so that a new test adds rows rather than tables. Silver keeps adults aged 20–79 years, defines a complete wear day as day 2–8 with at least 1,368 worn minutes, at least 600 of them awake, and at most 10 quality flags, and derives two values: blood pressure as the mean of the available readings, with a diastolic reading of 0 (not audible) treated as missing, and the estimated glomerular filtration rate (eGFR) by the race-free CKD-EPI 2021 equation [@inker2021]:

{{EQ:eGFR = 142 × min(Scr/κ, 1)^α × max(Scr/κ, 1)^−1.200 × 0.9938^Age × 1.012 [if female]|1}}

where Scr is serum creatinine in mg/dL, κ = 0.7 (female) or 0.9 (male), and α = −0.241 (female) or −0.302 (male).

**Reconciliation.** For every Bronze table and, for check-up files, every measure, the reconciliation view verifies

{{EQ:Bronze rows = Silver rows + not applicable + out of study + duplicates + rejected|2}}

where each term is counted by a separate query; the balance was 0 for all 26 reconciliation lines.

**Gold.** The Gold layer is a Kimball star schema [@kimball2013] with four fact tables (check-up, food day, watch day, outcome) and five dimensions (person, measure, guideline level, weekday, dataset), plus a flattened table with one row per person and 65 columns ({{F:star}}). All foreign keys are enabled and trusted.

{{FIG:star|diagrams/02_star_schema.png|Gold star schema. Arrows point from each fact to the dimensions it references (many to one); person_summary is the flattened dataset with one row per person.}}

**Semantic layer.** Business terms are defined once. Twenty-three measures (meta.measure) and 66 guideline levels (silver.guideline) carry their units, severities (0 normal to 3 serious), optional sex and age ranges, and the published source of every level. A single inline table-valued function, gold.fn_level(measure, value, age, sex), returns the level of a value, and every table, view, report, and the application call it. Business rules then combine levels ({{T:levels}}): blood pressure level is the worse of the systolic and diastolic levels [@whelton2018]; a sign of CKD is eGFR below 60 mL/min/1.73 m² or urine albumin-to-creatinine ratio of at least 30 mg/g [@kdigo2013]; the metabolic syndrome requires three of five signs [@grundy2005]; and a condition is unrecognized when a result is at the top guideline level and the participant answered that no doctor had ever told them about it. Rules that combine several tests use three-valued logic: the metabolic syndrome is 1 when three signs are present even if tests are missing, 0 when three signs can no longer be reached, and unknown otherwise.

{{TAB:rules|The 34 cleaning and business rules (meta.cleaning_rule); every Silver and Gold step logs the rule it applies.}}

{{TAB:levels|Guideline thresholds that define the outcomes (stored in silver.guideline with the source of each row).}}

**Quality gates and lineage.** Silver passes 35 gates (key uniqueness, referential integrity, allowed codes, plausible ranges, recomputation of derived flags from Bronze, agreement of the weekday in two independent sources, reconciliation balance, batch stamping) and Gold passes 16 gates (row counts and sums equal to Silver, trusted keys, exactly one guideline level per value, and every business rule recomputed by an independent formula). A failed gate stops the pipeline. Column-level lineage maps each of the 65 flattened Gold columns to its rules, Silver data, Bronze column, and original file, and every one of the 275 columns of the Bronze, Silver, and Gold tables carries a plain-language description stored in the database as an extended property. The entire pipeline is rebuilt from the original files by one command in about five minutes, including the models.

{{TAB:quality|Data-quality controls and their results in the final build.}}

### 3.3 Study population, features, and outcomes

The modelling population comprises NHANES adults aged 20–79 years with at least three complete wear days ({{N:model_people}} adults: {{N:women}} women and {{N:men}} men). Each outcome is defined from Gold levels ({{T:levels}}) and analyzed among adults with the corresponding test; the diagnosed-condition answers are never used as features. Features are organized as a nested ladder ({{T:ladder}}, {{F:ladderfig}}). The wrist features summarize the shape of the week on complete days:

{{EQ:mean steps = (1/D) Σ_d s_d,     SD steps = √[ Σ_d (s_d − mean steps)² / (D − 1) ] || weekend ratio = mean(s_d | weekend) / mean(s_d | weekday),     min steps = min_d s_d|3}}

where s_{d} is the step count of complete day d and D ≥ 3. Dietary features are the energy intake, sodium, total sugars, the shares of energy from carbohydrate, protein, and saturated fat (4, 4, and 9 kcal per gram), and fiber per 1,000 kcal [@dga2020]. For the application, the energy requirement combines the Mifflin–St Jeor resting energy [@mifflin1990] with an activity factor assigned from step categories [@tudorlocke2004]:

{{EQ:REE = 10 W + 6.25 H − 5 A + s,     kcal_need = REE × f(steps)|4}}

where W is weight (kg), H height (cm), A age (years), s = +5 for men and −161 for women, and f = 1.2, 1.375, 1.55, and 1.725 for fewer than 5,000, 5,000–7,499, 7,500–9,999, and at least 10,000 steps per day; the pairing of step groups with activity factors is a rule of this study and is labelled as such in the warehouse.

{{FIG:ladderfig|diagrams/03_ml_ladder.png|The feature ladder. The same people and models are evaluated at each step; the change from step 2 to step 3 measures what the wrist adds beyond age, sex, and home body measures.}}

{{TAB:ladder|Feature sets of the ladder.}}

### 3.4 Models and preliminaries

Four model families were compared ({{T:hyper}}); this subsection states the form each one fits. Logistic regression (LR) models the probability of the outcome for a person with standardized feature vector x as

{{EQ:p̂(x) = σ(β_{0} + βᵀx) = 1 / (1 + exp[−(β_{0} + βᵀx)])|5}}

and estimates the coefficients by minimizing the L2-penalized log-loss over the n training people [@pedregosa2011]:

{{EQ:min_{β} ½‖β‖² + C Σ_{i} [ −y_{i} log p̂_{i} − (1 − y_{i}) log(1 − p̂_{i}) ],     C = 1|6}}

Random forest (RF) averages T decision trees, each grown on a bootstrap sample of the training people with a random subset of the features considered at every split [@breiman2001]:

{{EQ:p̂_{RF}(x) = (1/T) Σ_{t} h_{t}(x),     T = 300|7}}

where h_{t}(x) is the share of positives in the leaf of tree t that x reaches. XGBoost builds an additive model of K trees f_{k}, adding each tree to reduce a regularized objective that is approximated at every round by a second-order Taylor expansion [@chen2016]:

{{EQ:L = Σ_{i} ℓ(y_{i}, ŷ_{i}) + Σ_{k} Ω(f_{k}),     Ω(f) = γJ + ½λ‖w‖²|8}}

where J is the number of leaves of a tree and w its leaf weights. The multilayer perceptron (MLP) passes the standardized features through two hidden layers of rectified linear units [@pedregosa2011]:

{{EQ:h_{1} = ReLU(W_{1}x + b_{1}),     h_{2} = ReLU(W_{2}h_{1} + b_{2}),     p̂ = σ(w_{3}ᵀh_{2} + b_{3})|9}}

with 16 and 8 units, and minimizes the log-loss plus the penalty (α/2n) Σ‖W‖², with α = 1, using the quasi-Newton L-BFGS solver. Finally, SHAP explains a prediction f(x) by the Shapley value of each feature j [@lundberg2017]:

{{EQ:φ_{j} = Σ_{S} [ |S|! (|F| − |S| − 1)! / |F|! ] · [ f_{x}(S ∪ {j}) − f_{x}(S) ]|10}}

where F is the set of features, the sum runs over the subsets S of F that do not contain j, and f_{x}(S) is the expected prediction when only the features in S are known. In every model, missing values are replaced by the median of the training part with an added missingness indicator, and LR and MLP standardize features; these steps are fitted inside each fold. Settings were fixed before seeing the results and were not tuned, so that every step of the ladder is evaluated with identical models.

{{TAB:hyper|Model settings (fixed, not tuned).}}

### 3.5 Evaluation protocol

Performance was estimated by stratified 5-fold cross-validation with a fixed seed; every person is scored by a model that did not see them, and the out-of-fold predictions are pooled. The area under the ROC curve (AUC) is reported with a 95 % confidence interval from 500 bootstrap resamples [@efron1993]. The gain from adding the wrist is the difference in AUC between step 3 and step 2 for the same people and the same model (the best model at step 3), with a paired bootstrap interval; a gain is called shown when the whole interval lies above zero, and a loss when it lies below. To report threshold-dependent metrics, each fold classifies a person as positive when the predicted risk is at least the outcome prevalence of the training part, a rule fixed before seeing the test part. {{T:metrics}} defines the metrics; ROC-AUC and the area under the precision–recall curve (PR-AUC, average precision) are threshold-free, and the Brier score measures the accuracy of the predicted risks [@saito2015; @chicco2020; @vancalster2019]. To assess stability the five folds were repeated with three seeds (15 folds per model). Screening utility was measured among adults never told they had diabetes as the share of hidden diabetes cases found when testing the top 20 % by predicted risk, compared with testing the oldest 20 % and with random selection. Calibration was assessed by reliability curves [@vancalster2019], and SHAP values of an XGBoost model explain predictions [@lundberg2017; @lundberg2020]. Leakage was controlled by design [@kaufman2012]: diagnosed-condition answers are never features, laboratory results and blood pressure are features only of the mortality models that explicitly add the check-up, and preprocessing is fitted inside folds.

{{TAB:metrics|Evaluation metrics (TP, TN, FP, FN: true and false positives and negatives; p̂ predicted risk; y observed outcome).}}

### 3.6 Experimental setup

Experiments ran on a laptop with an AMD Ryzen 7 7840HS processor (8 cores, 16 threads), 15.3 GB of memory, and Windows 11. The warehouse used SQL Server 2022 Express (16.0); the analysis used Python 3.12.3 with pandas 2.2.0, NumPy 1.26.4, scikit-learn 1.5.0 [@pedregosa2011], XGBoost 3.0.0 [@chen2016], SHAP 0.49.1, SciPy 1.13.0, matplotlib 3.9.2, and seaborn 0.13.2. All random seeds were fixed. The complete repeated cross-validation of 32 configurations (480 fits) took {{N:cv_seconds}} s.

## 4. Dataset Description and Exploratory Analysis

### 4.1 Coverage and dataset description

{{F:coverage}} aims to show how complete each component of the examination is before any modelling choice is made. Most laboratory tests and examination measures cover 92–97 % of the 5,417 adults aged 20–79 years and the dietary record 88 %, whereas fasting plasma glucose, triglycerides, and LDL cholesterol cover only 43–44 % because they were measured in the morning fasting subsample (44.4 % of adults), and a complete wear week was available for 57.0 %. The pattern is structural rather than random: missingness follows the design of the survey, not the health of the participant. Two consequences follow for modelling. The metabolic syndrome, which needs the fasting tests, is defined for fewer people, and the modelling population is restricted to adults with a wear week, so that every step of the ladder is evaluated on the same people. {{T:dataset}} summarizes the resulting dataset: 16 non-laboratory features, of which 15 are numeric and one (sex) is binary, and eight binary outcomes.

{{FIG:coverage|ml_outputs/eda_01_coverage.png|Coverage of each component among the 5,417 NHANES adults aged 20–79 years. Orange bars mark tests performed only in the morning fasting subsample.}}

{{TAB:dataset|Description of the modelling dataset (gold.vw_ml_features).}}

### 4.2 Statistical analysis

{{T:stats}} reports the descriptive statistics of the features. Age is nearly symmetric with a flat (platykurtic) distribution, while dietary variables and laboratory values are right-skewed and heavy-tailed: total sugars have a skewness of 2.86 and the urine albumin-to-creatinine ratio a skewness of 19.35 and kurtosis of 455.8, consistent with a minority with severe albuminuria. The step distribution has a mean of 10,047 and a median of 9,514 steps per day. Missingness is below 6 % for all non-laboratory features except the weekend-to-weekday ratio (11.1 %), which requires complete days of both kinds. Values beyond the interquartile-range rule were kept, because every value passed the plausible range of its measure in Silver and extreme values reflect real illness.

{{TAB:stats|Descriptive statistics of the features and laboratory values in the modelling dataset.}}

{{F:histograms}} shows the shape of eight features, with the objective of checking whether any of them needs a transformation. Age is nearly uniform between 20 and 79 years (skewness 0.05), as expected from a survey that samples by age group [@johnson2014], and mean sleep is nearly symmetric (0.31). Body mass index (1.39), the day-to-day standard deviation of steps (1.79), energy intake (2.03), and total sugars (2.86) are right-skewed, with the mean above the median in every case. Two anomalies stand out. At the low end of activity, 62 adults averaged fewer than 2,000 steps per day and 38 fewer than 1,000; because only complete wear days enter the mean, these are adults who wore the device and barely moved, not adults who removed it. At the high end of diet, 50 adults reported more than 5,000 kcal on their recall day. Both groups passed the plausibility ranges of Silver and were kept. The skewness matters little for the tree ensembles, whose splits depend only on the order of the values, and for LR and the MLP it is moderated by standardization; no transformation was therefore applied, so that every model sees the same features.

{{FIG:histograms|9_paper/figures/F_histograms.png|Histograms of eight features with their mean (orange) and median (dashed); values above the 99.5th percentile are not drawn.}}

{{F:classdist}} and {{T:targets}} describe the outcomes, with the objective of choosing suitable metrics. All eight are imbalanced: the positive class ranges from 4.7 % for death by 2019 (one death for 20.3 survivors) to 31.1 % for low HDL cholesterol, and the Shannon entropy ranges from 0.27 to 0.90 bits. The rarest outcomes, death (145 positives) and diabetes-range HbA1c (296), give the least information to learn from. Accuracy is therefore uninformative alone: predicting that nobody dies is 95.3 % accurate. The evaluation consequently emphasizes ROC-AUC, PR-AUC, MCC, and calibration, uses stratified folds so that every fold keeps the prevalence, and sets the classification threshold at the training prevalence rather than at 0.5.

{{FIG:classdist|9_paper/figures/F_class_distribution.png|Class distribution of the eight outcomes: adults with and without the outcome among those with the test, with the positive share and the imbalance ratio.}}

{{TAB:targets|Outcome distribution: prevalence, imbalance ratio (negatives/positives), and Shannon entropy.}}

### 4.3 Distributions by class and correlations

{{F:levelsfig}} translates every check-up value into its guideline level, with the objective of showing which abnormalities are common enough to model. Waist circumference is the most common abnormality (56.4 % above the sex-specific threshold), followed by obesity and low HDL cholesterol, while an eGFR below 60 mL/min/1.73 m² is uncommon in this age range. The split "normal" segments of HDL cholesterol and hemoglobin are not an anomaly: they are the separate levels for men and women. Because several thresholds depend on sex, sex is part of every step of the ladder.

{{FIG:levelsfig|ml_outputs/eda_03_levels.png|Every check-up result in its guideline level (green normal, amber borderline, orange abnormal, red serious).}}

{{F:violin}} compares eight features between adults with and without diabetes-range HbA1c, to see which features separate the classes before any adjustment. Age, body mass index, and waist circumference are clearly shifted upwards in the diabetes-range group, daily steps and the steps of the quietest day are lower, and sleep duration and fiber density barely differ. The steps of both groups have long upper tails, the anomaly that the histograms also show. Because the shifted features are correlated with each other (below), these univariate differences overstate what each feature adds once the others are known, which is the question the ladder answers.

{{FIG:violin|9_paper/figures/F_violin_by_diabetes.png|Distributions of eight features by HbA1c class (violin with interquartile box).}}

{{F:boxplots}} repeats the comparison for the metabolic syndrome with boxplots, which show the outliers explicitly. Adults with the syndrome were older (median 54 against 43 years) and larger (body mass index 31.8 against 25.0 kg/m², waist 108.1 against 88.5 cm), and they took fewer steps (median 8,403 against 10,357 per day; Mann–Whitney p < 10⁻¹⁷); fiber density was slightly lower (7.0 against 7.7 g per 1,000 kcal, p = 0.004), whereas sleep (7.4 h in both groups, p = 0.21) and the saturated-fat share of energy (10.6 % against 10.7 %, p = 0.75) did not differ. Points beyond 1.5 interquartile ranges made up 0–4.5 % of each feature and lie mostly above the boxes, consistent with the right skew. The waist difference is partly built in, because a large waist is one of the five signs of the syndrome [@grundy2005]; this explains why the syndrome reaches the highest AUC of all outcomes, and why that result is not read as evidence for the wrist.

{{FIG:boxplots|9_paper/figures/F_boxplots_metsyn.png|Boxplots of eight features by metabolic syndrome (whiskers at 1.5 interquartile ranges; points are outliers).}}

The pair plot ({{F:pairplot}}) examines pairs of features, to look for combinations that separate the classes better than single features do. The classes overlap heavily in every pair; steps decline with age, and body mass index and waist are strongly collinear. No pair shows a curved boundary that a non-linear model could exploit and a linear model could not, which anticipates the small differences between model families reported in Section 5.3.

{{FIG:pairplot|9_paper/figures/F_pairplot.png|Pair plot of age, body mass index, waist, and mean daily steps by HbA1c class (random sample of 1,500 adults).}}

{{T:corr}} reports Pearson and Spearman correlations and mutual information between each feature and three outcomes. Age, waist, and body mass index carry the largest associations with diabetes-range HbA1c (ρ = 0.23, 0.22, and 0.18) and the metabolic syndrome (waist ρ = 0.56, MI = 0.19 nats), while wrist features show weaker negative associations (mean steps ρ = −0.12 and −0.20). A sign of CKD is the exception: mean daily steps rank second after age (ρ = −0.18 against 0.25), ahead of body size. The mutual information confirms the same ordering without assuming linearity. The heatmap ({{F:heatmap}}) places these associations among the correlations between features: steps decrease with age (ρ = −0.14) and with body mass index (ρ = −0.18), and body mass index and waist are almost interchangeable (ρ = 0.91), so part of what the wrist records is age and body size. For modelling, this collinearity does not harm the tree ensembles or the penalized LR, but it divides the SHAP attribution between body mass index and waist (Section 5.9).

{{TAB:corr|Association of each feature with diabetes-range HbA1c, the metabolic syndrome, and a sign of CKD: Pearson r, Spearman ρ, and mutual information (MI, nats).}}

{{FIG:heatmap|9_paper/figures/F_correlation_heatmap.png|Spearman correlation between features and outcomes.}}

To check whether any linear combination of the features separates the classes, a principal component analysis of the 16 non-laboratory features ({{F:pca}}) was computed. The first component explains {{N:pca_pc1}} % of the variance and is dominated by energy intake, steps, and sodium, and the second explains {{N:pca_pc2}} % and is dominated by waist, body mass index, and energy intake. Adults with the metabolic syndrome are shifted towards one corner of the projection but overlap heavily with those without it; no linear direction of the 16 features separates the classes, which anticipates the moderate discrimination of the models. The anomalies are a few adults with extreme reported energy and sodium intake, who lie far along the first component; they were kept because their values passed the plausibility ranges.

{{FIG:pca|9_paper/figures/F_pca.png|Principal component projection of the 16 non-laboratory features, colored by metabolic syndrome.}}

### 4.4 Unrecognized abnormalities

{{F:hiddenfig}} and {{T:hidden}} quantify the problem that motivates screening: the share of adults whose result was at the top guideline level while they had never been told of the condition. A sign of CKD was the most frequently unrecognized condition (684 of 4,997 tested, 13.7 %), rising to 25.3 % at 60–79 years, followed by stage 2 blood pressure (269 of 5,070, 5.3 %), high total cholesterol (258 of 5,023, 5.1 %), and diabetes-range HbA1c (134 of 5,073, 2.6 %). These proportions are of the same order as the national estimates of low CKD awareness [@plantinga2008; @chu2020] and of undiagnosed diabetes based on a single test [@fang2022]. Because these conditions are silent, they are found only by testing, which is the decision that the screening analysis of Section 5.8 supports.

{{FIG:hiddenfig|ml_outputs/eda_06_hidden_by_age.png|Unrecognized abnormalities by age group: the result is at the top guideline level and the participant was never told of the condition.}}

{{TAB:hidden|Unrecognized abnormalities by age group (gold.vw_hidden_by_age_sex).}}

## 5. Results

### 5.1 Warehouse validation

The final build loaded 21 Bronze tables ({{N:bronze_rows}} rows), seven Silver tables ({{N:silver_rows}} rows), and ten Gold tables ({{N:gold_rows}} rows). All 35 Silver gates and 16 Gold gates passed, all 114 codebook counts were reproduced, the reconciliation balance was 0 on all 26 lines, no check-up value was rejected as implausible, and 159 linked mortality rows were rejected with a reason because the participant had no examination date. The rollback demonstration left every Silver table identical, and the Gold backup restored on a second database and answered the documented queries.

### 5.2 What each information source reveals

{{T:visibility}} and {{F:visfig}} report the best AUC at each step of the ladder. Age and sex alone discriminated diabetes-range HbA1c with an AUC of 0.725, stage 2 blood pressure with 0.734, and a sign of CKD with 0.712. Adding body mass index and waist increased the AUC substantially for the metabolic syndrome (0.654 to 0.876, partly by construction because waist is one of its signs), low HDL cholesterol (0.565 to 0.683), and diabetes-range HbA1c (0.725 to 0.788), and changed little for blood pressure, CKD, anemia, and high cholesterol. Adding the wrist raised the best AUC by at most 0.010 (sign of CKD) and lowered it by 0.038 for high total cholesterol; adding diet raised it by at most 0.018 (low HDL cholesterol). High total cholesterol was the least predictable outcome (best AUC 0.629, with age and body measures only).

{{FIG:visfig|ml_outputs/ml_01_visibility_map.png|Visibility map: best out-of-fold ROC-AUC of the four models at each step of the ladder.}}

{{TAB:visibility|Best out-of-fold ROC-AUC at each step of the ladder.}}

### 5.3 Model comparison

{{T:allmetrics}} reports eight metrics for every model and outcome with all features (mean ± SD over 15 folds). LR achieved the highest mean AUC for five of the eight outcomes (tied with RF for the metabolic syndrome): 0.788 ± 0.027 for diabetes-range HbA1c, 0.872 ± 0.019 for the metabolic syndrome, 0.736 ± 0.027 for stage 2 blood pressure, 0.730 ± 0.027 for a sign of CKD, and 0.704 ± 0.018 for low HDL cholesterol. For anemia, high cholesterol, and death a tree ensemble was ahead by 0.023, 0.012, and 0.003, less than one fold-to-fold standard deviation. RF achieved the highest recall for seven outcomes, XGBoost was slightly lower than RF, and the MLP was the weakest for every outcome (AUC 0.713 ± 0.039 for diabetes). At the prevalence threshold, the metabolic syndrome reached an F1 of 0.701 and an MCC of 0.566 with LR, while diabetes-range HbA1c reached a recall of 0.721, a precision of 0.211, and an MCC of 0.270. The MLP showed the highest accuracy for six outcomes (0.779 for diabetes) but the lowest MCC and the worst Brier score for every outcome, illustrating why accuracy is misleading under class imbalance [@chicco2020]. {{F:roc}} shows the ROC and precision–recall curves for diabetes-range HbA1c, and {{F:confusion}} the confusion matrices.

{{TAB:allmetrics|Performance of the four models with all 16 non-laboratory features (for death: age, sex, body measures, wrist, and the laboratory panel), mean ± SD over 3 × 5-fold cross-validation. Threshold metrics use the training-fold prevalence as cut-off.}}

{{FIG:roc|9_paper/figures/F_roc_pr_diabetes.png|ROC and precision–recall curves for diabetes-range HbA1c (out-of-fold, first repeat).}}

{{FIG:confusion|9_paper/figures/F_confusion_diabetes.png|Confusion matrices for diabetes-range HbA1c (mean of three repeats).}}

### 5.4 Stability, convergence, and generalization

The fold-to-fold standard deviation of the AUC was between 0.017 and 0.045 for all models and outcomes ({{F:stability}}), and LR, RF, and XGBoost overlapped in every outcome. The MLP reached the 400-iteration limit in all {{N:mlp_fits}} fits. {{T:convergence}}, {{T:generalization}}, and {{F:convfig}} show that this was not the cause of its weaker discrimination: raising the limit from 100 to 2,000 iterations lowered the training loss from 0.171 to 0.119 while the out-of-fold AUC stayed between 0.710 and 0.723. The MLP instead memorized the training data (training AUC 0.984 against 0.713 held out), as did RF and XGBoost to a lesser extent (gaps of 0.189 and 0.204), whereas LR generalized almost perfectly (0.810 against 0.790).

{{FIG:stability|9_paper/figures/F_stability.png|Stability of ROC-AUC across 15 cross-validation folds for every model and outcome.}}

{{TAB:convergence|Convergence of the MLP for diabetes-range HbA1c: L-BFGS iteration cap, iterations used, final training loss, and out-of-fold ROC-AUC (one 5-fold run).}}

{{TAB:generalization|Generalization gap: mean ROC-AUC on the training part and on the held-out part of each fold (one 5-fold run, all non-laboratory features).}}

{{FIG:convfig|9_paper/figures/F_convergence.png|Left: MLP out-of-fold AUC and training loss against the L-BFGS iteration cap. Right: AUC on the training part and on the held-out part of each fold.}}

### 5.5 Effect of preprocessing and computational cost

{{T:preprocessing}} varies one preprocessing choice at a time for LR and XGBoost on the seven check-up outcomes (one 5-fold run with seed 42; paired bootstrap 95 % intervals for the change). Removing the missingness indicator changed the AUC by at most 0.006 in absolute value, and only one change, +0.006 for stage 2 blood pressure with LR, had an interval excluding zero, so with missingness below 6 % for most features the indicator neither helped nor hurt. Removing standardization, in contrast, lowered the AUC of LR significantly for diabetes-range HbA1c (−0.034, 95 % CI −0.047 to −0.019), the metabolic syndrome (−0.030, −0.041 to −0.020), and low HDL cholesterol (−0.025, −0.037 to −0.014). {{T:lrscaling}} shows that the cause is numerical rather than statistical: without standardization the L-BFGS solver reached its 3,000-iteration limit in every fold, with or without the penalty of Eq. (6), because features measured in thousands (steps, kilocalories, sodium) next to binary ones make the optimization ill-conditioned; even with 20,000 iterations it stopped at an AUC of 0.763, whereas a Newton solver on the same unscaled features converged in 6 iterations and reached 0.789, against 0.790 with standardization. Restricting the analysis to complete cases discarded 16–17 % of the adults without improving discrimination: the AUC of LR for diabetes-range HbA1c was 0.792 on 2,487 adults against 0.790 on 3,006, and that of XGBoost fell for high total cholesterol (0.532 against 0.562) and a sign of CKD (0.689 against 0.705), although these complete-case estimates come from a smaller and different set of people.

{{TAB:preprocessing|Effect of preprocessing on out-of-fold ROC-AUC (one 5-fold run, seed 42, all non-laboratory features). Paper protocol with its 95 % bootstrap CI; Δ is the paired change with its 95 % CI in brackets; complete cases with their number of adults.}}

{{TAB:lrscaling|Why logistic regression needs standardization: diabetes-range HbA1c, same folds and features.}}

{{T:compute}} reports the computational cost for diabetes-range HbA1c on the laptop of Section 3.6 ({{N:train_n}} training people per fold, {{N:inputs}} inputs including the missingness indicators). LR fitted in {{N:fit_lr}} s per fold, XGBoost in {{N:fit_xgb}} s, RF in {{N:fit_rf}} s, and the MLP in {{N:fit_mlp}} s, about {{N:fit_ratio}} times LR. Scoring 1,000 people took {{N:pred_lr}} ms with LR and {{N:pred_rf}} ms with RF, whose 300 trees hold {{N:size_rf}} nodes against {{N:size_lr}} coefficients for LR. All four models are cheap at this scale; the practical difference is that LR can be evaluated in a browser from its coefficients, which is why the application uses it (Section 5.11). By comparison, the tuned fuzzy k-nearest-neighbour classifier of Salem et al. has a time complexity of O(kn²d), quadratic in the number of people [@salem2022], whereas the prediction cost of LR and the MLP does not depend on the size of the training set.

{{TAB:compute|Computational cost of the four models for diabetes-range HbA1c (5-fold cross-validation, all non-laboratory features).}}

### 5.6 Incremental value of the wrist

{{T:adds}} and {{F:addsfig}} report the paired change in AUC when the wrist features are added to age, sex, body mass index, and waist. No outcome showed a gain whose 95 % interval excluded zero. The largest point estimates were +0.010 for a sign of CKD (−0.002 to 0.021) and +0.006 for low HDL cholesterol (−0.001 to 0.013), and the change for diabetes-range HbA1c was −0.003 (−0.007 to 0.002). For high total cholesterol, adding the wrist made the best model, RF, significantly worse (−0.031, −0.055 to −0.007), because five additional weak features gave the trees more noise to fit.

{{TAB:adds|Change in out-of-fold ROC-AUC when the wrist features are added (step 3 versus step 2), same people and model, paired bootstrap 95 % CI.}}

{{FIG:addsfig|ml_outputs/ml_02_watch_adds.png|Change in ROC-AUC from adding the wrist to age, sex, BMI, and waist (95 % paired bootstrap interval).}}

### 5.7 The wrist and the laboratory for mortality

For death by 31 December 2019 ({{N:deaths}} deaths among {{N:death_people}} adults), the best of the four models reached an AUC of {{N:auc_watch}} with age, sex, body measures, and the wrist, {{N:auc_check}} with the laboratory check-up instead of the wrist, and {{N:auc_both}} with both ({{T:death}}, {{F:deathfig}}). The 95 % bootstrap intervals of the three models overlap widely, indicating that over this follow-up the wrist and the laboratory panel carry largely overlapping information about mortality once age and body measures are known.

{{TAB:death|Discrimination of death by 2019 at each step of the ladder (best model, ROC-AUC).}}

{{FIG:deathfig|ml_outputs/ml_03_death.png|Death by 2019: ROC-AUC at each step of the ladder (random forest, 95 % bootstrap interval).}}

### 5.8 Screening utility

Although the wrist did not improve discrimination beyond body measures, the model that uses age, sex, body measures, and the wrist ranks adults usefully ({{F:screening}}). Among {{N:never_told}} adults never told they had diabetes, {{N:hidden_cases}} had diabetes-range HbA1c. Testing the 20 % with the highest predicted risk found {{N:found_model}} of them ({{N:found_model_pct}} %), against {{N:found_age}} ({{N:found_age_pct}} %) when testing the oldest 20 % and about {{N:found_random}} at random. Applied to all adults, flagging the top 20 % for an HbA1c test found {{N:flag_found}} of {{N:flag_cases}} diabetes-range cases with {{N:flag_normal}} normal tests (precision {{N:flag_precision}}).

{{FIG:screening|ml_outputs/ml_04_screening.png|Share of the hidden diabetes cases found against the share of adults tested, for the model, for age alone, and at random.}}

### 5.9 Explanation and calibration

SHAP values of the XGBoost model for diabetes-range HbA1c ({{F:shap}}) rank age first and waist second, by a wide margin, followed by total sugars and the carbohydrate share of energy; sex, mean daily steps, and body mass index follow with similar small contributions. Body mass index ranks low because waist already carries its information (ρ = 0.91), and the negative correlation of reported sugars with diabetes-range HbA1c ({{T:corr}}) suggests that people who know they have high blood sugar eat less sugar, a reverse association that a cross-sectional model cannot separate from cause. The reliability curves of the logistic models for diabetes-range HbA1c, stage 2 blood pressure, and a sign of CKD lie close to the diagonal at low and moderate risks, with a slight overestimation in the highest-risk bin of the first two ({{F:calibration}}), so their risks can be read approximately as probabilities, which the application uses.

{{FIG:shap|ml_outputs/ml_06_shap_global.png|Mean absolute SHAP value of each feature for diabetes-range HbA1c (XGBoost, all non-laboratory features).}}

{{FIG:calibration|ml_outputs/ml_05_calibration.png|Calibration of the best step-3 models for three outcomes (quantile bins of out-of-fold risk).}}

### 5.10 Comparison with previous studies

{{T:compare}} places the results among studies with related questions. The AUC of 0.786 for diabetes-range HbA1c from age, sex, body measures, and the wrist (0.788 with diet added) is close to the 0.835 reported for diagnosed or undiagnosed diabetes from anthropometric and history variables, which included family history and hypertension [@yu2010], and to the 0.830 obtained when a smartphone photoplethysmography score was combined with age, sex, race, and body mass index [@avram2020]. Wearable heart-rate models have reported higher values for diabetes (0.845) and blood pressure (0.809) [@ballinger2018], but from a different population and signal, and without isolating the contribution of demographics. For mortality, the best AUC of 0.758 with the wrist is below the values reported among adults aged 50–85 years wearing a hip accelerometer in NHANES 2003–2006, where the total activity count alone reached 0.771 and a cross-validated model rose from 0.798 without to 0.838 with activity measures [@smirnova2020]. That study predicted five-year mortality in an older population with many more events (297), whereas the present cohort spans 20–79 years and has 145 deaths; and in contrast to its finding, adding the wrist to age and body measures did not change the discrimination of death here.

{{TAB:compare|Comparison with previous studies (AUC as reported in each study).}}

### 5.11 Application

The Gold layer and the stored models serve a bilingual (English and Arabic) single-file application. A user enters age, sex, weight, height, waist, and average steps and sleep, or imports a Fitbit export; the logistic models compute the risk of each check-up abnormality in the browser, rank the tests by risk relative to the population average, and state when no test stands out. The application also computes the energy requirement of Eq. (4), a target that subtracts 500 kcal for a body mass index of 25 or more [@nhlbi1998], and limits for sodium, fiber, and saturated fat from the Dietary Guidelines [@dga2020]. Inputs outside plausible ranges are rejected, and every recommendation is labelled as guidance rather than diagnosis.

## 6. Discussion

The central finding is that, in a population of U.S. adults with a measured week of wrist activity, the wrist did not reveal the annual check-up beyond what age, sex, and two tape-and-scale measurements already reveal. This agrees with the observation that adding demographics and body mass index to a smartphone signal raised the AUC for diabetes from 0.766 to 0.830 [@avram2020]: much of the apparent signal of a wearable is the body that wears it. The unadjusted comparisons of Section 4 show why a naive analysis would conclude otherwise: adults with diabetes-range HbA1c took fewer steps ({{F:violin}}), but steps also fall with age and body mass index ({{F:heatmap}}), and once age and body size are known the steps add nothing measurable. The finding does not contradict the association of steps with mortality [@paluch2022; @saintmaurice2020]: association is not incremental discrimination, and the mortality analysis shows that the wrist carries information about death similar to that of the laboratory panel when either is added to age and body measures.

The model comparison supports the view that, on medium-sized clinical tabular data, flexible models offer no advantage over logistic regression [@christodoulou2019] and that neural networks trail tree ensembles [@grinsztajn2022; @shwartzziv2022]. The convergence analysis adds a diagnosis rather than a ranking: the MLP did not fail for lack of training but because it fitted noise, and the same mechanism explains why the random forest lost discrimination for high cholesterol when weak wrist features were added. In a setting where interpretable models perform as well, they should be preferred [@rudin2019], and the application therefore runs the logistic models, whose coefficients can be inspected and whose risks are calibrated.

The screening result shows a practical role for the wrist that discrimination statistics alone hide. A model using information that a person can provide at home found 49 % of the hidden diabetes cases by testing 20 % of adults, more than an age-only rule and two and a half times random testing. A self-assessment score built from similar information has been proposed for diabetes screening [@bang2009]; the present work extends this idea to a ranked list across several tests, and shows that the ranking is driven mainly by body size and age.

The warehouse is part of the contribution, not only its means. Claims about incremental value are sensitive to who is included, how each value is defined, and whether information leaks; recording each rule in plain language, reconciling every row, and storing the model results with their run identifiers make each number in this paper traceable to its source file, in line with provenance and data-quality principles [@buneman2001; @simmhan2005; @kahn2016; @wilkinson2016]. The semantic layer prevents a common source of inconsistency, because a threshold such as the sex-specific HDL limit is defined once and used by every report, model, and screen. A single command rebuilds every layer and model from the original files, which supports reproducibility [@sandve2013; @akhlaghi2021].

## 7. Limitations and Threats to Validity

**Internal validity.** The check-up and the wear week were measured at the same time, so the analyses are cross-sectional and no causal claim is made. Each laboratory test was performed once, whereas clinical diagnoses of CKD and hypertension require repeated measurements, so the outcomes are signs rather than diagnoses, as also noted for undiagnosed diabetes [@fang2022]. The metabolic syndrome counts measured signs only; treated participants are not counted as having a sign.

**Construct validity.** The wrist device was a research accelerometer and steps were derived by a self-supervised model [@small2024]; consumer devices may count steps differently, which is why the Fitbit users are reported separately. One recorded day of diet is noisy for an individual [@ahluwalia2016]. The activity factors paired with step categories are a rule of this study.

**Statistical conclusion validity.** Hidden diabetes cases are few (79 among adults with a wear week), so the screening comparison has limited precision, and deaths are few (145), giving wide intervals for mortality. Model settings were not tuned; tuning might improve the non-linear models slightly but was avoided to keep the ladder comparison fair. Missing values were imputed with the median and a missingness indicator inside folds; multiple imputation [@sterne2009; @rubin1976] might change individual estimates but not the comparison between ladder steps, which uses the same people.

**External validity.** NHANES 2013–2014 represents U.S. adults when survey weights are used; the analyses are unweighted and describe the sample. The results may differ in other populations, devices, or periods, and no external validation cohort was available. Wearable data raise re-identification concerns even when de-identified [@chikwetu2023]; this study uses only public de-identified data, and the application keeps a user's data in the browser.

## 8. Conclusion

This study asked what a wrist accelerometer adds to the annual check-up once age, sex, and home body measures are known. To answer it, five public sources were integrated into a lineage-preserving medallion warehouse with a guideline-based semantic layer, and four model families were compared on a nested feature ladder with paired bootstrap tests. The warehouse reconciled every source row, passed all 51 quality gates, and reproduced all 114 codebook counts, so that every number in this paper can be traced to its source file. Across eight outcomes, the wrist did not improve discrimination beyond age, sex, body mass index, and waist circumference; logistic regression performed as well as more flexible models, the neural network overfitted, and preprocessing mattered through standardization rather than through the handling of missing values. A model based on home-measurable information nonetheless found {{N:found_model_pct}} % of the hidden diabetes cases by testing 20 % of adults, and a sign of chronic kidney disease emerged as the most frequently unrecognized abnormality. The main limitations are the cross-sectional design, a single wear week and recall day, unweighted analyses, and the small numbers of deaths and hidden cases. Future work will add richer wrist signals such as heart rate and its variability, use survey weights and multiple imputation, validate the screening ranking in an external cohort, and extend the warehouse to longitudinal measurements so that changes over time, rather than a single week, can be related to changes in laboratory values.

## Declarations

**Data availability.** All data are public: NHANES 2013–2014 and the NCHS linked mortality file (CDC), the NHANES minute-level step counts (PhysioNet), and the Fitbit dataset (Zenodo 53894). The pipeline code, warehouse scripts, notebooks, and application are available from the authors on request.

**Ethics.** NHANES protocols were approved by the NCHS Research Ethics Review Board and participants provided written informed consent. This secondary analysis of public de-identified data required no additional approval.

**Conflicts of interest.** The authors declare no conflicts of interest.

**Funding.** This research received no external funding.

**Author contributions.** Following the CRediT taxonomy: Abdelrahman Mohamed Mohamed Elghandour: conceptualization, methodology, software, data curation, formal analysis, investigation, validation, visualization, writing (original draft), writing (review and editing), and project administration. Ahmed Reda Fayed: writing (original draft) and visualization. Omar M. Elzeki: supervision.
