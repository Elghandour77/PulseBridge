"""PulseBridge paper: every table and the new figures of the manuscript, computed from the warehouse.

    python 9_paper/analysis/paper_analysis.py

Reads gold.vw_ml_features and gold.person_summary (pulsebridge database) and the result files of 7_ml/models.ipynb
(warehouse/ml_outputs). Writes 9_paper/tables/*.csv, paper/figures/*.png (300 dpi) and 9_paper/results.json (the numbers the
text quotes). Nothing here is typed by hand: re-running reproduces every number of the paper.

Model protocol (the same as models.ipynb, so the numbers agree): the feature ladder, median imputation with missing flags
learned inside each fold, fixed settings, stratified 5-fold cross-validation with seed 42. For stability the 5 folds are
repeated with 3 seeds (42, 43, 44): 15 out-of-fold scores per model. Threshold metrics use, in each fold, the share of
positives in the training part as the cut-off on the predicted risk (decided before seeing the test part).
"""
import json, platform, time, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, f1_score, matthews_corrcoef,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
WAREHOUSE = PAPER.parent
MLO = WAREHOUSE / "ml_outputs"
FIG, TAB = PAPER / "figures", PAPER / "tables"
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)
SEED, FOLDS, REPEATS = 42, 5, 3

BASE = ["age", "male"]; BODY = ["bmi", "waist_cm"]; WATCH = ["avg_steps", "avg_sleep_hours", "steps_sd", "weekend_ratio", "min_steps"]
FOOD = ["kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct", "sugar_g", "carbs_pct", "protein_pct"]
CHECK = ["sugar_hba1c", "cholesterol", "hdl", "egfr", "urine_acr", "hemoglobin", "systolic_bp", "diastolic_bp"]
T = {"t_diabetes": "Diabetes-range HbA1c", "t_high_cholesterol": "High total cholesterol", "t_low_hdl": "Low HDL cholesterol",
     "t_high_bp": "Stage 2 blood pressure", "t_kidney_disease": "Sign of CKD", "t_anemia": "Anemia",
     "t_metabolic_syndrome": "Metabolic syndrome", "t_died": "All-cause death by 2019"}
FULL = {t: BASE + BODY + WATCH + FOOD for t in T}
FULL["t_died"] = BASE + BODY + CHECK + WATCH
MODELS = ["logistic", "random_forest", "xgboost", "neural_net"]
NAME = {"logistic": "LR", "random_forest": "RF", "xgboost": "XGBoost", "neural_net": "MLP"}
FEATURE_LABEL = {"age": "Age (y)", "male": "Male sex", "bmi": "BMI (kg/m²)", "waist_cm": "Waist (cm)", "avg_steps": "Mean daily steps",
                 "avg_sleep_hours": "Mean sleep (h)", "steps_sd": "SD of daily steps", "weekend_ratio": "Weekend/weekday steps",
                 "min_steps": "Steps, quietest day", "kcal_eaten": "Energy intake (kcal)", "sodium_mg": "Sodium (mg)",
                 "fiber_per_1000kcal": "Fiber (g/1000 kcal)", "sat_fat_pct": "Saturated fat (% kcal)", "sugar_g": "Total sugars (g)",
                 "carbs_pct": "Carbohydrate (% kcal)", "protein_pct": "Protein (% kcal)"}
PAL = {"LR": "#0072B2", "RF": "#009E73", "XGBoost": "#D55E00", "MLP": "#CC79A7"}   # Okabe-Ito, safe for color-blind readers
plt.rcParams.update({"figure.dpi": 100, "savefig.dpi": 300, "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
                     "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})


def make(name):
    imp = SimpleImputer(strategy="median", add_indicator=True)
    if name == "logistic":
        return make_pipeline(imp, StandardScaler(), LogisticRegression(max_iter=3000))
    if name == "random_forest":
        return make_pipeline(imp, RandomForestClassifier(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEED))
    if name == "xgboost":
        return make_pipeline(imp, XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                                                eval_metric="logloss", random_state=SEED, n_jobs=4))
    return make_pipeline(imp, StandardScaler(), MLPClassifier(hidden_layer_sizes=(16, 8), solver="lbfgs", alpha=1.0, max_iter=400, random_state=SEED))


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / name, bbox_inches="tight", facecolor="white"); plt.close(fig)


def main():
    t_start = time.time()
    drv = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server") if d in pyodbc.drivers()][0]
    cn = pyodbc.connect(f"Driver={{{drv}}};Server=localhost\\SQLEXPRESS;Database=pulsebridge;Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no")
    fx = pd.read_sql("SELECT * FROM gold.vw_ml_features", cn)
    num = BASE + BODY + WATCH + FOOD + CHECK
    fx[num] = fx[num].astype(float)
    R = {"people_model_table": int(len(fx))}

    # ------------------------------------------------------------------ dataset statistics (mean, median, std, min, max, skewness, kurtosis)
    rows = []
    for c in BASE[:1] + BODY + WATCH + FOOD + CHECK:
        s = fx[c].dropna()
        rows.append({"feature": c, "label": FEATURE_LABEL.get(c, c), "n": len(s), "missing_pct": round(100 * (1 - len(s) / len(fx)), 1),
                     "mean": s.mean(), "std": s.std(), "median": s.median(), "min": s.min(), "max": s.max(),
                     "skewness": stats.skew(s), "kurtosis": stats.kurtosis(s)})
    desc = pd.DataFrame(rows)
    desc.round(3).to_csv(TAB / "T_dataset_statistics.csv", index=False)

    # ------------------------------------------------------------------ targets: frequency, imbalance ratio, entropy
    rows = []
    for t, name in T.items():
        y = fx[t].dropna().astype(int); p = y.mean()
        rows.append({"target": name, "n": len(y), "positives": int(y.sum()), "negatives": int(len(y) - y.sum()), "prevalence_pct": 100 * p,
                     "imbalance_ratio": (1 - p) / p, "entropy_bits": -(p * np.log2(p) + (1 - p) * np.log2(1 - p))})
    tgt = pd.DataFrame(rows)
    tgt.round(3).to_csv(TAB / "T_targets.csv", index=False)
    sexes = fx.male.value_counts()
    R["men"], R["women"] = int(sexes.get(1.0, 0)), int(sexes.get(0.0, 0))

    # ------------------------------------------------------------------ correlations: Pearson, Spearman, mutual information (diabetes and metabolic syndrome)
    feats = BASE + BODY + WATCH + FOOD
    corr_rows = []
    for t in ("t_diabetes", "t_metabolic_syndrome", "t_kidney_disease"):
        d = fx[fx[t].notna()]
        Xi = pd.DataFrame(SimpleImputer(strategy="median").fit_transform(d[feats]), columns=feats)
        mi = mutual_info_classif(Xi, d[t].astype(int), discrete_features=[f == "male" for f in feats], random_state=SEED)
        for f, m in zip(feats, mi):
            ok = d[f].notna()
            corr_rows.append({"target": T[t], "feature": f, "label": FEATURE_LABEL[f],
                              "pearson_r": stats.pearsonr(d.loc[ok, f], d.loc[ok, t])[0], "spearman_rho": stats.spearmanr(d.loc[ok, f], d.loc[ok, t])[0],
                              "mutual_information": m})
    corr = pd.DataFrame(corr_rows)
    corr.round(4).to_csv(TAB / "T_correlations.csv", index=False)

    # ------------------------------------------------------------------ figures: violins by class, correlation heatmap, PCA, pair plot
    d = fx[fx.t_diabetes.notna()].copy(); d["class"] = np.where(d.t_diabetes == 1, "HbA1c ≥ 6.5 %", "HbA1c < 6.5 %")
    show = ["age", "bmi", "waist_cm", "avg_steps", "steps_sd", "avg_sleep_hours", "min_steps", "fiber_per_1000kcal"]
    fig, axs = plt.subplots(2, 4, figsize=(11, 5.4))
    for ax, f in zip(axs.flat, show):
        lim = d[f].quantile(.995)
        sns.violinplot(data=d[d[f] <= lim], x="class", y=f, ax=ax, inner="box", cut=0, palette=["#56B4E9", "#E69F00"], hue="class", legend=False, linewidth=.8)
        ax.set_xlabel(""); ax.set_ylabel(""); ax.set_title(FEATURE_LABEL[f], fontsize=9); ax.tick_params(axis="x", labelsize=7.5)
    save(fig, "F_violin_by_diabetes.png")

    hm = fx[["age", "bmi", "waist_cm", "avg_steps", "steps_sd", "min_steps", "avg_sleep_hours", "kcal_eaten", "fiber_per_1000kcal", "sat_fat_pct"] + list(T)]
    cm = hm.astype(float).corr(method="spearman")
    labels = [FEATURE_LABEL.get(c, T.get(c, c)) for c in cm.columns]
    fig, ax = plt.subplots(figsize=(9.5, 8))
    sns.heatmap(cm, cmap="RdBu_r", vmin=-1, vmax=1, center=0, annot=True, fmt=".2f", annot_kws={"size": 6.5}, square=True,
                xticklabels=labels, yticklabels=labels, cbar_kws={"shrink": .7, "label": "Spearman ρ"}, ax=ax)
    ax.tick_params(labelsize=7.5); ax.set_title("Spearman correlation between features and outcomes")
    save(fig, "F_correlation_heatmap.png")

    m = fx[fx.t_metabolic_syndrome.notna()]
    Z = make_pipeline(SimpleImputer(strategy="median"), StandardScaler()).fit_transform(m[feats])
    pca = PCA(n_components=2, random_state=SEED).fit(Z); P = pca.transform(Z)
    fig, ax = plt.subplots(figsize=(6.2, 5))
    for v, col, lab in ((0, "#56B4E9", "No metabolic syndrome"), (1, "#D55E00", "Metabolic syndrome")):
        k = m.t_metabolic_syndrome.values == v
        ax.scatter(P[k, 0], P[k, 1], s=6, alpha=.45, c=col, label=f"{lab} (n={k.sum():,})")
    ax.set_xlabel(f"PC1 ({100 * pca.explained_variance_ratio_[0]:.1f} % of variance)"); ax.set_ylabel(f"PC2 ({100 * pca.explained_variance_ratio_[1]:.1f} %)")
    ax.legend(markerscale=3, fontsize=8); ax.set_title("PCA of the 16 non-laboratory features")
    save(fig, "F_pca.png")
    R["pca_var_pc1"], R["pca_var_pc2"] = float(pca.explained_variance_ratio_[0]), float(pca.explained_variance_ratio_[1])
    load = pd.DataFrame(pca.components_.T, index=feats, columns=["PC1", "PC2"])
    R["pca_top_pc1"] = load.PC1.abs().sort_values(ascending=False).index[:3].tolist()
    R["pca_top_pc2"] = load.PC2.abs().sort_values(ascending=False).index[:3].tolist()

    pp = d.sample(n=min(1500, len(d)), random_state=SEED)[["age", "bmi", "waist_cm", "avg_steps", "class"]].rename(columns={k: FEATURE_LABEL[k] for k in ("age", "bmi", "waist_cm", "avg_steps")})
    g = sns.pairplot(pp, hue="class", palette=["#56B4E9", "#E69F00"], corner=True, plot_kws={"s": 6, "alpha": .5}, diag_kind="kde", height=1.9)
    g.figure.suptitle("Pair plot of four features by HbA1c class (random 1,500 adults)", y=1.01, fontsize=10, fontweight="bold")
    g.figure.savefig(FIG / "F_pairplot.png", bbox_inches="tight", facecolor="white", dpi=300); plt.close(g.figure)

    # ------------------------------------------------------------------ models: every metric, 3 x 5-fold, threshold = training-fold prevalence
    rows, curves, cms, timing = [], {}, {}, []
    for t in T:
        dd = fx[fx[t].notna()].reset_index(drop=True); y = dd[t].astype(int).values; X = dd[FULL[t]]
        for mname in MODELS:
            oof_first = np.zeros(len(y))
            for rep in range(REPEATS):
                skf = StratifiedKFold(FOLDS, shuffle=True, random_state=SEED + rep)
                for k, (tr, te) in enumerate(skf.split(X, y)):
                    t0 = time.time(); model = make(mname).fit(X.iloc[tr], y[tr]); fit_s = time.time() - t0
                    p = model.predict_proba(X.iloc[te])[:, 1]; thr = y[tr].mean(); yhat = (p >= thr).astype(int)
                    tn, fp, fn, tp = confusion_matrix(y[te], yhat, labels=[0, 1]).ravel()
                    rows.append({"target": t, "model": mname, "repeat": rep, "fold": k, "roc_auc": roc_auc_score(y[te], p),
                                 "pr_auc": average_precision_score(y[te], p), "brier": brier_score_loss(y[te], p), "accuracy": accuracy_score(y[te], yhat),
                                 "precision": precision_score(y[te], yhat, zero_division=0), "recall": recall_score(y[te], yhat),
                                 "specificity": tn / (tn + fp), "f1": f1_score(y[te], yhat, zero_division=0), "mcc": matthews_corrcoef(y[te], yhat),
                                 "tn": tn, "fp": fp, "fn": fn, "tp": tp, "fit_seconds": fit_s,
                                 "mlp_iterations": int(model[-1].n_iter_) if mname == "neural_net" else None})
                    if rep == 0:
                        oof_first[te] = p
            if t == "t_diabetes":
                curves[mname] = (y, oof_first)
            print(f"{t:<22} {mname:<14} done ({time.time() - t_start:.0f} s)", flush=True)
    fold = pd.DataFrame(rows); fold.to_csv(TAB / "T_fold_metrics.csv", index=False)
    met = ["roc_auc", "pr_auc", "accuracy", "precision", "recall", "specificity", "f1", "mcc", "brier"]
    summ = fold.groupby(["target", "model"])[met + ["fit_seconds"]].agg(["mean", "std"])
    summ.columns = [f"{a}_{b}" for a, b in summ.columns]
    summ = summ.reset_index(); summ["target_name"] = summ.target.map(T); summ["model_name"] = summ.model.map(NAME)
    summ.to_csv(TAB / "T_model_metrics.csv", index=False)
    mlp = fold[fold.model == "neural_net"].mlp_iterations
    R["mlp_iterations_median"], R["mlp_iterations_max"], R["mlp_hit_max_iter"] = int(mlp.median()), int(mlp.max()), int((mlp >= 400).sum())
    R["fits"] = int(len(fold)); R["seconds_total"] = round(time.time() - t_start)

    # ROC and PR curves (diabetes, repeat 1)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.3))
    for mname, (y, p) in curves.items():
        fpr, tpr, _ = roc_curve(y, p); pr, rc, _ = precision_recall_curve(y, p)
        a1.plot(fpr, tpr, color=PAL[NAME[mname]], lw=1.6, label=f"{NAME[mname]} (AUC {roc_auc_score(y, p):.3f})")
        a2.plot(rc, pr, color=PAL[NAME[mname]], lw=1.6, label=f"{NAME[mname]} (AP {average_precision_score(y, p):.3f})")
    a1.plot([0, 1], [0, 1], ls="--", c="grey", lw=1); a2.axhline(y.mean(), ls="--", c="grey", lw=1, label=f"Prevalence {y.mean():.3f}")
    a1.set(xlabel="False positive rate", ylabel="True positive rate", title="ROC curves"); a2.set(xlabel="Recall", ylabel="Precision", title="Precision-recall curves")
    a1.legend(fontsize=8, loc="lower right"); a2.legend(fontsize=8)
    fig.suptitle("Diabetes-range HbA1c, all non-laboratory features, out-of-fold", fontsize=10, fontweight="bold")
    save(fig, "F_roc_pr_diabetes.png")

    # confusion matrices (diabetes, all 15 folds summed)
    fig, axs = plt.subplots(1, 4, figsize=(11, 2.9))
    for ax, mname in zip(axs, MODELS):
        s = fold[(fold.target == "t_diabetes") & (fold.model == mname)][["tn", "fp", "fn", "tp"]].sum() / REPEATS
        cmx = np.array([[s.tn, s.fp], [s.fn, s.tp]])
        sns.heatmap(cmx, annot=True, fmt=".0f", cmap="Blues", cbar=False, ax=ax, xticklabels=["Pred. no", "Pred. yes"], yticklabels=["True no", "True yes"])
        ax.set_title(NAME[mname]); cms[mname] = cmx.round(1).tolist()
    fig.suptitle("Confusion matrices, diabetes-range HbA1c (mean of 3 repeats; threshold = training prevalence)", fontsize=10, fontweight="bold")
    save(fig, "F_confusion_diabetes.png")

    # stability: AUC over the 15 folds, every target and model
    fig, ax = plt.subplots(figsize=(11, 4.2))
    st = fold.assign(Model=fold.model.map(NAME), Target=fold.target.map(T))
    sns.boxplot(data=st, x="Target", y="roc_auc", hue="Model", palette=PAL, fliersize=2, linewidth=.8, ax=ax)
    ax.set(xlabel="", ylabel="ROC-AUC per fold", title="Stability: ROC-AUC across 3 × 5-fold cross-validation (15 folds per box)")
    ax.tick_params(axis="x", labelsize=8, rotation=15); ax.axhline(.5, ls="--", c="grey", lw=1)
    save(fig, "F_stability.png")

    # ------------------------------------------------------------------ the result files of models.ipynb, copied as tables
    vis = pd.read_csv(MLO / "visibility_map.csv"); vis.to_csv(TAB / "T_visibility_map.csv", index=False)
    add = pd.read_csv(MLO / "watch_adds.csv"); add.to_csv(TAB / "T_watch_adds.csv", index=False)
    R["notebook_summary"] = json.loads((MLO / "summary.json").read_text())
    hid = pd.read_sql("SELECT * FROM gold.vw_hidden_by_age_sex WHERE sex = 'all' ORDER BY CASE age_group WHEN 'all ages' THEN 9 ELSE 1 END, age_group", cn)
    hid.to_csv(TAB / "T_hidden_by_age.csv", index=False)
    R["hidden_all"] = {k: (v.item() if hasattr(v, "item") else v) for k, v in hid.iloc[-1].to_dict().items()}
    R["confusion_diabetes"] = cms
    R["environment"] = {"python": platform.python_version(), "os": platform.platform(), "processor": platform.processor()}
    (PAPER / "results.json").write_text(json.dumps(R, indent=1, default=float))
    print(f"done in {time.time() - t_start:.0f} s: {len(list(TAB.glob('*.csv')))} tables, {len(list(FIG.glob('*.png')))} figures")


if __name__ == "__main__":
    main()
