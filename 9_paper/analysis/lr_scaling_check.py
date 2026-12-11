"""PulseBridge paper: why logistic regression loses discrimination without standardization (diabetes-range HbA1c).

    python 9_paper/analysis/lr_scaling_check.py

Same data, features, imputation and 5-fold split (seed 42) as the paper. Compares the L-BFGS solver with and without
standardization, without the L2 penalty, with more iterations, and a Newton solver without standardization.
Writes tables/T_lr_scaling.csv (out-of-fold ROC-AUC and the solver iterations used in each fold).
"""
import warnings

import numpy as np
import pandas as pd
import pyodbc
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import paper_analysis as P

warnings.filterwarnings("ignore")


def main():
    drv = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server") if d in pyodbc.drivers()][0]
    cn = pyodbc.connect(f"Driver={{{drv}}};Server=localhost\\SQLEXPRESS;Database=pulsebridge;Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no")
    fx = pd.read_sql("SELECT * FROM gold.vw_ml_features", cn)
    t = "t_diabetes"
    d = fx[fx[t].notna()].reset_index(drop=True)
    X = d[P.FULL[t]].astype(float); y = d[t].astype(int).values
    imp = lambda: SimpleImputer(strategy="median", add_indicator=True)
    setups = [("Standardized, L-BFGS, L2 (C = 1), 3,000 iterations (paper)", make_pipeline(imp(), StandardScaler(), LogisticRegression(max_iter=3000))),
              ("Not standardized, L-BFGS, L2 (C = 1), 3,000 iterations", make_pipeline(imp(), LogisticRegression(max_iter=3000))),
              ("Not standardized, L-BFGS, no penalty, 3,000 iterations", make_pipeline(imp(), LogisticRegression(penalty=None, max_iter=3000))),
              ("Not standardized, L-BFGS, L2 (C = 1), 20,000 iterations", make_pipeline(imp(), LogisticRegression(max_iter=20000))),
              ("Not standardized, Newton–Cholesky, L2 (C = 1)", make_pipeline(imp(), LogisticRegression(solver="newton-cholesky", max_iter=3000)))]
    rows = []
    for name, est in setups:
        p, its = np.zeros(len(y)), []
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=P.SEED).split(X, y):
            m = clone(est).fit(X.iloc[tr], y[tr]); p[te] = m.predict_proba(X.iloc[te])[:, 1]; its.append(int(m[-1].n_iter_[0]))
        rows.append({"setup": name, "oof_roc_auc": roc_auc_score(y, p), "iterations_min": min(its), "iterations_max": max(its)})
        print(rows[-1])
    pd.DataFrame(rows).round(4).to_csv(P.TAB / "T_lr_scaling.csv", index=False)


if __name__ == "__main__":
    main()
