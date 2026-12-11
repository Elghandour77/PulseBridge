"""PulseBridge paper: convergence of the neural network and the generalization gap of the four models.

    python 9_paper/analysis/convergence.py

1. MLP (16-8, L-BFGS, L2 = 1.0) on diabetes-range HbA1c with max_iter 100 ... 2000: out-of-fold ROC-AUC, final training loss,
   iterations used. Answers: does stopping at 400 iterations change the result?
2. For each model, ROC-AUC on the training part against the held-out part of each fold (diabetes and metabolic syndrome):
   the gap shows how much each model memorizes.
Writes 9_paper/tables/T_mlp_convergence.csv, T_generalization.csv and 9_paper/figures/F_convergence.png.
"""
import time, warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

import paper_analysis as pa   # same features, models and settings as the main analysis

warnings.filterwarnings("ignore")
PAPER = Path(__file__).resolve().parent.parent


def main():
    t0 = time.time()
    drv = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server") if d in pyodbc.drivers()][0]
    cn = pyodbc.connect(f"Driver={{{drv}}};Server=localhost\\SQLEXPRESS;Database=pulsebridge;Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no")
    fx = pd.read_sql("SELECT * FROM gold.vw_ml_features", cn)
    feats = pa.FULL["t_diabetes"]
    fx[feats] = fx[feats].astype(float)
    skf = StratifiedKFold(pa.FOLDS, shuffle=True, random_state=pa.SEED)

    # 1. MLP iterations
    d = fx[fx.t_diabetes.notna()].reset_index(drop=True); y = d.t_diabetes.astype(int).values; X = d[feats]
    rows = []
    for it in (100, 200, 400, 1000, 2000):
        oof, loss, used, secs = np.zeros(len(y)), [], [], 0.0
        for tr, te in skf.split(X, y):
            s = time.time()
            m = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
                              MLPClassifier(hidden_layer_sizes=(16, 8), solver="lbfgs", alpha=1.0, max_iter=it, random_state=pa.SEED)).fit(X.iloc[tr], y[tr])
            secs += time.time() - s
            oof[te] = m.predict_proba(X.iloc[te])[:, 1]; loss.append(m[-1].loss_); used.append(m[-1].n_iter_)
        rows.append({"max_iter": it, "oof_roc_auc": roc_auc_score(y, oof), "train_loss_mean": float(np.mean(loss)),
                     "iterations_used_mean": float(np.mean(used)), "converged_folds": int(sum(u < it for u in used)), "seconds_5_folds": secs})
        print(f"max_iter {it}: AUC {rows[-1]['oof_roc_auc']:.4f}, loss {rows[-1]['train_loss_mean']:.4f}, used {rows[-1]['iterations_used_mean']:.0f} ({time.time() - t0:.0f} s)", flush=True)
    conv = pd.DataFrame(rows); conv.to_csv(PAPER / "tables" / "T_mlp_convergence.csv", index=False)

    # 2. training against held-out AUC
    rows = []
    for t in ("t_diabetes", "t_metabolic_syndrome"):
        dd = fx[fx[t].notna()].reset_index(drop=True); yy = dd[t].astype(int).values; XX = dd[pa.FULL[t]].astype(float)
        for name in pa.MODELS:
            for k, (tr, te) in enumerate(skf.split(XX, yy)):
                m = pa.make(name).fit(XX.iloc[tr], yy[tr])
                rows.append({"target": pa.T[t], "model": pa.NAME[name], "fold": k, "train_auc": roc_auc_score(yy[tr], m.predict_proba(XX.iloc[tr])[:, 1]),
                             "test_auc": roc_auc_score(yy[te], m.predict_proba(XX.iloc[te])[:, 1])})
    gen = pd.DataFrame(rows).groupby(["target", "model"])[["train_auc", "test_auc"]].mean().reset_index()
    gen["gap"] = gen.train_auc - gen.test_auc
    gen.to_csv(PAPER / "tables" / "T_generalization.csv", index=False)
    print(gen.round(3).to_string(index=False))

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 3.8))
    a1.plot(conv.max_iter, conv.oof_roc_auc, "o-", color=pa.PAL["MLP"]); a1.set_xscale("log")
    a1.set(xlabel="L-BFGS iteration cap (log scale)", ylabel="Out-of-fold ROC-AUC", title="MLP: more iterations, same discrimination")
    a1b = a1.twinx(); a1b.plot(conv.max_iter, conv.train_loss_mean, "s--", color="grey"); a1b.set_ylabel("Final training loss", color="grey"); a1b.grid(False)
    g = gen[gen.target == pa.T["t_diabetes"]]
    x = np.arange(len(g)); a2.bar(x - .18, g.train_auc, .36, label="training part", color="#BBBBBB"); a2.bar(x + .18, g.test_auc, .36, label="held-out part", color=[pa.PAL[m] for m in g.model])
    a2.set_xticks(x); a2.set_xticklabels(g.model); a2.set_ylim(.5, 1.0); a2.set(ylabel="ROC-AUC", title="Generalization gap, diabetes-range HbA1c"); a2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(PAPER / "figures" / "F_convergence.png", dpi=300, bbox_inches="tight", facecolor="white"); plt.close(fig)
    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
