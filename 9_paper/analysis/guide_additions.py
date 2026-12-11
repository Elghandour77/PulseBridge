"""PulseBridge paper: the analyses that the supervisor's writing guide asks for and paper_analysis.py does not cover.

    python 9_paper/analysis/guide_additions.py

  * EDA figures: histograms of the features, boxplots by metabolic-syndrome class, the class distribution of the 8 outcomes
  * effect of preprocessing: median imputation with a missingness indicator (the protocol of the paper) against median imputation
    without the indicator, against complete cases only, and, for logistic regression, against no standardization
  * computational cost: fit and prediction time of each model family
Same data (gold.vw_ml_features), same model settings and the same stratified 5-fold split with seed 42 as paper_analysis.py.
Writes tables/T_preprocessing.csv, tables/T_compute.csv, figures/F_histograms.png, F_boxplots_metsyn.png, F_class_distribution.png,
and adds its numbers to results.json under "guide".
"""
import json, time, warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

import paper_analysis as P

warnings.filterwarnings("ignore")
SEED, B = 42, 500


def variant(model, how):
    """The model of the paper with another preprocessing (how: default, no_indicator, no_scaling)."""
    imp = SimpleImputer(strategy="median", add_indicator=how != "no_indicator")
    if model == "logistic":
        steps = [imp] + ([] if how == "no_scaling" else [StandardScaler()]) + [LogisticRegression(max_iter=3000)]
        return make_pipeline(*steps)
    if model == "xgboost":
        return make_pipeline(imp, XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                                                eval_metric="logloss", random_state=SEED, n_jobs=4))
    raise ValueError(model)


def oof(est, X, y):
    p = np.zeros(len(y))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y):
        p[te] = clone(est).fit(X.iloc[tr], y[tr]).predict_proba(X.iloc[te])[:, 1]
    return p


def boot_ci(y, p, q=None):
    """AUC with 95 % bootstrap CI; with q, the paired difference AUC(q) − AUC(p)."""
    rng = np.random.default_rng(SEED); vals = []
    for _ in range(B):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() == y[i].max():
            continue
        vals.append(roc_auc_score(y[i], q[i]) - roc_auc_score(y[i], p[i]) if q is not None else roc_auc_score(y[i], p[i]))
    return np.percentile(vals, [2.5, 97.5])


def main():
    import pyodbc
    drv = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server") if d in pyodbc.drivers()][0]
    cn = pyodbc.connect(f"Driver={{{drv}}};Server=localhost\\SQLEXPRESS;Database=pulsebridge;Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no")
    fx = pd.read_sql("SELECT * FROM gold.vw_ml_features", cn)
    num = P.BASE + P.BODY + P.WATCH + P.FOOD + P.CHECK
    fx[num] = fx[num].astype(float)
    G = {}

    # ------------------------------------------------------------------ histograms
    show = ["age", "bmi", "waist_cm", "avg_steps", "steps_sd", "avg_sleep_hours", "kcal_eaten", "sugar_g"]
    fig, axs = plt.subplots(2, 4, figsize=(11, 5.2))
    hist = {}
    for ax, f in zip(axs.flat, show):
        s = fx[f].dropna(); lim = s.quantile(.995)
        ax.hist(s[s <= lim], bins=range(20, 82, 2) if f == "age" else 40, color="#56B4E9", edgecolor="white", linewidth=.3)   # whole years for age
        ax.axvline(s.mean(), color="#D55E00", lw=1.2, label="mean"); ax.axvline(s.median(), color="#000000", lw=1, ls="--", label="median")
        sk = stats.skew(s); hist[f] = {"skewness": round(float(sk), 2), "share_above_p99_5": round(100 * float((s > lim).mean()), 2)}
        ax.set_title(f"{P.FEATURE_LABEL[f]}  (skew {sk:.2f})", fontsize=8.5); ax.set_ylabel("")
    axs.flat[0].legend(fontsize=7, frameon=False)
    fig.suptitle("Histograms of eight features (values above the 99.5th percentile not drawn)", fontsize=10, fontweight="bold")
    P.save(fig, "F_histograms.png")
    G["hist"] = hist

    # ------------------------------------------------------------------ boxplots by metabolic syndrome
    d = fx[fx.t_metabolic_syndrome.notna()]
    show_b = ["age", "bmi", "waist_cm", "avg_steps", "min_steps", "avg_sleep_hours", "sat_fat_pct", "fiber_per_1000kcal"]
    fig, axs = plt.subplots(2, 4, figsize=(11, 5.2))
    box = {}
    for ax, f in zip(axs.flat, show_b):
        a = d.loc[d.t_metabolic_syndrome == 0, f].dropna(); b = d.loc[d.t_metabolic_syndrome == 1, f].dropna()
        bp = ax.boxplot([a, b], tick_labels=["no", "yes"], widths=.55, patch_artist=True, showfliers=True,
                        flierprops={"marker": ".", "markersize": 2, "alpha": .4}, medianprops={"color": "black"})
        for patch, c in zip(bp["boxes"], ["#56B4E9", "#E69F00"]):
            patch.set_facecolor(c)
        q1, q3 = np.percentile(np.r_[a, b], [25, 75]); hi = q3 + 1.5 * (q3 - q1); lo = q1 - 1.5 * (q3 - q1)
        allv = np.r_[a, b]
        box[f] = {"median_no": round(float(a.median()), 2), "median_yes": round(float(b.median()), 2),
                  "mannwhitney_p": float(stats.mannwhitneyu(a, b).pvalue), "outlier_pct": round(100 * float(((allv > hi) | (allv < lo)).mean()), 1)}
        ax.set_title(P.FEATURE_LABEL[f], fontsize=9); ax.set_xlabel("metabolic syndrome", fontsize=7.5)
    P.save(fig, "F_boxplots_metsyn.png")
    G["box"] = box
    G["metsyn_n"] = int(len(d)); G["metsyn_pos"] = int(d.t_metabolic_syndrome.sum())

    # ------------------------------------------------------------------ class distribution of the 8 outcomes
    rows = []
    for t, name in P.T.items():
        y = fx[t].dropna().astype(int); rows.append((name, int(y.sum()), int(len(y) - y.sum())))
    rows.sort(key=lambda r: r[1] / (r[1] + r[2]))
    fig, ax = plt.subplots(figsize=(8, 3.6))
    names = [r[0] for r in rows]; pos = np.array([r[1] for r in rows]); neg = np.array([r[2] for r in rows])
    ax.barh(names, neg, color="#56B4E9", label="negative"); ax.barh(names, pos, left=neg, color="#D55E00", label="positive")
    for i, (p_, n_) in enumerate(zip(pos, neg)):
        ax.text(n_ + p_ + 30, i, f"{100 * p_ / (p_ + n_):.1f} % positive (1 : {n_ / p_:.1f})", va="center", fontsize=7.5)
    ax.set_xlim(0, 4200); ax.set_xlabel("adults with the test"); ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.set_title("Class distribution of the eight outcomes")
    P.save(fig, "F_class_distribution.png")

    # ------------------------------------------------------------------ effect of preprocessing
    prep = []
    for t in [k for k in P.T if k != "t_died"]:
        feats = P.FULL[t]
        dd = fx[fx[t].notna()].reset_index(drop=True); X = dd[feats]; y = dd[t].astype(int).values
        cc = X.notna().all(axis=1).values
        for m in ("logistic", "xgboost"):
            base = oof(variant(m, "default"), X, y)
            lo, hi = boot_ci(y, base)
            prep.append({"outcome": P.T[t], "model": P.NAME[m], "preprocessing": "Median + missing indicator (paper)", "n": len(y),
                         "auc": roc_auc_score(y, base), "auc_low": lo, "auc_high": hi, "delta": 0.0, "delta_low": np.nan, "delta_high": np.nan})
            for how, label in (("no_indicator", "Median, no indicator"),) + ((("no_scaling", "Median + indicator, no standardization"),) if m == "logistic" else ()):
                p = oof(variant(m, how), X, y); dl, dh = boot_ci(y, base, p)
                prep.append({"outcome": P.T[t], "model": P.NAME[m], "preprocessing": label, "n": len(y), "auc": roc_auc_score(y, p),
                             "auc_low": np.nan, "auc_high": np.nan, "delta": roc_auc_score(y, p) - roc_auc_score(y, base), "delta_low": dl, "delta_high": dh})
            Xc, yc = X[cc].reset_index(drop=True), y[cc]
            p = oof(variant(m, "default"), Xc, yc); lo, hi = boot_ci(yc, p)
            prep.append({"outcome": P.T[t], "model": P.NAME[m], "preprocessing": "Complete cases only", "n": int(cc.sum()), "auc": roc_auc_score(yc, p),
                         "auc_low": lo, "auc_high": hi, "delta": np.nan, "delta_low": np.nan, "delta_high": np.nan})
        print("preprocessing:", P.T[t])
    prep = pd.DataFrame(prep); prep.round(4).to_csv(P.TAB / "T_preprocessing.csv", index=False)

    # ------------------------------------------------------------------ computational cost (diabetes, all non-laboratory features)
    t = "t_diabetes"; dd = fx[fx[t].notna()].reset_index(drop=True); X = dd[P.FULL[t]]; y = dd[t].astype(int).values
    comp = []
    for m in P.MODELS:
        fit_s, pred_s = [], []
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y):
            est = P.make(m); t0 = time.perf_counter(); est.fit(X.iloc[tr], y[tr]); fit_s.append(time.perf_counter() - t0)
            t0 = time.perf_counter(); est.predict_proba(X.iloc[te]); pred_s.append((time.perf_counter() - t0) / len(te) * 1000 * 1000)   # ms per 1,000 people
        last = est[-1]
        if m == "logistic":
            params = last.coef_.size + 1
        elif m == "neural_net":
            params = sum(w.size for w in last.coefs_) + sum(b.size for b in last.intercepts_)
        elif m == "random_forest":
            params = sum(e.tree_.node_count for e in last.estimators_)
        else:
            params = int(last.get_booster().trees_to_dataframe().shape[0])
        comp.append({"model": P.NAME[m], "fit_seconds_mean": np.mean(fit_s), "fit_seconds_sd": np.std(fit_s, ddof=1),
                     "predict_ms_per_1000": np.mean(pred_s), "size": params,
                     "size_unit": {"logistic": "coefficients", "neural_net": "weights", "random_forest": "tree nodes", "xgboost": "tree nodes"}[m],
                     "train_people": len(tr), "inputs_after_indicators": int(est[0].transform(X.iloc[:5]).shape[1])})
    comp = pd.DataFrame(comp); comp.round(4).to_csv(P.TAB / "T_compute.csv", index=False)
    G["compute"] = comp.round(4).to_dict("records")

    res = json.loads((P.PAPER / "results.json").read_text(encoding="utf8"))
    res["guide"] = G
    (P.PAPER / "results.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf8")
    print(prep.round(3).to_string()); print(comp.round(4).to_string())
    print(json.dumps(G["hist"], indent=0)); print(json.dumps(G["box"], indent=0))


if __name__ == "__main__":
    main()
