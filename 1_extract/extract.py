"""PulseBridge: step 1, extract.  The raw files -> small CSV files SQL Server can load.

    python 1_extract/extract.py [--inbox ..\\data\\inbox] [--landing C:\\PulseBridgeData\\csv]

Only the columns the project uses are taken, and their values are not changed:
  CDC NHANES 2013-2014 (.XPT)   read with pyreadstat; integers stay integers, nothing is rounded
  PhysioNet steps (.csv.xz)     the file has one column per minute (1,440 a day, wider than a SQL Server table can be),
                                so this step adds the minutes of each day into one number: steps per day
  NCHS deaths (.dat)            fixed-width text; the 4 fields are cut at the positions of NCHS's own read-in program
  Fitbit users (Zenodo .zip)    the daily-steps and sleep tables of both exports, with the export file name
  Guidelines (guidelines.csv)   written by us from published health and diet guidelines, one source per row
Writes _manifest.csv (rows, columns, SHA-256 of the original and of the CSV) and _cdc_published.csv
(the counts CDC prints in its codebooks, used by the Bronze publisher check).
"""
import argparse, csv, hashlib, html, lzma, re, shutil, sys, zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat

HERE = Path(__file__).resolve().parent
WAREHOUSE = HERE.parent
PROJECT = WAREHOUSE.parent

# landing file -> (source, original file, columns we take)
CDC = {
    "cdc_people.csv":                   ("DEMO_H",   ["SEQN", "RIAGENDR", "RIDAGEYR"]),
    "cdc_sugar_test.csv":               ("GHB_H",    ["SEQN", "LBXGH"]),
    "cdc_fasting_sugar_test.csv":       ("GLU_H",    ["SEQN", "LBXGLU"]),
    "cdc_cholesterol_test.csv":         ("TCHOL_H",  ["SEQN", "LBXTC"]),
    "cdc_hdl_test.csv":                 ("HDL_H",    ["SEQN", "LBDHDD"]),
    "cdc_triglyceride_test.csv":        ("TRIGLY_H", ["SEQN", "LBXTR", "LBDLDL"]),
    "cdc_kidney_blood_test.csv":        ("BIOPRO_H", ["SEQN", "LBXSCR"]),
    "cdc_kidney_urine_test.csv":        ("ALB_CR_H", ["SEQN", "URDACT"]),
    "cdc_blood_count.csv":              ("CBC_H",    ["SEQN", "LBXHGB"]),
    "cdc_body.csv":                     ("BMX_H",    ["SEQN", "BMXWT", "BMXHT", "BMXBMI", "BMXWAIST"]),
    "cdc_blood_pressure.csv":           ("BPX_H",    ["SEQN", "BPXSY1", "BPXDI1", "BPXSY2", "BPXDI2", "BPXSY3", "BPXDI3", "BPXSY4", "BPXDI4"]),
    "cdc_diabetes_question.csv":        ("DIQ_H",    ["SEQN", "DIQ010"]),
    "cdc_bp_cholesterol_questions.csv": ("BPQ_H",    ["SEQN", "BPQ020", "BPQ080"]),
    "cdc_kidney_question.csv":          ("KIQ_U_H",  ["SEQN", "KIQ022"]),
    "cdc_food_day.csv":                 ("DR1TOT_H", ["SEQN", "DR1DRSTZ", "DR1TKCAL", "DR1TPROT", "DR1TCARB", "DR1TSUGR", "DR1TFIBE",
                                                      "DR1TTFAT", "DR1TSFAT", "DR1TSODI"]),
    "cdc_watch_days.csv":               ("PAXDAY_H", ["SEQN", "PAXDAYD", "PAXDAYWD", "PAXWWMD", "PAXSWMD", "PAXQFD"]),
}
MORT_FILE = "NHANES_2013_2014_MORT_2019_PUBLIC.dat"
MORT_FIELDS = [("SEQN", 1, 14), ("ELIGSTAT", 15, 15), ("MORTSTAT", 16, 16), ("PERMTH_EXM", 46, 48)]   # 1-based, inclusive
STEPS_FILE = "nhanes_steps_2011_2014/csv/nhanes_1440_scsslsteps.csv.xz"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def as_text(series):
    """numbers -> text exactly: '' for missing, whole numbers without '.0', others positional (never 1e-05)."""
    if not pd.api.types.is_numeric_dtype(series):
        return series.fillna("").astype(str)
    a = series.to_numpy(dtype="float64")
    out = np.full(a.shape, "", dtype=object)
    ok = ~np.isnan(a)
    whole = ok & (a == np.floor(np.where(ok, a, 0)))
    out[whole] = a[whole].astype(np.int64).astype(str)
    out[ok & ~whole] = [np.format_float_positional(x, trim="-") for x in a[ok & ~whole]]
    return pd.Series(out, index=series.index)


def write_csv(df, path):
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
    return len(df), len(df.columns)


ROW_RE = re.compile(r'<td scope="row" class="values">(.*?)</td>\s*<td class="values">(.*?)</td>\s*'
                    r'<td class="values" align="right">\s*(\d+)\s*</td>', re.S)


def published_counts(htm, name, variables):
    """The frequency table CDC prints for each of our variables: (file, variable, code, description, count)."""
    page = htm.read_text(encoding="utf-8", errors="replace")
    rows = []
    for section in page.split('<h3 class="vartitle" id="')[1:]:
        var = section.split('"', 1)[0].strip()
        if var in variables:
            for code, desc, cnt in ROW_RE.findall(section):
                clean = lambda t: html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"\s+", " ", t))).strip()
                rows.append([name, var, clean(code), clean(desc), int(cnt)])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inbox", default=str(PROJECT / "data" / "inbox"))
    ap.add_argument("--landing", default=r"C:\PulseBridgeData\csv")
    a = ap.parse_args()
    inbox, landing = Path(a.inbox), Path(a.landing)
    landing.mkdir(parents=True, exist_ok=True)
    manifest, published, demo_seqn = [], [], None

    # 1) CDC NHANES 2013-2014: only the columns we use
    for out, (name, cols) in CDC.items():
        src = inbox / "cdc" / f"{name}.XPT"
        df, _ = pyreadstat.read_xport(str(src), usecols=cols, disable_datetime_conversion=True)
        df = df[cols].apply(as_text)
        if name == "DEMO_H":
            demo_seqn = set(df["SEQN"])
        n, k = write_csv(df, landing / out)
        manifest.append([out, "CDC NHANES 2013-2014", f"cdc/{name}.XPT", sha256(src), sha256(landing / out), n, k])
        published += published_counts(inbox / "codebooks" / f"{name}.htm", name, set(cols) - {"SEQN"})
        # proof: the CSV says exactly what the XPT says
        back = pd.read_csv(landing / out, dtype=str, keep_default_na=False)
        assert back.equals(df.reset_index(drop=True)), f"{out}: CSV differs from XPT"

    # 2) PhysioNet: steps per minute -> steps per day (people of 2013-2014 only)
    src = inbox / STEPS_FILE
    parts = []
    with lzma.open(src, "rt") as fh:
        for chunk in pd.read_csv(fh, chunksize=4000, na_values=["NA"]):
            chunk = chunk[chunk["SEQN"].astype(str).isin(demo_seqn)]
            if chunk.empty:
                continue
            minutes = chunk.filter(like="min_")
            day = pd.DataFrame({"SEQN": chunk["SEQN"], "PAXDAYM": chunk["PAXDAYM"], "PAXDAYWM": chunk["PAXDAYWM"],
                                "steps": minutes.sum(axis=1, min_count=1), "minutes_with_data": minutes.notna().sum(axis=1)})
            parts.append(day)
    steps = pd.concat(parts).apply(as_text)
    n, k = write_csv(steps, landing / "physionet_daily_steps.csv")
    manifest.append(["physionet_daily_steps.csv", "PhysioNet minute-level steps (NHANES)", STEPS_FILE, sha256(src),
                     sha256(landing / "physionet_daily_steps.csv"), n, k])

    # 3) NCHS deaths: fixed width -> 4 columns, text kept as is (a '.' stays a '.')
    src = inbox / "mortality" / MORT_FILE
    lines = src.read_text(encoding="ascii").splitlines()
    mort = pd.DataFrame([{c: line[a - 1:b].strip() for c, a, b in MORT_FIELDS} for line in lines])
    n, k = write_csv(mort, landing / "nchs_deaths.csv")
    manifest.append(["nchs_deaths.csv", "NCHS Linked Mortality 2019", f"mortality/{MORT_FILE}", sha256(src),
                     sha256(landing / "nchs_deaths.csv"), n, k])

    # 4) Fitbit users: daily steps and sleep from both exports, values as text
    act, slp, zips = [], [], sorted((inbox / "fitbit").glob("mturkfitbit_export_*.zip"))
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            for member in zf.namelist():
                if member.endswith("dailyActivity_merged.csv"):
                    d = pd.read_csv(zf.open(member), dtype=str, keep_default_na=False)[["Id", "ActivityDate", "TotalSteps"]]
                    act.append(d.assign(export_file=z.name))
                elif member.endswith("sleepDay_merged.csv"):
                    d = pd.read_csv(zf.open(member), dtype=str, keep_default_na=False)[["Id", "SleepDay", "TotalMinutesAsleep"]]
                    slp.append(d.assign(export_file=z.name))
    zip_hash = ";".join(sha256(z) for z in zips)
    for out, frames in (("fitbit_daily_steps.csv", act), ("fitbit_sleep.csv", slp)):
        n, k = write_csv(pd.concat(frames), landing / out)
        manifest.append([out, "Fitbit users (Zenodo 53894)", ";".join(f"fitbit/{z.name}" for z in zips), zip_hash,
                         sha256(landing / out), n, k])

    # 5) Guidelines: written by us, copied as is
    shutil.copyfile(HERE / "guidelines.csv", landing / "guidelines.csv")
    g = pd.read_csv(landing / "guidelines.csv", dtype=str)
    manifest.append(["guidelines.csv", "Health and diet guidelines (one source per row)", "warehouse/1_extract/guidelines.csv",
                     sha256(HERE / "guidelines.csv"), sha256(landing / "guidelines.csv"), len(g), len(g.columns)])

    with open(landing / "_manifest.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["landing_file", "source", "original_file", "original_sha256", "landing_sha256", "rows", "columns"])
        w.writerows(manifest)
    with open(landing / "_cdc_published.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["cdc_file", "variable", "code", "description", "published_count"])
        w.writerows(published)
    for m in manifest:
        print(f"{m[0]:<32} {m[5]:>7,} rows  {m[6]} columns   from {m[2]}")
    print(f"_cdc_published.csv              {len(published):>7,} codebook lines")


if __name__ == "__main__":
    main()
