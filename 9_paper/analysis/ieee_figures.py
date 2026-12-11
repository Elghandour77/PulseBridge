"""Column-width figures (3.5 in, 8 pt text) for the IEEE two-column version of the paper.

    python 9_paper/analysis/ieee_figures.py      (Anaconda Python; reads the pulsebridge database, writes nothing to it)

The data behind each figure is the same as in the full-width figures of 7_ml/models.ipynb and analysis/paper_analysis.py:
  F_ieee_watch_adds.png    tables/T_watch_adds.csv (notebook result, paired bootstrap)
  F_ieee_convergence.png   tables/T_mlp_convergence.csv and tables/T_generalization.csv
  F_ieee_shap.png          ml.importance, run 3, mean |SHAP| of the XGBoost model for diabetes-range HbA1c
  F_ieee_roc_pr.png        out-of-fold predictions recomputed with the paper protocol (stratified 5-fold, seed 42)
  F_ieee_screening.png     out-of-fold predictions recomputed with the notebook protocol (step 3, seed 42)
The recomputed predictions are checked against the stored results before a figure is written.
"""
import json, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import roc_auc_score, roc_curve, precision_recall_curve, average_precision_score
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
FIG = PAPER / "figures"
TAB = PAPER / "tables"
SUMMARY = json.loads((PAPER.parent / "ml_outputs" / "summary.json").read_text())
SEED = 42
W = 3.5   # IEEE column width, inches
PAL = {"LR": "#0072B2", "RF": "#009E73", "XGBoost": "#D55E00", "MLP": "#CC79A7"}
NAME = {"logistic": "LR", "random_forest": "RF", "xgboost": "XGBoost", "neural_net": "MLP"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "savefig.dpi": 600, "lines.linewidth": 1.2})

BASE = ["age", "male"]; BODY = ["bmi", "waist_cm"]; WATCH = ["avg_steps", "avg_sleep_hours", "steps_sd", "weekend_ratio", "min_steps"]
FOOD = ["kcal_eaten", "sodium_mg", "fiber_per_1000kcal", "sat_fat_pct", "sugar_g", "carbs_pct", "protein_pct"]
LABEL = {"age": "Age", "male": "Male sex", "bmi": "BMI", "waist_cm": "Waist", "avg_steps": "Mean daily steps", "avg_sleep_hours": "Mean sleep",
         "steps_sd": "SD of daily steps", "weekend_ratio": "Weekend/weekday steps", "min_steps": "Steps, quietest day",
         "kcal_eaten": "Energy intake", "sodium_mg": "Sodium", "fiber_per_1000kcal": "Fiber density", "sat_fat_pct": "Saturated fat %",
         "sugar_g": "Total sugars", "carbs_pct": "Carbohydrate %", "protein_pct": "Protein %"}
OUTCOME = {"sugar in the diabetes range": "Diabetes-range HbA1c", "high cholesterol": "High total cholesterol",
           "low HDL": "Low HDL cholesterol", "blood pressure stage 2": "Stage 2 blood pressure", "kidney disease sign": "Sign of CKD",
           "anemia": "Anemia", "metabolic syndrome": "Metabolic syndrome"}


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


def save(fig, name, tight=True):
    if tight:
        fig.tight_layout(pad=0.3)
    fig.savefig(FIG / name, bbox_inches="tight", pad_inches=0.02, facecolor="white")
    plt.close(fig)
    print("wrote", name)


def watch_adds():
    d = pd.read_csv(TAB / "T_watch_adds.csv")
    d = d[d.target.isin(OUTCOME)].iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(W, 2.1))
    for i, r in d.iterrows():
        col = {"loss": "#D64545", "gain": "#2E9E5B"}.get(r.shown, "#0072B2")
        ax.errorbar(r.watch_adds, i, xerr=[[r.watch_adds - r.low], [r.high - r.watch_adds]], fmt="o", ms=3.5, capsize=2.5, color=col, ecolor="#8A8F98")
    ax.axvline(0, c="#D64545", ls="--", lw=.9)
    ax.set_yticks(range(len(d))); ax.set_yticklabels([OUTCOME[t] for t in d.target])
    ax.set_xlabel("ΔAUC, step 3 − step 2 (95 % CI)")
    save(fig, "F_ieee_watch_adds.png")


def convergence():
    c = pd.read_csv(TAB / "T_mlp_convergence.csv")
    g = pd.read_csv(TAB / "T_generalization.csv")
    g = g[g.target == "Diabetes-range HbA1c"].set_index("model").loc[["LR", "RF", "XGBoost", "MLP"]]
    fig, (a1, a3) = plt.subplots(1, 2, figsize=(W, 1.9), gridspec_kw={"width_ratios": [1, 1], "wspace": 0.75})
    a1.plot(c.max_iter, c.oof_roc_auc, "o-", ms=3, c=PAL["MLP"], label="Held-out AUC")
    a1.set_xscale("log"); a1.set_xlabel("Iteration cap"); a1.set_ylabel("Held-out AUC", color=PAL["MLP"])
    a1.set_ylim(.70, .73)
    a2 = a1.twinx(); a2.plot(c.max_iter, c.train_loss_mean, "s--", ms=3, c="#555555"); a2.set_ylabel("Training loss", color="#555555", labelpad=4); a2.tick_params(axis="y", labelsize=6.5)
    a2.grid(False); a2.spines["right"].set_visible(True)
    a1.set_title("(a) MLP convergence")
    x = np.arange(len(g)); w = .38
    a3.bar(x - w / 2, g.train_auc, w, color="#BBBBBB", label="Training")
    a3.bar(x + w / 2, g.test_auc, w, color=[PAL[m] for m in g.index], label="Held out")
    a3.set_xticks(x); a3.set_xticklabels([{"XGBoost": "XGB"}.get(m, m) for m in g.index], fontsize=6.5); a3.set_ylim(.5, 1.1); a3.set_yticks([.5, .6, .7, .8, .9, 1.0])
    a3.legend(loc="upper center", ncol=2, frameon=False, fontsize=6.5, handlelength=1, columnspacing=.8, borderaxespad=0); a3.set_title("(b) AUC: train vs. held out")
    fig.subplots_adjust(left=.15, right=.98, bottom=.22, top=.88)
    save(fig, "F_ieee_convergence.png", tight=False)


def shap_bars(cn):
    s = pd.read_sql("SELECT feature, importance FROM ml.importance WHERE run_id = 3 AND target = 't_diabetes' AND method = 'shap_xgboost'", cn)
    s = s[s.feature.isin(LABEL)].sort_values("importance").tail(12)
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.barh([LABEL[f] for f in s.feature], s.importance, color=["#0072B2" if f in WATCH else "#8A8F98" for f in s.feature])
    ax.set_xlabel("Mean |SHAP value| (log-odds)"); ax.grid(axis="y", visible=False)
    save(fig, "F_ieee_shap.png")


def roc_pr(fx):
    d = fx[fx.t_diabetes.notna()].reset_index(drop=True); y = d.t_diabetes.astype(int).values
    X = d[BASE + BODY + WATCH + FOOD]
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 1.85))
    for m in ["logistic", "random_forest", "xgboost", "neural_net"]:
        p = cross_val_predict(make(m), X, y, cv=skf, method="predict_proba")[:, 1]
        fpr, tpr, _ = roc_curve(y, p); pr, rc, _ = precision_recall_curve(y, p)
        a1.plot(fpr, tpr, c=PAL[NAME[m]], lw=1, label=f"{NAME[m]} {roc_auc_score(y, p):.3f}")
        a2.plot(rc, pr, c=PAL[NAME[m]], lw=1, label=f"{NAME[m]} {average_precision_score(y, p):.3f}")
        print(f"  ROC {NAME[m]}: AUC {roc_auc_score(y, p):.3f}, AP {average_precision_score(y, p):.3f}")
    a1.plot([0, 1], [0, 1], ls="--", c="grey", lw=.8); a2.axhline(y.mean(), ls="--", c="grey", lw=.8)
    a1.set(xlabel="False positive rate", ylabel="True positive rate", title="(a) ROC (AUC)")
    a2.set(xlabel="Recall", ylabel="Precision", title="(b) Precision–recall (AP)")
    a1.legend(loc="lower right", frameon=False, fontsize=6, handlelength=1.2); a2.legend(loc="upper right", frameon=False, fontsize=6, handlelength=1.2)
    save(fig, "F_ieee_roc_pr.png")


def screening(fx):
    d = fx[fx.t_diabetes.notna()].reset_index(drop=True); y = d.t_diabetes.astype(int).values
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    best, pbest = -1, None
    for m in ["logistic", "random_forest", "xgboost", "neural_net"]:
        p = cross_val_predict(make(m), d[BASE + BODY + WATCH], y, cv=skf, method="predict_proba")[:, 1]
        if roc_auc_score(y, p) > best:
            best, pbest, mbest = roc_auc_score(y, p), p, m
    sc = pd.DataFrame({"y": y, "risk": pbest, "age": d.age.values, "told": d.told_diabetes.values})
    sc = sc[sc.told == "no"].reset_index(drop=True)
    hidden = int(sc.y.sum()); share = np.linspace(0, 1, 101); k = int(.2 * len(sc))
    by_risk = sc.risk.sort_values(ascending=False).index; by_age = sc.age.sort_values(ascending=False, kind="stable").index
    def found(order):
        s = sc.loc[order, "y"].cumsum().values
        return np.array([0] + [s[max(int(f * len(sc)) - 1, 0)] for f in share[1:]]) / hidden
    top_model, top_age = int(sc.loc[by_risk[:k], "y"].sum()), int(sc.loc[by_age[:k], "y"].sum())
    ref = SUMMARY["screening"]
    print(f"  screening: model {NAME[mbest]} finds {top_model} of {hidden}, oldest first {top_age} "
          f"(stored: {ref['found_by_model']} of {ref['hidden_cases']}, {ref['found_oldest_first']})")
    if (top_model, hidden, top_age) != (ref["found_by_model"], ref["hidden_cases"], ref["found_oldest_first"]):
        raise SystemExit("recomputed screening does not match the stored result; figure not written")
    fig, ax = plt.subplots(figsize=(W, 2.3))
    ax.plot(100 * share, 100 * share, c="grey", ls="--", lw=.9, label="Random")
    ax.plot(100 * share, 100 * found(by_age), c="#F28C28", label="Oldest first")
    ax.plot(100 * share, 100 * found(by_risk), c="#0072B2", lw=1.6, label=f"Model ({NAME[mbest]}, step 3)")
    ax.axvline(20, c="#D64545", ls=":", lw=.9)
    ax.annotate(f"{top_model} of {hidden}", (20, 100 * top_model / hidden), xytext=(28, 100 * top_model / hidden - 12), fontsize=7,
                arrowprops={"arrowstyle": "-", "lw": .6})
    ax.set(xlabel="Adults tested (%)", ylabel="Hidden diabetes cases found (%)", xlim=(0, 100), ylim=(0, 100))
    ax.legend(loc="lower right", frameon=False)
    save(fig, "F_ieee_screening.png")


def main():
    cn = pyodbc.connect("DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost\\SQLEXPRESS;DATABASE=pulsebridge;Trusted_Connection=yes")
    fx = pd.read_sql("SELECT * FROM gold.vw_ml_features", cn)
    fx[BASE + BODY + WATCH + FOOD] = fx[BASE + BODY + WATCH + FOOD].astype(float)
    import sys
    if 'quick' in sys.argv:
        watch_adds(); convergence(); return
    watch_adds(); convergence(); shap_bars(cn); screening(fx); roc_pr(fx)


if __name__ == "__main__":
    main()
