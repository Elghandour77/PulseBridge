% TITLE: Can a Wrist Accelerometer See the Annual Check-Up? A Lineage-Preserving Data Warehouse and Machine-Learning Evaluation on NHANES 2013–2014
% AUTHORS: [Author 1 First Last]¹, [Author 2 First Last]¹, [Author 3 First Last]¹, Omar M. Elzeki¹
% AFFILIATION: ¹Department of Cybersecurity Engineering, Faculty of Computer Science and Engineering, New Mansoura University, New Mansoura, Egypt
% CORRESPONDING: Corresponding author: [name], [university e-mail]

## Abstract

Wrist devices record activity and sleep every day, whereas laboratory check-ups are rare and many abnormal results go unrecognized. This study asks how much of an annual check-up a wrist accelerometer reveals once age, sex, and home body measures are known. We built PulseBridge, a lineage-preserving medallion (Bronze–Silver–Gold) data warehouse on SQL Server that integrates NHANES 2013–2014, minute-level wrist step counts, the linked mortality file, Fitbit records, and clinical guidelines encoded as data; it reconciles every source row, passes 51 automated quality gates, and reproduces all 114 published codebook counts. Among {{N:model_people}} adults with at least three complete wear days, logistic regression (LR), random forest, XGBoost, and a multilayer perceptron (MLP) were compared on a nested feature ladder for eight outcomes with stratified cross-validation and paired bootstrap tests. Body measures raised the AUC for diabetes-range HbA1c from 0.725 to 0.788, but the wrist improved no outcome with 95 % confidence and worsened high total cholesterol (ΔAUC −0.031, 95 % CI −0.055 to −0.007). LR matched or outperformed the non-linear models, the MLP overfitted (training AUC 0.984 against 0.713 held out), and LR without standardization lost up to 0.034 AUC because its solver did not converge. Testing the 20 % of adults at highest predicted risk found 39 of 79 hidden diabetes cases, against 34 for the oldest 20 %. A bilingual offline application applies the models and guideline levels to one person. Wrist activity therefore complements, but does not replace, laboratory screening.

**Index Terms**—Accelerometry, data lineage, data warehouse, explainable AI, machine learning, NHANES, screening, wearable devices.

## Introduction

Wearable sensors have moved health measurement into daily life [@andreuperez2015; @dunn2018; @bayoumy2021], and machine learning on routinely collected data now supports diagnosis and risk prediction [@rajkomar2019; @topol2019]. A smartwatch application screened 419,297 participants for atrial fibrillation [@perez2019], and more daily steps are associated with lower all-cause mortality [@paluch2022; @saintmaurice2020].

Much disease that matters for prevention, however, is silent and is found only by laboratory tests. Undiagnosed diabetes in U.S. adults has remained stable for three decades [@fang2022; @menke2015], only 9.2 % of adults with stage 3 chronic kidney disease (CKD) in NHANES 2003–2004 knew of it [@plantinga2008], and blood pressure was controlled in 53.8 % of adults with hypertension in 2013–2014 [@muntner2020]. Because a wrist device is worn daily and a check-up is not, a natural question is whether the signals it records reveal which abnormality a person is likely to have, and so which test to request first.

Earlier work suggests a positive answer. Consumer wearables predicted clinical laboratory values [@dunn2021], smartphone photoplethysmography detected diabetes with an AUC of 0.766 [@avram2020], wearable heart-rate sequences reached 0.845 for diabetes [@ballinger2018], and tuned classifiers diagnose diabetes and heart disease from clinical attributes [@salem2022; @elhasnony2022]. Three gaps remain. First, few studies measure what the wearable adds beyond information anyone can measure at home; when age, sex, race, and body mass index (BMI) were added to the smartphone score, its AUC rose from 0.766 to 0.830 [@avram2020]. Second, many comparisons use small benchmarks and report accuracy without calibration or confidence intervals, although a review of 71 studies found no benefit of machine learning over logistic regression at low risk of bias [@christodoulou2019] and deep models rarely beat tree ensembles on tabular data [@shwartzziv2022]. Third, the pipelines behind such studies are rarely auditable [@simmhan2005; @weiskopf2013]. This paper addresses these gaps with the following contributions:

- A lineage-preserving medallion warehouse that integrates five public sources with row-level reconciliation, 51 quality gates, a reproduction of 114 codebook counts, and column-level lineage.
- A semantic layer that stores 66 guideline levels from twelve guidelines as data, so that outcomes such as a sign of CKD or the metabolic syndrome become testable business rules.
- A feature-ladder evaluation of what the wrist adds beyond age, sex, and body measures for eight outcomes, with paired bootstrap tests, four model families, eight metrics, and convergence, preprocessing, and cost analyses.
- A screening analysis that ranks adults for a diabetes test using information available at home.
- A bilingual offline application that applies the models and guideline levels to one person, plans activity and diet from published guidelines, and prints a one-page summary for a clinician, with a usability protocol based on the System Usability Scale.

Section II reviews related work, Section III describes the data, warehouse, models, protocol, and application, Section IV the exploratory analysis, Section V the results, Section VI the discussion and limitations, and Section VII concludes.

## Related Work

### Wearable Signals and Health Outcomes

Dunn et al. predicted clinical laboratory values from the heart rate, skin temperature, electrodermal activity, and movement recorded by consumer wearables [@dunn2021], and Li et al. separated insulin-sensitive from insulin-resistant individuals with wearable biosensors [@li2017]. Avram et al. trained a deep network on smartphone photoplethysmography from 53,870 individuals (AUC 0.766 for prevalent diabetes, 0.830 with demographics and BMI) [@avram2020], and Ballinger et al. reported AUCs of 0.845, 0.744, and 0.809 for diabetes, high cholesterol, and high blood pressure from 57,675 person-weeks of heart-rate data [@ballinger2018]. In NHANES, accelerometry measures were among the strongest predictors of five-year mortality in adults aged 50–85 years (AUC 0.771 for the total activity count) [@smirnova2020]. The minute-level step counts used here were produced by a self-supervised step-detection model for wrist accelerometers [@small2024] and released for NHANES 2011–2014 [@koffman2024].

### Machine Learning for Cardiometabolic Screening

Bang et al. built a logistic self-assessment score for undiagnosed diabetes from NHANES 1999–2004 [@bang2009], and Yu et al. reported support-vector-machine AUCs of 0.835 and 0.732 from anthropometric and history variables [@yu2010]. Most other studies use small clinical datasets. On the Pima Indian Diabetes Dataset, Hasan et al. tuned a weighted ensemble [@hasan2020], Joshi and Dhakal used logistic regression and decision trees [@joshi2021], and Salem et al. combined outlier rejection, imputation, standardization, and feature selection with a grid-search-tuned fuzzy k-nearest-neighbour classifier, reaching an accuracy of 90.63 % and an AUC of 94.13 % at a time complexity of O(kn²d) [@salem2022]. For heart disease, El-Hasnony et al. reduced the cost of labelling clinical records with multi-label active learning [@elhasnony2022], and for CKD several classifiers were compared on the UCI dataset [@chittora2021; @khan2020ckd]. These datasets include laboratory inputs such as plasma glucose or creatinine, so they predict a laboratory-defined condition from laboratory data. At the population level, Shams et al. related the diets of 170 countries to COVID-19 death rates and found elastic net the most efficient of three regressors under 20-fold cross-validation [@shams2021].

### Evaluation, Explainability, and Data Warehousing

A systematic review found no performance benefit of machine learning over logistic regression at low risk of bias and noted that calibration was not addressed in 79 % of studies [@christodoulou2019]. Reporting guidelines ask for discrimination, calibration, and transparent validation [@collins2024; @steyerberg2014]; for imbalanced outcomes, precision–recall curves [@saito2015] and the Matthews correlation coefficient (MCC) [@chicco2020] are more informative than accuracy, and target leakage inflates results [@kaufman2012]. Interpretable models should be preferred in high-stakes decisions when they perform comparably [@rudin2019]; the black-box nature of deep models has restricted their clinical use [@singh2020], and SHAP explains model outputs post hoc [@lundberg2020; @ahmed2024]. On the data side, dimensional modelling [@kimball2013] and the medallion layering of lakehouse platforms [@armbrust2021] organize analytical data, provenance research records where each data item came from and how it was derived [@simmhan2005], data-quality frameworks define completeness, correctness, and plausibility [@wang1996; @kahn2016], and the FAIR principles and reproducibility rules motivate pipelines that rebuild end to end [@wilkinson2016; @sandve2013].

{{TAB:related|Summary of related studies and their limitation for the present question}}

{{T:related}} shows that wearable studies rarely separate the contribution of the wearable from that of age and body size, screening studies rarely include wearable data, and neither group reports the provenance of its data. This study joins both lines on one population.

## Materials and Methods

The study follows the knowledge discovery in databases process [@fayyad1996]: selection of the sources and the modelling population, preprocessing in the Silver layer, transformation into features and guideline-based outcomes in Gold, data mining with four classifiers, and interpretation and evaluation with paired tests, SHAP, calibration, and a screening analysis. The warehouse serves the first three steps, and the models are the core of the analysis.

### Data Sources

NHANES 2013–2014 is a cross-sectional survey of the U.S. civilian non-institutionalized population [@johnson2014; @nhanes2013]. It provides demographics, a laboratory panel (glycated hemoglobin (HbA1c), fasting glucose, total and HDL cholesterol, triglycerides, LDL cholesterol, creatinine, urine albumin-to-creatinine ratio (ACR), blood count), body measures, blood pressure, four questions on previously diagnosed conditions, the first 24-h dietary recall [@ahluwalia2016], and daily summaries of a wrist accelerometer worn for up to nine days. Minute-level step counts for the same participants came from the PhysioNet release [@koffman2024; @goldberger2000] and were summed to daily steps, mortality to 31 December 2019 from the NCHS linked mortality file [@nchs2019], daily steps and sleep of 35 Fitbit users from Zenodo [@furberg2016] (kept as a separate group), and clinical thresholds from published guidelines [@ada2024; @ncep2002; @grundy2005; @kdigo2013; @who2011; @whelton2018; @watson2015; @tudorlocke2004; @dga2020], stored as data.

### Warehouse Architecture

PulseBridge follows the medallion pattern ({{F:system}}) [@armbrust2021] in one SQL Server 2022 database with bronze, silver, gold, audit, meta, and ml schemas.

{{FIG:system|diagrams/01_proposed_system.png|Proposed system. Five public sources are extracted into 21 landing files, loaded unchanged into Bronze, cleaned in one transaction into Silver, and modelled as a star schema with a semantic layer in Gold; model results are written back to the ml schema and served to reports and the application.}}

**Extract and Bronze.** A Python step reads the original files (SAS transport, fixed-width, compressed CSV, ZIP) into 21 landing files that keep the used columns without changing a value, and a manifest records the counts and SHA-256 digest of every file. Each landing file is bulk-loaded unchanged into a Bronze text table (21 tables, {{N:bronze_rows}} rows). A publisher check recomputes from Bronze each frequency count printed in the CDC codebooks; all {{N:codebook_lines}} were reproduced.

**Silver.** Six typed tables and a reject log are loaded inside one transaction, so that a failure leaves the layer unchanged, and every step cites one of {{N:silver_rules}} plain-language cleaning and business rules. Silver keeps adults aged 20–79 years, defines a complete wear day (days 2–8, at least 1,368 worn minutes of which at least 600 awake, at most 10 quality flags), averages the blood-pressure readings, and computes the estimated glomerular filtration rate with the race-free CKD-EPI 2021 equation [@inker2021]:

{{EQ:eGFR = 142 × min(Scr/κ, 1)^α || × max(Scr/κ, 1)^−1.200 × 0.9938^Age × 1.012^F|1}}

where Scr is serum creatinine (mg/dL), κ = 0.7 (female) or 0.9 (male), α = −0.241 (female) or −0.302 (male), and F = 1 for women and 0 for men. For every Bronze table and check-up measure, a reconciliation view verifies, with each term counted by a separate query,

{{EQ:Bronze rows = Silver rows + not applicable || + out of study + duplicates + rejected|2}}

**Gold and semantic layer.** Gold is a Kimball star schema [@kimball2013] with four fact tables, five dimensions, and a flattened table of one row per person (65 columns). Twenty-three measures and 66 guideline levels carry units, severities, optional sex and age ranges, and the published source of every level, and one function, gold.fn_level(measure, value, age, sex), returns the level of any value for every table, report, and the application. Business rules combine levels ({{T:levels}}): a sign of CKD is eGFR below 60 mL/min/1.73 m² or ACR of at least 30 mg/g [@kdigo2013], the metabolic syndrome needs three of five signs [@grundy2005] with three-valued logic when tests are missing, and a condition is unrecognized when a result is at the top level and the participant was never told of it.

{{TAB:levels|Guideline thresholds that define the outcomes}}

**Quality gates and lineage.** Silver passes 35 gates (keys, referential integrity, codes, plausible ranges, recomputed flags, reconciliation) and Gold 16 (counts equal to Silver, trusted keys, one level per value, business rules recomputed independently); a failed gate stops the pipeline. Column-level lineage maps every Gold column to its rules, Silver and Bronze columns, and original file, and a data dictionary generated from the database documents every Gold table and column with its meaning, lineage, rules, guideline levels, and value statistics. {{T:journey}} shows what happened to every source row on its way to Silver, and one command rebuilds every layer and model in about five minutes.

{{TAB:journey|What happened to the data: source rows in Bronze and their fate in Silver (each line balances by (2)); rules as in the text}}

### Population, Features, and Outcomes

The modelling population comprises {{N:model_people}} adults aged 20–79 years ({{N:women}} women, {{N:men}} men) with at least three complete wear days. Each outcome is defined from Gold levels and analyzed among adults with the test; diagnosed-condition answers are never features. Features form a nested ladder ({{T:ladder}}), so that the change from step 2 to step 3 measures what the wrist adds beyond age, sex, and home body measures. The wrist features summarize the week of complete days d = 1, …, D (D ≥ 3) with step counts s_{d}:

{{EQ:mean = (1/D) Σ_{d} s_{d},    min = min_{d} s_{d} || SD = √[ Σ_{d} (s_{d} − mean)² / (D − 1) ] || ratio = mean_{we}(s_{d}) / mean_{wd}(s_{d})|3}}

where we and wd denote weekend and weekday days; mean sleep completes the set. Dietary features are energy intake, sodium, total sugars, the energy shares of carbohydrate, protein, and saturated fat, and fiber per 1,000 kcal [@dga2020].

{{TAB:ladder|Feature sets of the ladder}}

### Models and Preliminaries

Four model families were compared with settings fixed before seeing the results. LR models the probability of the outcome for a standardized feature vector x as

{{EQ:p̂(x) = 1 / (1 + exp[−(β_{0} + βᵀx)])|4}}

and minimizes the L2-penalized log-loss with C = 1 and the L-BFGS solver [@pedregosa2011]:

{{EQ:min_{β} ½‖β‖² + C Σ_{i} [ −y_{i} log p̂_{i} || − (1 − y_{i}) log(1 − p̂_{i}) ]|5}}

Random forest (RF) averages T = 300 trees grown on bootstrap samples with random feature subsets and at least 10 people per leaf [@breiman2001]:

{{EQ:p̂_{RF}(x) = (1/T) Σ_{t} h_{t}(x)|6}}

where h_{t}(x) is the share of positives in the leaf of tree t that x reaches. XGBoost adds trees f_{k} to minimize a regularized objective approximated by a second-order expansion [@chen2016]:

{{EQ:L = Σ_{i} ℓ(y_{i}, ŷ_{i}) + Σ_{k} Ω(f_{k}), || Ω(f) = γJ + ½λ‖w‖²|7}}

where J is the number of leaves and w the leaf weights (300 trees, depth 3, learning rate 0.05, row and column subsampling 0.8). The MLP passes standardized features through two ReLU layers of 16 and 8 units,

{{EQ:h_{1} = ReLU(W_{1}x + b_{1}),  h_{2} = ReLU(W_{2}h_{1} + b_{2}), || p̂ = σ(w_{3}ᵀh_{2} + b_{3})|8}}

and minimizes the log-loss plus (α/2n) Σ‖W‖² with α = 1 by L-BFGS (400 iterations). SHAP explains a prediction by the Shapley value of each feature j [@lundberg2020]:

{{EQ:φ_{j} = Σ_{S} [ |S|! (|F| − |S| − 1)! / |F|! ] || · [ f_{x}(S ∪ {j}) − f_{x}(S) ]|9}}

where F is the feature set, S ranges over the subsets without j, and f_{x}(S) is the expected prediction when only S is known. Missing values are replaced by the training median with a missingness indicator, and LR and the MLP standardize features; all preprocessing is fitted inside each fold.

### Evaluation Protocol and Setup

Performance was estimated by stratified 5-fold cross-validation with pooled out-of-fold predictions, and the AUC is reported with a 95 % confidence interval from 500 bootstrap resamples [@efron1993]. The gain from the wrist is the paired difference in AUC between steps 3 and 2 for the same people and model (the best at step 3), with a paired bootstrap interval; a gain or loss is called shown when the whole interval lies on one side of zero. Threshold metrics (accuracy, precision, recall, specificity, F1, MCC) classify a person as positive when the predicted risk is at least the training-fold prevalence, a rule fixed in advance; the area under the precision–recall curve (PR-AUC) and the Brier score complete the set [@saito2015; @chicco2020; @vancalster2019]. Stability uses three seeds (15 folds per model). Screening utility is the share of hidden diabetes cases found when testing the top 20 % by predicted risk among adults never told they had diabetes, against testing the oldest 20 % and random testing. Leakage was controlled by design [@kaufman2012]: diagnosed-condition answers are never features, laboratory values enter only the mortality models that explicitly add the check-up, and preprocessing is fitted inside folds. Experiments ran on a laptop with an AMD Ryzen 7 7840HS processor (8 cores) and 15.3 GB of memory, with SQL Server 2022 Express, Python 3.12.3, scikit-learn 1.5.0 [@pedregosa2011], XGBoost 3.0.0, and SHAP 0.49.1, with fixed seeds; the repeated cross-validation of 32 configurations (480 fits) took {{N:cv_seconds}} s.

### Application and Usability Evaluation

**Application.** The results are served to a single-file browser application that runs offline in English or Arabic; nothing a user types leaves the device. It embeds the guideline levels of the semantic layer and one logistic model per check-up outcome, fitted on all adults with six inputs a person can give at home: age, sex, BMI, waist, mean daily steps, and mean sleep (out-of-fold AUC {{N:app_auc_min}}–{{N:app_auc_max}}). Five tests (blood sugar, blood fats, blood pressure, kidney, and blood count) are ranked by the ratio of the predicted risk to the prevalence, tests whose result the user already knows are marked, and sliders for weight, waist, steps, and sleep show how each risk moves. Typed laboratory results receive the level returned by gold.fn_level, creatinine becomes eGFR by (1), eGFR and ACR are placed on the KDIGO risk map [@kdigo2013], and the metabolic syndrome follows the three-valued rule of Gold. Energy expenditure is the resting energy of the Mifflin–St Jeor equation [@mifflin1990] times an activity factor chosen by step count [@tudorlocke2004], a pairing that is a rule of this study, plus the net energy of reported workouts, (MET − 1) × weight (kg) × duration (h), with MET values from the 2024 Adult Compendium [@herrmann2024]. Workouts are also counted against the 150–300 weekly minutes of moderate activity, with vigorous minutes counted double, and the two muscle-strengthening days of the WHO guidelines [@bull2020]. Adults with a BMI of at least 25 receive a 500 kcal daily deficit, never below 1,000 kcal for women or 1,200 kcal for men [@nhlbi1998], and the energy target is translated into the food groups of the Healthy U.S.-Style Dietary Pattern and the macronutrient ranges of the Dietary Guidelines [@dga2020], with protein limited to 1.3 g/kg for a sign of CKD [@kdigo2013]. A one-page summary for the clinician lists every result with its level and guideline, the KDIGO cell and metabolic syndrome signs, the activity, and the model risks with their AUC, and ends with up to six questions ordered by severity.

**Usability evaluation.** Usability is measured with the System Usability Scale (SUS) [@brooke1996], ten statements answered from 1 (strongly disagree) to 5 (strongly agree) and scored from 0 to 100, with item 8 worded “cumbersome (awkward)” [@bangor2008]. Students who did not build the application each perform six observed tasks (load an example, enter a profile, add a workout and read the weekly WHO minutes, find the daily vegetable servings, move the steps slider, and open the clinician summary), recorded as done alone, with a hint, or not done, and then answer the SUS and two open questions anonymously. The Arabic items are the authors' translation, not the validated Arabic SUS [@alghannam2018]. The mean SUS is reported with a t-based 95 % CI and compared with 68, the centre of the curved grading scale [@lewis2018], and internal consistency is assessed by Cronbach's alpha.

## Exploratory Data Analysis

### Coverage and Distributions

Most laboratory and examination measures cover 92–97 % of the 5,417 adults aged 20–79 years and the dietary record 88 %, whereas fasting glucose, triglycerides, and LDL cholesterol cover 43–44 % because they were measured in the morning fasting subsample, and a complete wear week was available for 57.0 %. Missingness therefore follows the survey design rather than health. The modelling population is restricted to adults with a wear week, so that every ladder step uses the same people; there, missingness is below 6 % for every non-laboratory feature except the weekend-to-weekday ratio (11.1 %).

{{F:histograms}} checks whether any feature needs a transformation. Age is nearly uniform (skewness 0.05), as expected from age-stratified sampling [@johnson2014], and mean sleep is nearly symmetric (0.31), whereas BMI (1.39), the SD of daily steps (1.79), energy intake (2.03), and total sugars (2.86) are right-skewed; the ACR is extreme (skewness 19.35), reflecting a minority with severe albuminuria. Steps average 10,047 per day (median 9,514). Two anomalies stand out: 62 adults averaged fewer than 2,000 steps per day (38 fewer than 1,000) on complete wear days, so they wore the device and barely moved, and 50 reported more than 5,000 kcal on their recall day. All passed the plausibility ranges of Silver and were kept. Because tree splits depend only on the order of values and standardization moderates skew for LR and the MLP, no transformation was applied.

{{FIG:histograms|9_paper/figures/F_histograms.png|Histograms of eight features with their mean (orange) and median (dashed); values above the 99.5th percentile are not drawn.}}

{{T:targets}} shows that all eight outcomes are imbalanced, from 4.7 % for death (one death per 20.3 survivors) to 31.1 % for low HDL cholesterol, with a Shannon entropy of 0.27–0.90 bits; predicting that nobody dies is 95.3 % accurate. The evaluation therefore emphasizes ROC-AUC, PR-AUC, MCC, and calibration, uses stratified folds, and sets the threshold at the training prevalence rather than at 0.5.

{{TAB:targets|Outcome distribution: prevalence, imbalance ratio (negatives per positive), and Shannon entropy}}

{{FIG:boxplots|9_paper/figures/F_boxplots_metsyn.png|Eight features by metabolic syndrome (whiskers at 1.5 interquartile ranges; points are outliers).}}

### Differences by Class and Correlations

{{F:boxplots}} compares eight features by metabolic syndrome. Adults with the syndrome were older (median 54 against 43 years), larger (BMI 31.8 against 25.0 kg/m², waist 108.1 against 88.5 cm), and took fewer steps (8,403 against 10,357 per day; Mann–Whitney p < 10⁻¹⁷); fiber density was slightly lower (7.0 against 7.7 g per 1,000 kcal, p = 0.004), whereas sleep (7.4 h in both groups, p = 0.21) and the saturated-fat share (10.6 % against 10.7 %, p = 0.75) did not differ. Outliers beyond 1.5 interquartile ranges made up 0–4.5 % of each feature, mostly above the boxes. The waist difference is partly built in, because a large waist is one of the five signs of the syndrome [@grundy2005]; this explains why the syndrome reaches the highest AUC and why that result is not evidence for the wrist. Adults with diabetes-range HbA1c showed the same pattern.

Age, waist, and BMI carry the largest Spearman correlations with diabetes-range HbA1c (ρ = 0.23, 0.22, and 0.18) and the metabolic syndrome (waist ρ = 0.56), while mean steps are weaker (ρ = −0.12 and −0.20); for a sign of CKD, steps rank second after age (ρ = −0.18 against 0.25), and mutual information gives the same ordering. Steps fall with age (ρ = −0.14) and BMI (ρ = −0.18), and BMI and waist are almost interchangeable (ρ = 0.91), so part of what the wrist records is age and body size. A principal component analysis of the 16 non-laboratory features (first two components: {{N:pca_pc1}} % and {{N:pca_pc2}} % of the variance) and pair plots show heavily overlapping classes and no curved boundary that a non-linear model could exploit, which anticipates moderate discrimination and small differences between model families.

Finally, a sign of CKD was the most frequently unrecognized abnormality (684 of 4,997 tested, 13.7 %, rising to 25.3 % at 60–79 years), ahead of stage 2 blood pressure (5.3 %), high total cholesterol (5.1 %), and diabetes-range HbA1c (2.6 %), in line with national estimates of low CKD awareness [@plantinga2008; @chu2020].

## Results

### Best Models and Model Comparison

The best models reached an AUC of {{N:best_top}} ± {{N:best_top_sd}} for the {{N:best_top_name}} ({{N:best_top_model}}), and {{N:best_n_70}} of the eight outcomes reached at least 0.70; the lowest was {{N:best_low}} for {{N:best_low_name}}, which the available inputs barely reveal. LR was the best or tied-best model for {{N:best_n_lr}} outcomes. {{T:models}} compares the four models with all features (mean ± SD over 15 folds). LR achieved the highest mean AUC for five of the eight outcomes (tied with RF for the metabolic syndrome), for example 0.788 ± 0.027 for diabetes-range HbA1c and 0.872 ± 0.019 for the metabolic syndrome; for anemia, high cholesterol, and death a tree ensemble was ahead by 0.023, 0.012, and 0.003, less than one fold-to-fold SD. At the prevalence threshold the metabolic syndrome reached an F1 of 0.701 and an MCC of 0.566 with LR, and diabetes-range HbA1c a recall of 0.721, a precision of 0.211, and an MCC of 0.270. The MLP was the weakest model for every outcome (AUC 0.713 ± 0.039 for diabetes) yet had the highest accuracy for six outcomes, together with the lowest MCC and the worst Brier score, which shows why accuracy misleads under imbalance [@chicco2020]. {{F:roc}} shows the ROC and precision–recall curves for diabetes-range HbA1c.

{{TAB:models|ROC-AUC of the four models (mean ± SD over 3 × 5 folds, all non-laboratory features; for death, the laboratory panel is added) and the threshold metrics of the best model}}

{{FIG:roc|9_paper/figures/F_ieee_roc_pr.png|ROC (a) and precision–recall (b) curves for diabetes-range HbA1c, all non-laboratory features, out-of-fold (5 folds, seed 42); the dashed line in (b) is the prevalence.}}

### Comparison With Previous Studies

{{T:compare}} places the results among related studies. Studies on the Pima dataset report AUCs of 0.950 [@hasan2020] and 0.941 [@salem2022], but their inputs include the plasma glucose that defines diabetes, whereas the present models use no laboratory value. The AUC of 0.786 for diabetes-range HbA1c from age, sex, body measures, and the wrist is close to the 0.835 reported from anthropometric and history variables that included family history and hypertension [@yu2010] and to the 0.830 of a smartphone score combined with demographics and BMI [@avram2020]. Wearable heart-rate models reported higher values [@ballinger2018], but in a different population and signal and without isolating demographics. For mortality, the AUC of 0.758 with the wrist is below the 0.771 of the activity count alone among adults aged 50–85 years [@smirnova2020], a study with an older population and more events (297 against 145).

{{TAB:compare|Comparison with previous studies (AUC as reported in each study)}}

### What Each Information Source Reveals

{{T:visibility}} reports the best AUC at each ladder step. Age and sex alone discriminated diabetes-range HbA1c with an AUC of 0.725, stage 2 blood pressure with 0.734, and a sign of CKD with 0.712. Body measures raised the AUC for the metabolic syndrome (0.654 to 0.876), low HDL cholesterol (0.565 to 0.683), and diabetes-range HbA1c (0.725 to 0.788). The wrist then changed the best AUC by at most +0.010 (sign of CKD) and by −0.038 for high total cholesterol, and diet by at most +0.018 (low HDL cholesterol).

{{TAB:visibility|Best out-of-fold ROC-AUC at each step of the ladder (steps 1–4 of {{T:ladder}}) and the gains from body measures and from the wrist}}

{{F:watchadds}} gives the paired test. No outcome showed a gain whose 95 % interval excluded zero; the largest estimates were +0.010 for a sign of CKD (−0.002 to 0.021) and +0.006 for low HDL cholesterol (−0.001 to 0.013), and the change for diabetes-range HbA1c was −0.003 (−0.007 to 0.002). For high total cholesterol the wrist made the best model, RF, significantly worse (−0.031, −0.055 to −0.007), because five weak features gave the trees more noise to fit.

{{FIG:watchadds|9_paper/figures/F_ieee_watch_adds.png|Change in AUC when the wrist is added to age, sex, BMI, and waist (best model at step 3, paired bootstrap 95 % CI); red marks a loss shown with 95 % confidence.}}

### Stability, Convergence, and Generalization

The fold-to-fold SD of the AUC was 0.017–0.045 for all models and outcomes, and LR, RF, and XGBoost overlapped for every outcome. The MLP reached the 400-iteration limit in all {{N:mlp_fits}} fits, but this was not the cause of its weaker discrimination ({{F:convergence}}a): raising the limit from 100 to 2,000 iterations lowered the training loss from 0.171 to 0.119 while the held-out AUC stayed between 0.710 and 0.723. The MLP instead memorized the training data (training AUC 0.984 against 0.713 held out), as did RF and XGBoost to a lesser extent (gaps of 0.189 and 0.204), whereas LR generalized almost perfectly (0.810 against 0.790) ({{F:convergence}}b).

{{FIG:convergence|9_paper/figures/F_ieee_convergence.png|(a) MLP held-out AUC and training loss against the L-BFGS iteration cap; (b) AUC on the training part and on the held-out part of each fold. Diabetes-range HbA1c, one 5-fold run.}}

### Effect of Preprocessing and Computational Cost

{{T:preprocessing}} varies one preprocessing choice at a time for LR and XGBoost on the seven check-up outcomes. Removing the missingness indicator changed the AUC by at most 0.006, and only one change (+0.006 for stage 2 blood pressure with LR) had an interval excluding zero. Removing standardization, in contrast, lowered the AUC of LR for diabetes-range HbA1c (−0.034, 95 % CI −0.047 to −0.019), the metabolic syndrome (−0.030, −0.041 to −0.020), and low HDL cholesterol (−0.025, −0.037 to −0.014). The cause is numerical rather than statistical: without standardization the L-BFGS solver reached its 3,000-iteration limit in every fold, with or without the penalty of (5), because features measured in thousands (steps, kilocalories, sodium) next to binary ones make the optimization ill-conditioned. Even with 20,000 iterations it stopped at an AUC of 0.763 for diabetes-range HbA1c, whereas a Newton–Cholesky solver on the same unscaled features converged in 6 iterations and reached 0.789, against 0.790 with standardization. Complete-case analysis discarded 16–17 % of the adults without improving discrimination (LR for diabetes-range HbA1c: 0.792 on 2,487 adults against 0.790 on 3,006).

{{TAB:preprocessing|Effect of preprocessing on out-of-fold ROC-AUC (one 5-fold run, seed 42). Paper protocol with its 95 % bootstrap CI; Δ is the paired change with its 95 % CI in brackets; complete cases with their number of adults}}

{{T:compute}} reports the cost for diabetes-range HbA1c ({{N:train_n}} training people per fold, {{N:inputs}} inputs including the missingness indicators). The MLP took about {{N:fit_ratio}} times as long to fit as LR, and RF was the slowest to score because its 300 trees hold {{N:size_rf}} nodes. All four models are cheap at this scale; the practical difference is that LR, with {{N:size_lr}} coefficients here, can be evaluated in a browser from its coefficients, which is why the application uses it. By comparison, the tuned fuzzy k-nearest-neighbour classifier of [@salem2022] has a time complexity of O(kn²d), quadratic in the number of people, whereas the prediction cost of LR and the MLP does not depend on the size of the training set.

{{TAB:compute|Computational cost for diabetes-range HbA1c (5-fold cross-validation, all non-laboratory features)}}

### Mortality and Screening

For death by 31 December 2019 ({{N:deaths}} deaths among {{N:death_people}} adults), the best model reached an AUC of {{N:auc_watch}} with age, sex, body measures, and the wrist, {{N:auc_check}} with the laboratory check-up instead of the wrist, and {{N:auc_both}} with both. The 95 % bootstrap intervals overlap widely, so over this follow-up the wrist and the laboratory panel carry largely overlapping information about mortality once age and body measures are known.

Although the wrist did not improve discrimination beyond body measures, the model that uses age, sex, body measures, and the wrist ranks adults usefully ({{F:screening}}). Among {{N:never_told}} adults never told they had diabetes, {{N:hidden_cases}} had diabetes-range HbA1c. Testing the 20 % with the highest predicted risk found {{N:found_model}} of them ({{N:found_model_pct}} %), against {{N:found_age}} ({{N:found_age_pct}} %) for the oldest 20 % and about {{N:found_random}} at random. Applied to all adults, flagging the top 20 % found {{N:flag_found}} of {{N:flag_cases}} diabetes-range cases with {{N:flag_normal}} normal tests (precision {{N:flag_precision}}).

{{FIG:screening|9_paper/figures/F_ieee_screening.png|Share of the hidden diabetes cases found against the share of adults tested, for the model (age, sex, body measures, and wrist), for age alone, and at random.}}

### Explanation and Calibration

SHAP values of the XGBoost model for diabetes-range HbA1c ({{F:shap}}) rank age first and waist second by a wide margin, followed by total sugars and the carbohydrate share; sex, mean daily steps, and BMI follow with similar small contributions. BMI ranks low because waist already carries its information (ρ = 0.91), and the negative correlation of reported sugars with diabetes-range HbA1c suggests that people who know they have high blood sugar eat less sugar, a reverse association that a cross-sectional model cannot separate from cause. The reliability curves of the logistic models for diabetes-range HbA1c, stage 2 blood pressure, and a sign of CKD lie close to the diagonal at low and moderate risks, with a slight overestimation in the highest-risk bin of the first two, so their risks can be read approximately as probabilities.

{{FIG:shap|9_paper/figures/F_ieee_shap.png|Mean absolute SHAP value of the twelve most important features for diabetes-range HbA1c (XGBoost, all non-laboratory features); wrist features in blue.}}

### Usability

{{IF:sus}}{{N:sus_n}} participants completed the SUS. The mean score was {{N:sus_mean}} (SD {{N:sus_sd}}; 95 % CI {{N:sus_ci_lo}}–{{N:sus_ci_hi}}; median {{N:sus_median}}), {{N:sus_above}} % of participants scored at least 68 (one-sample t = {{N:sus_t}}, p = {{N:sus_p}}), and Cronbach's alpha was {{N:sus_alpha}} ({{F:sus}}). The six tasks were completed without help in {{N:sus_alone}} % of attempts.

{{IF:sus}}{{FIG:sus|9_paper/figures/F_ieee_sus.png|SUS scores of all participants with their mean and 95 % CI against the average of 68 (a), and the mean score of each item on a 0–4 scale where higher is better (b).}}

{{IFNOT:sus}}[Usability results: run 9_paper/sus/analyze_sus.py on the collected responses, then rebuild the paper.]

### Warehouse Validation

The final build loaded 21 Bronze tables ({{N:bronze_rows}} rows), seven Silver tables ({{N:silver_rows}} rows), and ten Gold tables ({{N:gold_rows}} rows). All 51 gates passed, all {{N:codebook_lines}} codebook counts were reproduced, the reconciliation balance was 0 on all 26 lines, 159 linked mortality rows were rejected with a reason (no examination date), and a forced failure left every Silver table unchanged.

## Discussion

The central finding is that, among U.S. adults with a measured week of wrist activity, the wrist did not reveal the annual check-up beyond what age, sex, and two tape-and-scale measurements already reveal. This agrees with the rise from 0.766 to 0.830 when demographics and BMI were added to a smartphone signal [@avram2020]: much of the apparent signal of a wearable is the body that wears it. Adults with diabetes-range HbA1c or the metabolic syndrome took fewer steps, but steps also fall with age and BMI, and once these are known the steps add nothing measurable. This does not contradict the association of steps with mortality [@paluch2022; @saintmaurice2020]: association is not incremental discrimination, and the wrist carried information about death similar to that of the laboratory panel.

The model comparison supports the view that flexible models offer no advantage over logistic regression on medium-sized clinical tabular data [@christodoulou2019] and that neural networks trail tree ensembles [@shwartzziv2022]. The convergence analysis adds a diagnosis: the MLP did not fail for lack of training but because it fitted noise, the mechanism that also made RF worse for high cholesterol when weak wrist features were added. The preprocessing analysis adds a practical warning: an unscaled logistic regression can look weaker than it is because its solver stops early. Interpretable models should be preferred when they perform as well [@rudin2019], and the application therefore runs logistic models, which a browser evaluates from their coefficients to rank the tests a user should request first. The screening result shows the practical role of the wrist that discrimination statistics hide: information that a person can provide at home found {{N:found_model_pct}} % of the hidden diabetes cases by testing 20 % of adults, extending self-assessment scores [@bang2009] to a ranked list across several tests. The warehouse makes these claims auditable, because every number in this paper can be traced through plain-language rules and reconciled rows to its source file [@kahn2016; @wilkinson2016].

**Limitations.** The analyses are cross-sectional, so no causal claim is made, and each test was performed once, so the outcomes are signs rather than diagnoses [@fang2022]. The wrist device was a research accelerometer with steps derived by a self-supervised model [@small2024], one recorded day of diet is noisy [@ahluwalia2016], the activity factors of the application are a rule of this study, and the usability study uses a small convenience sample of students. Hidden diabetes cases (79) and deaths (145) are few, giving wide intervals. Settings were not tuned, to keep the ladder fair; missing values were imputed with the median rather than by multiple imputation [@sterne2009]; the analyses are unweighted and describe the sample rather than the U.S. population; and no external validation cohort was available. Wearable data raise re-identification concerns [@chikwetu2023]; this study uses only public de-identified data.

## Conclusion

This study asked what a wrist accelerometer adds to the annual check-up once age, sex, and home body measures are known. Five public sources were integrated into a lineage-preserving medallion warehouse with a guideline-based semantic layer that reconciled every source row, passed all 51 quality gates, and reproduced all 114 codebook counts, and four model families were compared on a nested feature ladder with paired bootstrap tests. Across eight outcomes the wrist did not improve discrimination beyond age, sex, BMI, and waist; logistic regression performed as well as more flexible models, the neural network overfitted, and preprocessing mattered through standardization rather than through the handling of missing values. A model based on home-measurable information nonetheless found {{N:found_model_pct}} % of the hidden diabetes cases by testing 20 % of adults, and a sign of CKD was the most frequently unrecognized abnormality. A bilingual offline application delivers the models and guideline levels to one person, with a plan for activity and diet and a one-page summary for the clinician. Future work will add richer wrist signals such as heart rate and its variability, use survey weights and multiple imputation, validate the screening ranking in an external cohort, and extend the warehouse to longitudinal measurements.

## Declarations

**Data availability.** All data are public: NHANES 2013–2014 and the NCHS linked mortality file (CDC), the NHANES minute-level step counts (PhysioNet), and the Fitbit dataset (Zenodo 53894). The data dictionary of the Gold layer and the code are available from the authors on request. **Ethics.** NHANES protocols were approved by the NCHS Research Ethics Review Board with written informed consent; this secondary analysis of public de-identified data required no additional approval. **Conflicts of interest and funding.** None. **Author contributions (CRediT).** Abdelrahman Mohamed Mohamed Elghandour: conceptualization, methodology, software, data curation, formal analysis, investigation, validation, visualization, writing (original draft, review and editing), and project administration. Ahmed Reda Fayed: writing (original draft) and visualization. Omar M. Elzeki: supervision.
