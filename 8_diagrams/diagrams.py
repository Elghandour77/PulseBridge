"""PulseBridge diagrams, drawn from the database (counts, columns and foreign keys are read, not typed).

    python 8_diagrams/diagrams.py

  diagrams/01_proposed_system.png/.svg   the whole system: 5 sources -> Bronze -> Silver -> Gold -> ML -> reports and app
  diagrams/02_star_schema.png/.svg       the Gold star schema with its keys and joins
  diagrams/03_ml_ladder.png/.svg         how the models are compared: the ladder of what a person can measure
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
OUT = WAREHOUSE / "diagrams"
sys.path.insert(0, str(WAREHOUSE / "3_reports"))
from render import DB   # noqa: E402

INK, MUTED, LINE = "#1D1D1F", "#6E6E73", "#C7C7CC"
LAYER = {"source": "#EEF2F7", "bronze": "#F6E7D8", "silver": "#ECEFF3", "gold": "#FBF1CF", "ml": "#E6F0FF", "out": "#E8F5EC", "audit": "#F4F4F6"}
EDGE = {"source": "#8A94A6", "bronze": "#B87333", "silver": "#8E9AAF", "gold": "#C9A227", "ml": "#0A6CFF", "out": "#2E9E5B", "audit": "#AEAEB2"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def box(ax, x, y, w, h, kind, title, lines=(), title_size=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012", fc=LAYER[kind], ec=EDGE[kind], lw=1.4))
    ax.text(x + 0.008, y + h - 0.018, title, fontsize=title_size, fontweight="bold", color=INK, va="top")
    for i, t in enumerate(lines):
        ax.text(x + 0.008, y + h - 0.05 - i * 0.026, t, fontsize=8, color=INK if not t.startswith("  ") else MUTED, va="top")


def arrow(ax, a, b, color=MUTED, style="-|>", rad=0.0, lw=1.4):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=12, color=color, lw=lw, connectionstyle=f"arc3,rad={rad}"))


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote diagrams/{name}.png and .svg")


def proposed_system(db):
    c = db.one("""SELECT
        (SELECT COUNT(*) FROM meta.landing_file) AS files,
        (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'bronze') AS bronze,
        (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'silver') AS silver,
        (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'gold' AND name LIKE 'fact[_]%') AS facts,
        (SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'gold' AND name LIKE 'dim[_]%') AS dims,
        (SELECT COUNT(*) FROM sys.views WHERE SCHEMA_NAME(schema_id) = 'gold') AS views,
        (SELECT COUNT(*) FROM meta.cleaning_rule WHERE layer = 'SILVER') AS silver_rules,
        (SELECT COUNT(*) FROM meta.cleaning_rule WHERE layer = 'GOLD') AS gold_rules,
        (SELECT COUNT(*) FROM meta.measure) AS measures,
        (SELECT COUNT(*) FROM silver.guideline) AS levels,
        (SELECT COUNT(*) FROM audit.cdc_published) AS codebook,
        (SELECT COUNT(*) FROM audit.quality_gate WHERE layer = 'SILVER' AND batch_id = (SELECT TOP (1) batch_id FROM audit.quality_gate WHERE layer = 'SILVER' ORDER BY gate_row DESC)) AS s_gates,
        (SELECT COUNT(*) FROM audit.quality_gate WHERE layer = 'GOLD' AND batch_id = (SELECT TOP (1) batch_id FROM audit.quality_gate WHERE layer = 'GOLD' ORDER BY gate_row DESC)) AS g_gates,
        (SELECT COUNT(*) FROM gold.dim_person) AS people,
        (SELECT COUNT(*) FROM audit.vw_dictionary) AS columns""")
    fig = plt.figure(figsize=(17, 9.2))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0.01, 0.975, "PulseBridge: the proposed system", fontsize=17, fontweight="bold", color=INK, va="top")
    ax.text(0.01, 0.935, "What can a wrist watch see of the yearly check-up? Five public sources, one warehouse, models that answer, an app that uses them.",
            fontsize=10.5, color=MUTED, va="top")
    X, W, Y, H = [0.01, 0.152, 0.294, 0.436, 0.603, 0.785], 0.125, 0.30, 0.58
    box(ax, X[0], Y, W, H, "source", "1  Five sources", [
        "CDC NHANES 2013-2014", "  check-up: 9 blood/urine tests,", "  body, blood pressure", "  4 doctor-told questions", "  one day of food", "  watch wear and sleep",
        "PhysioNet", "  steps per minute (same watch)", "NCHS", "  deaths to 31 Dec 2019", "Fitbit users (Zenodo)", "  real daily steps and sleep",
        "Guidelines", "  ADA, NCEP, KDIGO, WHO,", "  ACC/AHA, Dietary Guidelines"])
    box(ax, X[1], Y, W, H, "source", "2  Extract (Python)", [
        f"{c['files']} CSV files", "  only the columns we use", "  values never changed", "  minute steps -> daily steps", "manifest", "  rows, columns, SHA-256",
        "CDC codebook counts", f"  {c['codebook']} lines to check against"])
    box(ax, X[2], Y, W, H, "bronze", "3  Bronze", [
        f"{c['bronze']} tables, all text", "  one per file, as delivered", "checks", "  rows = manifest", f"  {c['codebook']} CDC counts recomputed", "  loaded twice: same counts",
        "backup .bak"])
    box(ax, X[3], Y, W + 0.025, H, "silver", "4  Silver (one transaction)", [
        "person, checkup, food_day,", "watch_day, outcome, guideline", "  + reject_log", f"{c['silver_rules']} cleaning rules, in words", "  each step logged with its rule",
        "reconciliation", "  every Bronze row accounted for", "  balance = 0", f"{c['s_gates']} quality gates", "rollback demo", "backup .bak"])
    box(ax, X[4], Y, W + 0.035, H, "gold", "5  Gold", [
        f"star schema: {c['facts']} facts, {c['dims']} dimensions", "  fact_checkup, fact_food_day,", "  fact_watch_day, fact_outcome", "person_summary", "  flat: one row per person",
        "semantic layer", f"  {c['measures']} measures, {c['levels']} guideline levels", "  gold.fn_level: value -> level", f"  {c['gold_rules']} business rules (hidden,", "  kidney, metabolic, calories)",
        f"{c['views']} views: CUBE, ROLLUP, PIVOT,", "  drill-across, ML features", f"{c['g_gates']} quality gates", "backup .bak"])
    box(ax, X[5], Y + 0.25, 0.2, 0.33, "ml", "6  Machine learning", [
        "gold.vw_ml_features", "EDA notebook", "models notebook", "  logistic, random forest,", "  XGBoost, neural network", "  5-fold CV, bootstrap 95 % CI",
        "  SHAP explanations", "results -> ml.run, ml.metric,", "  ml.importance, ml.prediction"])
    box(ax, X[5], Y, 0.2, 0.22, "out", "7  What people see", [
        "reports EN + AR", "  Bronze, Silver, Gold, lineage", "app (phone and desktop)", "  the test to ask for first", "  calories and diet from guidelines", "paper kit"])
    right = [X[0] + W, X[1] + W, X[2] + W, X[3] + W + 0.025]
    for i in range(4):
        arrow(ax, (right[i] + 0.002, Y + H / 2), (X[i + 1] - 0.002, Y + H / 2), lw=2)
    arrow(ax, (X[4] + W + 0.037, Y + 0.45), (X[5] - 0.003, Y + 0.45), color=EDGE["ml"], lw=2)
    arrow(ax, (X[4] + W + 0.037, Y + 0.12), (X[5] - 0.003, Y + 0.12), color=EDGE["out"], lw=2)
    arrow(ax, (X[5] + 0.1, Y + 0.25), (X[5] + 0.1, Y + 0.22), color=EDGE["ml"], lw=2)
    box(ax, 0.01, 0.06, 0.975, 0.19, "audit", "Under every layer", [], title_size=10)
    for i, (h, t) in enumerate([("meta", "sources, files, measures, rules:\nthe lists that drive the code"),
                                ("audit", "load_log, event_log, quality_gate,\npublisher_check, reconciliation"),
                                ("dictionary", f"a plain sentence on every column\n({c['columns']} columns)"),
                                ("lineage", "file -> CSV -> Bronze -> Silver ->\nGold -> feature view -> model -> app"),
                                ("one command", "run_all.bat fresh rebuilds all\nfrom the raw files, then backs up")]):
        ax.text(0.03 + i * 0.195, 0.19, h, fontsize=10, fontweight="bold", color=INK, va="top")
        ax.text(0.03 + i * 0.195, 0.16, t, fontsize=8.5, color=MUTED, va="top", linespacing=1.5)
    ax.text(0.99, 0.015, f"{c['people']:,} people · numbers read from the pulsebridge database", fontsize=8, color=MUTED, ha="right")
    save(fig, "01_proposed_system")


def star_schema(db):
    cols = db.rows("""SELECT t.name AS tbl, c.name AS col, c.column_id,
                      IIF(EXISTS (SELECT 1 FROM sys.index_columns ic JOIN sys.indexes i ON i.object_id = ic.object_id AND i.index_id = ic.index_id
                                  WHERE i.is_primary_key = 1 AND ic.object_id = c.object_id AND ic.column_id = c.column_id), 1, 0) AS pk,
                      IIF(EXISTS (SELECT 1 FROM sys.foreign_key_columns f WHERE f.parent_object_id = c.object_id AND f.parent_column_id = c.column_id), 1, 0) AS fk
                      FROM sys.tables t JOIN sys.columns c ON c.object_id = t.object_id WHERE SCHEMA_NAME(t.schema_id) = 'gold' ORDER BY t.name, c.column_id""")
    fks = db.rows("""SELECT OBJECT_NAME(parent_object_id) AS a, OBJECT_NAME(referenced_object_id) AS b FROM sys.foreign_keys WHERE schema_id = SCHEMA_ID('gold')""")
    rows = {r["tbl"]: db.val(f"SELECT COUNT(*) FROM gold.{r['tbl']}") for r in cols}
    by = {}
    for r in cols:
        by.setdefault(r["tbl"], []).append(r)
    pos = {"dim_person": (0.42, 0.46), "fact_checkup": (0.42, 0.78), "dim_measure": (0.12, 0.80), "dim_level": (0.12, 0.50),
           "fact_watch_day": (0.72, 0.74), "dim_weekday": (0.94, 0.84), "dim_dataset": (0.94, 0.56), "fact_outcome": (0.72, 0.34),
           "fact_food_day": (0.42, 0.15), "person_summary": (0.12, 0.17)}
    keep = {"person_summary": 7, "fact_food_day": 4, "dim_level": 6}
    fig = plt.figure(figsize=(15, 10)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1.05); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0.01, 0.985, "PulseBridge Gold: the star schema", fontsize=16, fontweight="bold", va="top")
    ax.text(0.01, 0.955, "Facts hold the numbers; each foreign key points to a dimension (many to one). person_summary is the flat table: one row per person.",
            fontsize=10, color=MUTED, va="top")
    size = {}
    for t, (x, y) in pos.items():
        kind = "gold" if t.startswith("fact") else ("out" if t == "person_summary" else "silver")
        cs = by[t]
        show = [r for r in cs if r["pk"] or r["fk"]] + [r for r in cs if not (r["pk"] or r["fk"])][: keep.get(t, 6)]
        more = len(cs) - len(show)
        lines = [("PK " if r["pk"] else "FK " if r["fk"] else "    ") + r["col"] for r in show] + ([f"    ... {more} more columns"] if more > 0 else [])
        h = 0.05 + 0.024 * len(lines); w = 0.2
        box(ax, x - w / 2, y - h / 2, w, h, kind, f"{t}  ({rows[t]:,} rows)", lines, title_size=9.5)
        size[t] = (w, h)
    def edge(t, toward):
        """the point where the line from the centre of box t toward another point leaves the box"""
        (x, y), (w, h), (tx, ty) = pos[t], size[t], toward
        dx, dy = tx - x, ty - y
        s = min((w / 2 + 0.006) / abs(dx) if dx else 9e9, (h / 2 + 0.006) / abs(dy) if dy else 9e9)
        return x + dx * s, y + dy * s
    for f in fks:
        a, b = f["a"], f["b"]
        arrow(ax, edge(a, pos[b]), edge(b, pos[a]), color=EDGE["gold"], style="-|>", lw=1.4)
    ax.text(0.99, 0.01, "arrows: foreign key, from the fact to the dimension it uses · read from sys.foreign_keys", fontsize=8, color=MUTED, ha="right")
    save(fig, "02_star_schema")


def ml_ladder(db):
    m = db.rows("""SELECT target, rung, MAX(roc_auc) AS auc FROM ml.metric WHERE run_id = (SELECT MAX(run_id) FROM ml.run) GROUP BY target, rung""") \
        if db.val("SELECT COUNT(*) FROM sys.tables WHERE SCHEMA_NAME(schema_id) = 'ml' AND name = 'metric'") else []
    fig = plt.figure(figsize=(15, 6)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0.01, 0.96, "The ladder: how the models are compared", fontsize=16, fontweight="bold", va="top")
    ax.text(0.01, 0.89, "Same people, same models. Each step adds one thing a person can measure. The rise from step 2 to step 3 is what the watch sees.",
            fontsize=10, color=MUTED, va="top")
    steps = [("1  age, sex", "what you are", "source"), ("2  + body", "a scale and a tape:\nBMI, waist", "silver"),
             ("3  + watch", "steps, sleep, day-to-day\nspread, weekend, quietest day", "ml"), ("4  + food", "one day: calories, salt,\nfiber, saturated fat, sugar", "out"),
             ("5  + check-up", "blood, urine, pressure\n(only to predict death)", "gold")]
    for i, (t, d, k) in enumerate(steps):
        x, y = 0.02 + i * 0.195, 0.22 + i * 0.09
        box(ax, x, y, 0.175, 0.3, k, t, [])
        ax.text(x + 0.008, y + 0.22, d, fontsize=9, color=INK, va="top", linespacing=1.5)
        if i:
            arrow(ax, (x - 0.02, y - 0.04), (x + 0.01, y - 0.005), lw=1.6)
    if m:
        dia = {r["rung"]: r["auc"] for r in m if r["target"] == "t_diabetes"}
        ax.text(0.02, 0.1, "Sugar in the diabetes range, best ROC-AUC per step: " +
                "  ·  ".join(f"{k.split(' ', 1)[0]}: {float(v):.2f}" for k, v in sorted(dia.items())), fontsize=10, color=INK)
    ax.text(0.02, 0.04, "Targets: diabetes-range sugar, high cholesterol, low HDL, blood pressure stage 2, kidney disease sign, anemia, metabolic syndrome, death by 2019.",
            fontsize=9, color=MUTED)
    save(fig, "03_ml_ladder")


if __name__ == "__main__":
    db = DB(r"localhost\SQLEXPRESS", "pulsebridge")
    proposed_system(db)
    star_schema(db)
    ml_ladder(db)
