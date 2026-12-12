"""Score the PulseBridge usability study (System Usability Scale) and draw the paper figure.

    python 9_paper/sus/analyze_sus.py                        (reads the default responses file, outside git)
    python 9_paper/sus/analyze_sus.py my_file.xlsx           (any .xlsx or .csv: the sheet template or a Google Forms export)
    python 9_paper/sus/analyze_sus.py my_file.csv --out DIR  (write the results somewhere else, e.g. for a test)

Input: one row per participant. The SUS answers are the columns whose header starts with Q1 ... Q10 (1 to 5).
Optional columns: T1 ... T6 (alone / hint / no), watch (yes / no), language (en / ar).
Scoring (Brooke 1996): odd items give answer - 1, even items give 5 - answer; the sum x 2.5 is the SUS score (0-100).
68 is the average SUS score of the curved grading scale (Lewis & Sauro 2018).
A row with no SUS answer is skipped (empty template row). A row with some answer missing or outside 1-5 is not scored, and is counted.

Writes: <out>/sus_summary.json and <fig> (3.5 in IEEE column figure). The raw answers are never copied into git.
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
DEFAULT_IN = HERE.parents[2] / "sus_responses" / "responses.xlsx"      # PulseBridge/sus_responses, outside the warehouse repo
AVERAGE = 68
TASKS = [f"T{i}" for i in range(1, 7)]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "savefig.dpi": 600, "lines.linewidth": 1.2})


def read(path):
    df = pd.read_excel(path, sheet_name="responses") if path.suffix.lower() in (".xlsx", ".xls") else pd.read_csv(path)
    q = {}
    for c in df.columns:
        m = re.match(r"\s*Q(\d{1,2})\b", str(c))
        if m and 1 <= int(m.group(1)) <= 10:
            q[int(m.group(1))] = c
    if sorted(q) != list(range(1, 11)):
        sys.exit(f"Need columns Q1 ... Q10, found: {sorted(q)}")
    items = df[[q[i] for i in range(1, 11)]].apply(pd.to_numeric, errors="coerce")
    items.columns = [f"Q{i}" for i in range(1, 11)]
    lower = {str(c).strip().lower(): c for c in df.columns}
    extra = {k: df[lower[k.lower()]] for k in TASKS + ["watch", "language"] if k.lower() in lower}
    return items, pd.DataFrame(extra)


def cronbach(x):
    x = np.asarray(x, float); k = x.shape[1]
    return float(k / (k - 1) * (1 - x.var(axis=0, ddof=1).sum() / x.sum(axis=1).var(ddof=1)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", default=str(DEFAULT_IN))
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--fig", default=None, help="default: <paper>/figures/F_ieee_sus.png, or <out>/F_ieee_sus.png with --out")
    a = ap.parse_args()
    src, out = Path(a.file), Path(a.out)
    fig = Path(a.fig) if a.fig else (HERE.parent / "figures" / "F_ieee_sus.png" if a.out == str(HERE / "results") else out / "F_ieee_sus.png")
    if not src.exists():
        sys.exit(f"No responses file: {src}\nFill responses_template.xlsx and save it there, or pass a file.")
    items, extra = read(src)
    started = items.notna().any(axis=1)                  # the template's empty rows (no SUS answer at all) are not participants
    items, extra = items[started], (extra[started] if len(extra) else extra)
    rows = len(items)
    ok = items.notna().all(axis=1) & items.isin([1, 2, 3, 4, 5]).all(axis=1)
    it = items[ok].astype(int)
    if len(it) < 2:
        sys.exit(f"Only {len(it)} complete response(s) out of {rows}: nothing to score.")
    adj = it.copy()
    for i in range(1, 11):                               # 0-4 contribution of each item, higher = better
        adj[f"Q{i}"] = it[f"Q{i}"] - 1 if i % 2 else 5 - it[f"Q{i}"]
    sus = adj.sum(axis=1) * 2.5
    n, mean, sd = len(sus), float(sus.mean()), float(sus.std(ddof=1))
    half = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n))
    res = {"source": src.name, "rows": rows, "scored": n, "not_scored": rows - n,
           "sus_mean": round(mean, 1), "sus_sd": round(sd, 1), "sus_median": round(float(sus.median()), 1),
           "sus_min": float(sus.min()), "sus_max": float(sus.max()), "ci95": [round(mean - half, 1), round(mean + half, 1)],
           "at_or_above_68_pct": round(100 * float((sus >= AVERAGE).mean()), 1),
           "t_test_vs_68": {"t": round(float(stats.ttest_1samp(sus, AVERAGE).statistic), 2), "p": round(float(stats.ttest_1samp(sus, AVERAGE).pvalue), 4)},
           "cronbach_alpha": round(cronbach(adj), 2),
           "item_mean_answer": {c: round(float(it[c].mean()), 2) for c in it.columns},
           "item_mean_contribution_0_4": {c: round(float(adj[c].mean()), 2) for c in adj.columns}}
    ex = extra[ok] if len(extra) else extra
    if len(ex):
        tasks = {}
        for tcol in [t for t in TASKS if t in ex]:
            v = ex[tcol].astype(str).str.strip().str.lower().replace({"nan": None}).dropna()
            if len(v):
                tasks[tcol] = {"n": int(len(v)), "alone_pct": round(100 * float((v == "alone").mean()), 1),
                               "hint_pct": round(100 * float((v == "hint").mean()), 1), "not_done_pct": round(100 * float((v == "no").mean()), 1)}
        if tasks:
            res["tasks"] = tasks
        for g in ("watch", "language"):
            if g in ex:
                grp = ex[g].astype(str).str.strip().str.lower()
                res[f"by_{g}"] = {k: {"n": int((grp == k).sum()), "sus_mean": round(float(sus[grp == k].mean()), 1)}
                                  for k in sorted(grp.unique()) if k != "nan"}
    out.mkdir(parents=True, exist_ok=True)
    (out / "sus_summary.json").write_text(json.dumps(res, indent=2))

    # figure: (a) every participant's score, the mean and its 95 % CI, the average line; (b) each item's mean contribution
    f, (ax, bx) = plt.subplots(2, 1, figsize=(3.5, 3.3), gridspec_kw={"height_ratios": [1, 1.6]})
    rng = np.random.default_rng(42)
    ax.scatter(sus, rng.uniform(-0.18, 0.18, n), s=12, color="#0072B2", alpha=.75, zorder=3)
    ax.errorbar([mean], [0], xerr=[[mean - res["ci95"][0]], [res["ci95"][1] - mean]], fmt="D", color="#D55E00", ms=5, capsize=3, zorder=4)
    ax.axvline(AVERAGE, ls="--", color="#555", lw=.9)
    ax.text(AVERAGE, 0.33, "average (68)", ha="center", fontsize=6.5, color="#555")
    ax.set_xlim(0, 100); ax.set_ylim(-0.4, 0.45); ax.set_yticks([]); ax.set_xlabel(f"SUS score (n = {n})")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"(a)  mean {mean:.1f}, 95 % CI {res['ci95'][0]:.1f}-{res['ci95'][1]:.1f}", loc="left")
    labels = ["1 use often", "2 not complex", "3 easy", "4 no expert help", "5 well integrated", "6 consistent",
              "7 quick to learn", "8 not awkward", "9 confident", "10 little to learn"]
    vals = [res["item_mean_contribution_0_4"][f"Q{i}"] for i in range(1, 11)]
    bx.set_axisbelow(True); bx.grid(axis="y", visible=False)
    bx.barh(range(10), vals, color="#009E73"); bx.invert_yaxis()
    bx.set_yticks(range(10)); bx.set_yticklabels(labels); bx.set_xlim(0, 4)
    bx.set_xlabel("Mean item score (0-4, higher = better)"); bx.set_title("(b)", loc="left")
    f.tight_layout(); fig.parent.mkdir(parents=True, exist_ok=True); f.savefig(fig); plt.close(f)

    print(f"{n} of {rows} responses scored. SUS mean {mean:.1f} (SD {sd:.1f}), 95 % CI {res['ci95'][0]}-{res['ci95'][1]}, "
          f"median {res['sus_median']}, {res['at_or_above_68_pct']} % at or above 68, alpha {res['cronbach_alpha']}.")
    print(f"wrote {out / 'sus_summary.json'} and {fig}")


if __name__ == "__main__":
    main()
