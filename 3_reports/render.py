"""Page renderer for the PulseBridge reports: blocks -> Markdown or standalone HTML (English, or Arabic right to left).
Copied from sql_layers/04_reports/make_reports.py (the rendering part only), so the two projects look the same."""
import argparse, datetime as dt, decimal, html, re, sys
from pathlib import Path

import pyodbc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


# ---------------------------------------------------------------------------------------------- database
class DB:
    def __init__(self, server, database):
        drivers = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server")
                   if d in pyodbc.drivers()]
        if not drivers:
            sys.exit("No SQL Server ODBC driver found")
        self.cn = pyodbc.connect(f"Driver={{{drivers[0]}}};Server={server};Database={database};"
                                 "Trusted_Connection=yes;TrustServerCertificate=yes;Encrypt=no", autocommit=True)
        self.driver = drivers[0]

    def rows(self, sql, *params):
        cur = self.cn.cursor()
        cur.execute("SET NOCOUNT ON; SET ANSI_WARNINGS OFF; " + sql, *params)
        while cur.description is None and cur.nextset():
            pass
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def one(self, sql, *params):
        r = self.rows(sql, *params)
        return r[0] if r else {}

    def val(self, sql, *params):
        r = self.rows(sql, *params)
        return next(iter(r[0].values())) if r else None


# ---------------------------------------------------------------------------------------------- formatting
def fmt(v, col=None, numeric=()):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, (int, decimal.Decimal, float)) and col in numeric:
        if isinstance(v, decimal.Decimal) and v != v.to_integral_value():
            return f"{v:,}"
        if isinstance(v, float) and not v.is_integer():
            return f"{v:,.3f}"
        return f"{int(v):,}"
    return str(v)


def n(v):
    return "-" if v is None else f"{int(v):,}"


def ms(a, b):
    return "-" if a is None or b is None else f"{(b - a).total_seconds() * 1000:,.0f}"


# ---------------------------------------------------------------------------------------------- language
# Every report is built twice: English (the .md and .html) and Arabic (the _ar.html, right to left).
# Report text is written as L(english, arabic). Values read from the database (codes, names, rule and gate texts,
# column descriptions) are data and stay as stored; only the column headers and status pills are translated.
LANG = "en"


def L(en, ar):
    return ar if LANG == "ar" else en


COL_AR = {
    "target_table": "الجدول الهدف", "rows_loaded": "الصفوف المحمّلة", "status": "الحالة", "source_name": "المصدر", "file_name": "اسم الملف",
    "origin_url": "رابط المصدر", "codebook_url": "رابط الـ codebook", "source_bytes": "الحجم (بايت)", "source_rows": "صفوف الملف", "loaded_rows": "صفوف Bronze",
    "published_rows": "العدد المنشور", "description": "الوصف", "source_file": "الملف الأصلي", "source_sha256": "SHA-256 للأصل",
    "landing_sha256": "SHA-256 بعد الاستخراج", "byte_identical": "متطابق بايت ببايت", "step_no": "الخطوة", "operation": "العملية",
    "rule_id": "القاعدة", "rows_affected": "الصفوف المتأثرة", "ms": "المدة (ms)", "detail": "التفاصيل", "bronze_table": "جدول Bronze",
    "manifest_columns": "أعمدة الـ manifest", "table_columns": "أعمدة الجدول", "header_check": "فحص العناوين", "manifest_rows": "صفوف الـ manifest",
    "result": "النتيجة", "variable": "المتغير", "code": "الكود", "published_n": "العدد المنشور", "bronze_n": "العدد في Bronze",
    "statement": "نص الناشر", "defect_id": "رقم العيب", "defect": "العيب", "table_name": "الجدول", "column_name": "العمود",
    "n_affected": "عدد المتأثر", "example": "مثال", "silver_rule": "قاعدة Silver", "n_rows": "عدد الصفوف", "n_columns": "عدد الأعمدة",
    "blank_cells": "خلايا فارغة", "special_code_cells": "خلايا أكواد خاصة", "non_numeric_cells": "خلايا غير رقمية", "untrimmed_cells": "خلايا بمسافات زائدة",
    "duplicate_keys": "مفاتيح مكررة", "orphan_seqn": "SEQN بلا شخص", "previous_run_rows": "صفوف التشغيل السابق", "latest_run_rows": "صفوف التشغيل الأخير",
    "rule_plain_words": "القاعدة بكلام بسيط", "action": "الإجراء", "kind": "النوع", "rows_this_run": "الصفوف في هذا التشغيل",
    "why_it_matters": "لماذا تهم", "reason": "السبب", "sample_keys": "أمثلة مفاتيح", "business_key": "مفتاح العمل", "raw_value": "القيمة الأصلية",
    "dropped_this_run": "المحذوف في هذا التشغيل", "scenario": "السيناريو", "dropped_rank": "ترتيب المحذوف", "dropped_values": "قيم النسخة المحذوفة",
    "kept_values": "قيم النسخة المحتفَظ بها", "note": "ملاحظة", "actual": "الفعلي", "expected": "المتوقع", "gate_id": "الفحص", "grain": "الوحدة (grain)",
    "bronze_rows": "Bronze", "silver_rows": "Silver", "rejected": "مرفوض", "duplicates": "مكرر", "other": "أخرى", "balance": "الفرق",
    "equation": "المعادلة", "other_means": "معنى أخرى", "events": "الأحداث", "last_step": "آخر خطوة", "before_failure": "قبل الفشل",
    "after_rerun": "بعد إعادة التشغيل", "stage_no": "المرحلة", "stage": "الوصف", "cycle_g": "الدورة G", "cycle_h": "الدورة H", "total": "الإجمالي",
    "test_code": "التحليل", "unit": "الوحدة", "n_g": "العدد G", "n_h": "العدد H", "mean_g": "المتوسط G", "mean_h": "المتوسط H",
    "std_diff": "الفرق المعياري", "method_note": "ملاحظة الطريقة", "treatment": "العلاج", "answered": "أجابوا", "taking_it": "يأخذونه",
    "dimension": "المحور", "item": "البند", "value": "القيمة", "data_type": "نوع البيانات", "nullability": "يقبل NULL", "nullable": "يقبل NULL",
    "fact_table": "جدول الحقائق", "person": "الشخص", "cycle": "الدورة", "wear_day": "يوم اللبس", "weekday": "يوم الأسبوع", "device": "الجهاز",
    "lab_test": "التحليل", "blood_indicator": "مؤشر الدم", "disease": "المرض", "dx_source": "مصدر التشخيص", "cause_of_death": "سبب الوفاة",
    "gold_table": "جدول Gold", "role": "الدور", "primary_key": "المفتاح الأساسي", "run_1": "التشغيل 1", "run_2": "التشغيل 2",
    "age_group": "الفئة العمرية", "sex": "الجنس", "rollup_level": "مستوى التجميع", "people": "الأشخاص", "valid_days": "الأيام الصالحة",
    "mims_per_valid_day": "MIMS لكل يوم صالح", "wake_hours_per_day": "ساعات اليقظة/يوم", "sleep_hours_per_day": "ساعات النوم/يوم",
    "survey_years": "سنوات المسح", "lab_results": "نتائج التحاليل", "bp_class": "فئة الضغط", "cube_level": "مستوى الـ cube",
    "adults_tested": "بالغون لهم تحليل", "with_diabetes": "عندهم سكر", "undiagnosed": "لم يُخبَروا", "pct_of_diabetes_undiagnosed": "% غير مُشخَّص",
    "prediabetes_range": "في نطاق ما قبل السكر", "test_group": "مجموعة التحاليل", "drill_level": "مستوى التفصيل", "results": "النتائج",
    "mean_value": "المتوسط", "SUNDAY": "الأحد", "MONDAY": "الإثنين", "TUESDAY": "الثلاثاء", "WEDNESDAY": "الأربعاء", "THURSDAY": "الخميس",
    "FRIDAY": "الجمعة", "SATURDAY": "السبت", "activity_quartile": "ربع الحركة", "quartile_label": "الربع", "mims_from": "MIMS من",
    "mims_to": "MIMS إلى", "deaths": "الوفيات", "person_years": "شخص-سنة", "deaths_per_1000_person_years": "وفيات لكل 1000 شخص-سنة",
    "disease_group": "مجموعة المرض", "disease_code": "المرض", "doctor_told": "قال له الطبيب", "measured": "بالقياس", "area": "المجال",
    "column": "العمود", "backup_file": "ملف النسخة", "size_mb": "الحجم (MB)", "taken_at": "وقت النسخ", "contents": "المحتوى",
    "table_role": "دور الجدول", "key_role": "نوع المفتاح",
}
STATUS_AR = {"PASS": "ناجح", "FAIL": "فشل", "SUCCESS": "نجح", "FAILED": "فشل", "MATCH": "مطابق", "MISMATCH": "غير مطابق",
             "IDENTICAL": "متطابق", "CHANGED": "تغيّر", "yes": "نعم", "no": "لا", "ROLLED_BACK": "تراجع", "SKIPPED": "تم تخطيه",
             "report": "للعرض", "blocking": "مانع"}


NOTE_AR = {"proof": "إثبات", "attention": "انتبه", "info": "معلومة", "finding": "الاستنتاج"}


def col_label(c):
    return COL_AR.get(c, c) if LANG == "ar" else c


# Blocks shared by the Markdown and HTML renderers
def H(id_, title, lead=None):        return ("h2", id_, title, lead)
def P(text):                          return ("p", text)
def T(cols, rows, numeric=(), mono=(), status=(), wide=False, caption=None):
    return ("table", cols, rows, set(numeric), set(mono), set(status), wide, caption)
def KV(pairs):                        return ("kv", pairs)
def TILES(items):                     return ("tiles", items)
def NOTE(kind, text):                 return ("note", kind, text)
def PRE(text):                        return ("pre", text)
def BARS(rows):                       return ("bars", rows)
def UL(items):                        return ("ul", items)
def HBARS(panels, caption=None):      return ("hbars", panels, caption)   # small multiples of horizontal bars, one shared scale
def LINKS(items):                     return ("links", items)             # [(number, title, href, note)] relative links to files
def FIG(path, caption, alt=None):     return ("fig", path, caption, alt or caption)   # a PNG, embedded so the page stays one file


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def to_md(title, subtitle, blocks):
    out = [f"# {title}", "", f"_{subtitle}_", ""]
    for b in blocks:
        k = b[0]
        if k == "h2":
            out += [f"## {b[2]}", ""] + ([b[3], ""] if b[3] else [])
        elif k == "p":
            out += [b[1], ""]
        elif k == "note":
            out += [f"> **{b[1]}**: {b[2]}", ""]
        elif k == "ul":
            out += [f"- {i}" for i in b[1]] + [""]
        elif k == "kv":
            out += ["| | |", "|---|---|"] + [f"| **{md_escape(a)}** | {md_escape(v)} |" for a, v in b[1]] + [""]
        elif k == "tiles":
            out += ["| " + " | ".join(md_escape(t[0]) for t in b[1]) + " |",
                    "|" + "---|" * len(b[1]),
                    "| " + " | ".join(f"**{md_escape(t[1])}**" for t in b[1]) + " |", ""]
        elif k == "table":
            cols, rows, numeric = b[1], b[2], b[3]
            if b[7]:
                out += [f"_{b[7]}_", ""]
            out += ["| " + " | ".join(cols) + " |",
                    "|" + "|".join("---:" if c in numeric else "---" for c in cols) + "|"]
            out += ["| " + " | ".join(md_escape(fmt(r.get(c), c, numeric)) for c in cols) + " |" for r in rows]
            out += [""]
        elif k == "pre":
            out += ["```", b[1].rstrip(), "```", ""]
        elif k == "links":
            out += [f"{i[0]}. [{i[1]}]({i[2].replace(' ', '%20')}) - {i[3]}" for i in b[1]] + [""]
        elif k == "hbars":
            if b[2]:
                out += [f"_{b[2]}_", ""]
            for p in b[1]:
                out += [f"**{p['title']}**", "", "| group | value |", "|---|---:|"]
                out += [f"| {md_escape(r['label'])} | {md_escape(r['text'])} |" for r in p["rows"]] + [""]
        elif k == "fig":
            out += [f"![{b[3]}](../ml_outputs/{Path(b[1]).name})", "", f"_{b[2]}_", ""]
        elif k == "bars":
            out += ["| table | silver | rejected | duplicates | other |", "|---|---:|---:|---:|---:|"]
            out += [f"| {r['table_name']} | {n(r['silver_rows'])} | {n(r['rejected'])} | {n(r['duplicates'])} | {n(r['other'])} |"
                    for r in b[1]] + [""]
    return "\n".join(out) + "\n"


STATUS_CLASS = {"PASS": "ok", "SUCCESS": "ok", "MATCH": "ok", "IDENTICAL": "ok", "yes": "ok",
                "FAIL": "bad", "FAILED": "bad", "MISMATCH": "bad", "CHANGED": "bad", "no": "bad",
                "ROLLED_BACK": "warn", "SKIPPED": "warn", "report": "info", "blocking": "info"}
RULE_RE = re.compile(r"^(BR|[PEKLBDSWHMC])\d{2}$")


def cell_html(v, col, numeric, mono, status):
    s = fmt(v, col, numeric)
    if col in status and s in STATUS_CLASS:
        label = STATUS_AR.get(s, s) if LANG == "ar" else s
        return f'<span class="pill {STATUS_CLASS[s]}">{html.escape(label)}</span>'
    if isinstance(v, str) and v.startswith("https://"):   # *_link columns show the whole address, others the file name
        return f'<a href="{html.escape(v)}">{html.escape(v[8:] if col.endswith("_link") else v.split("/")[-1])}</a>'
    if col in mono and RULE_RE.match(s):
        return f'<code class="rule">{html.escape(s)}</code>'
    if col in mono:
        return f'<code>{html.escape(s)}</code>'
    return html.escape(s)


def to_html(title, subtitle, eyebrow, layer, blocks, standalone, footer=None):
    if footer is None:
        footer = L("Generated by 04_reports/make_reports.py from the pulsebridge_dw database. Every count on this page is a query result.",
                   "أنشأها 04_reports/make_reports.py من قاعدة البيانات pulsebridge_dw. كل رقم في هذه الصفحة نتيجة استعلام.")
    ar = LANG == "ar"
    toc = "".join(f'<li><a href="#{b[1]}">{html.escape(b[2])}</a></li>' for b in blocks if b[0] == "h2")
    body, open_section = [], False
    for b in blocks:
        k = b[0]
        if k == "h2":
            if open_section:
                body.append("</section>")
            body.append(f'<section id="{b[1]}"><h2>{html.escape(b[2])}</h2>')
            if b[3]:
                body.append(f'<p class="lead">{html.escape(b[3])}</p>')
            open_section = True
        elif k == "p":
            body.append(f"<p>{html.escape(b[1])}</p>")
        elif k == "note":
            body.append(f'<div class="note {b[1].lower()}"><strong>{html.escape(NOTE_AR.get(b[1], b[1]) if ar else b[1])}</strong> {html.escape(b[2])}</div>')
        elif k == "ul":
            body.append("<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in b[1]) + "</ul>")
        elif k == "kv":
            body.append('<dl class="kv">' + "".join(f'<dt>{html.escape(a)}</dt><dd dir="auto">{html.escape(str(v))}</dd>' for a, v in b[1]) + "</dl>")
        elif k == "tiles":
            body.append('<div class="tiles">' + "".join(
                f'<div class="tile"><div class="tile-v" dir="ltr">{html.escape(t[1])}</div><div class="tile-k">{html.escape(t[0])}</div>'
                + (f'<div class="tile-s" dir="auto">{html.escape(t[2])}</div>' if len(t) > 2 and t[2] else "") + "</div>" for t in b[1]) + "</div>")
        elif k == "table":
            cols, rows, numeric, mono, status, wide, caption = b[1:]
            head = "".join(f'<th class="{"num" if c in numeric else ""}">{html.escape(col_label(c))}</th>' for c in cols)
            trs = "".join("<tr>" + "".join(
                f'<td class="{"num" if c in numeric else ""}"{" dir=" + chr(34) + "auto" + chr(34) if ar else ""}>{cell_html(r.get(c), c, numeric, mono, status)}</td>' for c in cols)
                + "</tr>" for r in rows)
            cap = f"<caption>{html.escape(caption)}</caption>" if caption else ""
            body.append(f'<div class="tbl{" wide" if wide else ""}"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{trs}</tbody></table></div>')
        elif k == "pre":
            body.append(f'<div class="tbl" dir="ltr"><pre>{html.escape(b[1].rstrip())}</pre></div>')
        elif k == "bars":
            rows_html = []
            for r in b[1]:
                tot = max(int(r["bronze_rows"]), 1)
                segs = "".join(
                    f'<span class="seg {cls}" style="width:{100.0 * int(r[key]) / tot:.4f}%" title="{lab}: {int(r[key]):,}"></span>'
                    for key, cls, lab in (("silver_rows", "s-silver", "silver"), ("rejected", "s-rej", "rejected"),
                                          ("duplicates", "s-dup", "duplicates"), ("other", "s-oth", "other")) if int(r[key]) > 0)
                rows_html.append(
                    f'<div class="bar-row"><div class="bar-label">{html.escape(r["table_name"])}</div>'
                    f'<div class="bar-track">{segs}</div><div class="bar-n">{int(r["bronze_rows"]):,}</div></div>')
            legend = (f'<div class="legend"><span><i class="s-silver"></i>{L("silver", "Silver")}</span><span><i class="s-rej"></i>{L("rejected", "مرفوض")}</span>'
                      f'<span><i class="s-dup"></i>{L("duplicates", "مكرر")}</span><span><i class="s-oth"></i>{L("other (explained)", "أخرى (مشروحة)")}</span>'
                      f'<span class="muted">{L("bar = 100 % of the Bronze rows or cells of each table", "الشريط = 100% من صفوف أو خلايا Bronze لكل جدول")}</span></div>')
            body.append(f'<div class="bars">{"".join(rows_html)}</div>{legend}')
        elif k == "fig":
            import base64
            data = base64.b64encode(Path(b[1]).read_bytes()).decode("ascii")
            body.append(f'<figure class="fig"><img src="data:image/png;base64,{data}" alt="{html.escape(b[3])}">'
                        f'<figcaption>{html.escape(b[2])}</figcaption></figure>')
        elif k == "links":
            body.append('<ol class="deliv">' + "".join(
                f'<li><span class="deliv-n">{html.escape(str(i[0]))}</span><a class="deliv-t" href="{html.escape(i[2])}">{html.escape(i[1])}</a>'
                f'<span class="deliv-s">{html.escape(i[3])}</span></li>' for i in b[1]) + "</ol>")
        elif k == "hbars":
            vmax = max([float(r["value"]) for p in b[1] for r in p["rows"]] + [1e-9])
            panels = "".join(
                f'<div class="hb-panel"><div class="hb-title">{html.escape(p["title"])}</div>' + "".join(
                    f'<div class="hb-row" title="{html.escape(r.get("tip", r["text"]))}"><span class="hb-label">{html.escape(r["label"])}</span>'
                    f'<span class="hb-track"><span class="hb-bar" style="width:{100.0 * float(r["value"]) / vmax:.2f}%"></span></span>'
                    f'<span class="hb-v">{html.escape(r["text"])}</span></div>' for r in p["rows"]) + "</div>" for p in b[1])
            cap = f"<figcaption>{html.escape(b[2])}</figcaption>" if b[2] else ""
            body.append(f'<figure class="hb">{cap}<div class="hb-grid">{panels}</div></figure>')
    if open_section:
        body.append("</section>")
    arabic_font = "&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700" if ar else ""
    page = f"""<title>{html.escape(title)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600{arabic_font}&display=swap">
<style>{CSS}</style>
<div class="page layer-{layer}"{' lang="ar" dir="rtl"' if ar else ''}>
  <header class="band"><div class="wrap">
    <div class="eyebrow">{html.escape(eyebrow)}</div>
    <h1>{html.escape(title)}</h1>
    <p class="sub">{html.escape(subtitle)}</p>
  </div></header>
  <div class="wrap grid">
    <nav class="toc" aria-label="{L('Sections', 'الأقسام')}"><div class="toc-h">{L('Sections', 'الأقسام')}</div><ol>{toc}</ol></nav>
    <main>{"".join(body)}
      <footer class="foot">{html.escape(footer)}</footer>
    </main>
  </div>
</div>"""
    if standalone:
        return (f'<!doctype html>\n<html {"lang=" + chr(34) + "ar" + chr(34) + " dir=" + chr(34) + "rtl" + chr(34) if ar else "lang=" + chr(34) + "en" + chr(34)}>\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                + page.replace("</style>", "</style>\n</head>\n<body>", 1) + "\n</body>\n</html>\n")
    return page + "\n"


CSS = """
/* Layout: an audit ledger. Band header, sticky section index on the left, one reading column of tables. */
:root {
  --paper: #f4f6f5; --sheet: #ffffff; --ink: #17211f; --ink-2: #51605c; --rule: #d6dedb; --tint: #edf2f0;
  --accent: #8e5525; --accent-soft: #f3e6da;
  --pass: #2c7449; --pass-soft: #e1f0e6; --fail: #b1342a; --fail-soft: #f8e1de; --warn: #94600a; --warn-soft: #f6ead2;
  --info: #44606e; --info-soft: #e3ecf0;
  --seg-silver: #6f8796; --seg-rej: #c0533f; --seg-dup: #c99a2e; --seg-oth: #a9b4b0;
  --f-display: "IBM Plex Sans Condensed", "Arial Narrow", "Roboto Condensed", sans-serif;
  --f-body: "IBM Plex Sans", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  --f-mono: "IBM Plex Mono", "Cascadia Mono", Consolas, "Courier New", monospace;
}
.layer-silver { --accent: #3d6476; --accent-soft: #e2ecf1; }
.layer-gold { --accent: #85661a; --accent-soft: #f4ecd6; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --paper: #111716; --sheet: #172020; --ink: #e3ebe8; --ink-2: #9cada8; --rule: #2b3836; --tint: #1c2726;
  --accent: #d4955c; --accent-soft: #3a2a1d;
  --pass: #6fc591; --pass-soft: #1d3326; --fail: #f08b80; --fail-soft: #3d2220; --warn: #e2b25a; --warn-soft: #3a2f1a;
  --info: #9cc0d0; --info-soft: #1f3039;
  --seg-silver: #8fa9b8; --seg-rej: #e07a66; --seg-dup: #e0b552; --seg-oth: #5f6d69; color-scheme: dark; } }
:root[data-theme="dark"] {
  --paper: #111716; --sheet: #172020; --ink: #e3ebe8; --ink-2: #9cada8; --rule: #2b3836; --tint: #1c2726;
  --accent: #d4955c; --accent-soft: #3a2a1d;
  --pass: #6fc591; --pass-soft: #1d3326; --fail: #f08b80; --fail-soft: #3d2220; --warn: #e2b25a; --warn-soft: #3a2f1a;
  --info: #9cc0d0; --info-soft: #1f3039;
  --seg-silver: #8fa9b8; --seg-rej: #e07a66; --seg-dup: #e0b552; --seg-oth: #5f6d69; color-scheme: dark; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) .layer-silver { --accent: #8dbbd0; --accent-soft: #1d3039; } }
:root[data-theme="dark"] .layer-silver { --accent: #8dbbd0; --accent-soft: #1d3039; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) .layer-gold { --accent: #dcbb62; --accent-soft: #352c16; } }
:root[data-theme="dark"] .layer-gold { --accent: #dcbb62; --accent-soft: #352c16; }
body { background: var(--paper); color: var(--ink); font: 15px/1.55 var(--f-body); }
.wrap { max-width: 1240px; margin: 0 auto; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
.band { background: var(--sheet); border-bottom: 3px solid var(--accent); }
.band .wrap { padding-block: 28px 22px; }
.eyebrow { font: 500 12px/1.3 var(--f-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--accent); }
h1 { font: 700 clamp(28px, 4.2vw, 40px)/1.08 var(--f-display); margin: 8px 0 6px; text-wrap: balance; letter-spacing: -.01em; }
.sub { margin: 0; color: var(--ink-2); max-width: 75ch; }
.grid { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 36px; padding-block: 28px 48px; }
.toc { position: sticky; top: calc(env(safe-area-inset-top, 0px) + 16px); align-self: start; font-size: 13px; }
.toc-h { font: 500 11px var(--f-mono); letter-spacing: .08em; text-transform: uppercase; color: var(--ink-2); margin-bottom: 8px; }
.toc ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; counter-reset: s; }
.toc li { counter-increment: s; }
.toc a { display: block; padding: 4px 8px; border-inline-start: 2px solid var(--rule); color: var(--ink); text-decoration: none; }
.toc a::before { content: counter(s) ". "; color: var(--ink-2); font-family: var(--f-mono); font-size: 11px; }
.toc a:hover, .toc a:focus-visible { border-inline-start-color: var(--accent); background: var(--tint); outline: none; }
main { min-width: 0; display: grid; gap: 40px; }
section { min-width: 0; display: grid; gap: 14px; scroll-margin-top: 16px; }
h2 { font: 600 24px/1.2 var(--f-display); margin: 0; padding-bottom: 6px; border-bottom: 1px solid var(--rule); text-wrap: balance; }
p { margin: 0; max-width: 78ch; }
.lead { color: var(--ink-2); }
ul { margin: 0; padding-inline-start: 20px; display: grid; gap: 6px; max-width: 90ch; }
a { color: var(--accent); }
code { font: 13px var(--f-mono); }
code.rule { font-weight: 500; color: var(--accent); background: var(--accent-soft); padding: 1px 6px; border-radius: 3px; white-space: nowrap; }
.kv { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 6px 18px; margin: 0; background: var(--sheet); border: 1px solid var(--rule); padding: 14px 16px; }
.kv dt { color: var(--ink-2); font-size: 13px; }
.kv dd { margin: 0; font-family: var(--f-mono); font-size: 13px; overflow-wrap: anywhere; }
.tiles { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 1px; background: var(--rule); border: 1px solid var(--rule); }
@media (max-width: 1180px) { .tiles { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 560px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.tile { background: var(--sheet); padding: 14px 16px; display: grid; gap: 2px; align-content: start; }
.tile-v { font: 600 26px/1.1 var(--f-display); font-variant-numeric: tabular-nums; color: var(--ink); }
.tile-k { font-size: 13px; color: var(--ink-2); }
.tile-s { font: 12px var(--f-mono); color: var(--accent); }
.tbl { overflow-x: auto; background: var(--sheet); border: 1px solid var(--rule); max-width: 100%; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
caption { text-align: start; padding: 10px 12px 0; color: var(--ink-2); font-size: 12px; }
th { text-align: start; font: 500 11px/1.3 var(--f-mono); letter-spacing: .05em; text-transform: uppercase; color: var(--ink-2);
     background: var(--tint); padding: 8px 10px; border-bottom: 1px solid var(--rule); white-space: nowrap; }
td { padding: 6px 10px; border-bottom: 1px solid var(--rule); vertical-align: top; }
tbody tr:last-child td { border-bottom: 0; }
td.num, th.num { text-align: end; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.num { font-family: var(--f-mono); font-size: 12.5px; }
.tbl.wide td { min-width: 6ch; }
pre { margin: 0; padding: 14px 16px; font: 12.5px/1.5 var(--f-mono); white-space: pre; }
.pill { display: inline-block; font: 500 11px/1.6 var(--f-mono); padding: 0 7px; border-radius: 999px; white-space: nowrap; }
.pill.ok { color: var(--pass); background: var(--pass-soft); }
.pill.bad { color: var(--fail); background: var(--fail-soft); }
.pill.warn { color: var(--warn); background: var(--warn-soft); }
.pill.info { color: var(--info); background: var(--info-soft); }
.note { padding: 12px 14px; border: 1px solid var(--rule); border-inline-start: 3px solid var(--info); background: var(--sheet); max-width: 90ch; }
.note.proof { border-inline-start-color: var(--pass); }
.note.attention { border-inline-start-color: var(--warn); }
.note.finding { border-inline-start-color: var(--accent); }
.fig { margin: 0; background: #fff; border: 1px solid var(--rule); padding: 10px; max-width: 100%; display: grid; gap: 8px; }
.fig img { display: block; max-width: 100%; height: auto; margin: 0 auto; }
.fig figcaption { font-size: 12.5px; color: #4a5458; max-width: 90ch; }
.note strong { font-family: var(--f-mono); font-size: 12px; text-transform: uppercase; letter-spacing: .06em; margin-right: 6px; color: var(--ink-2); }
.bars { display: grid; gap: 8px; background: var(--sheet); border: 1px solid var(--rule); padding: 14px 16px; }
.bar-row { display: grid; grid-template-columns: minmax(120px, 230px) minmax(0, 1fr) 9ch; gap: 12px; align-items: center; }
.bar-label { font: 12.5px var(--f-mono); overflow-wrap: anywhere; }
.bar-track { display: flex; height: 14px; background: var(--tint); overflow: hidden; }
.seg { display: block; height: 100%; min-width: 2px; }   /* a non-zero count never rounds to an invisible 0 px */
.s-silver { background: var(--seg-silver); } .s-rej { background: var(--seg-rej); } .s-dup { background: var(--seg-dup); } .s-oth { background: var(--seg-oth); }
.bar-n { font: 12.5px var(--f-mono); text-align: end; font-variant-numeric: tabular-nums; }
.legend { display: flex; flex-wrap: wrap; gap: 6px 18px; font-size: 12.5px; color: var(--ink-2); }
.legend i { display: inline-block; width: 10px; height: 10px; margin-right: 6px; vertical-align: -1px; }
.muted { color: var(--ink-2); }
.deliv { list-style: none; margin: 0; padding: 0; display: grid; gap: 1px; background: var(--rule); border: 1px solid var(--rule); }
.deliv li { display: grid; grid-template-columns: 4ch minmax(180px, 300px) minmax(0, 1fr); gap: 6px 16px; align-items: baseline; background: var(--sheet); padding: 12px 16px; }
.deliv-n { font: 600 20px/1 var(--f-display); color: var(--accent); font-variant-numeric: tabular-nums; }
.deliv-t { font: 600 16px/1.3 var(--f-display); }
.deliv-s { color: var(--ink-2); font-size: 14px; }
@media (max-width: 700px) { .deliv li { grid-template-columns: 4ch minmax(0, 1fr); } .deliv-s { grid-column: 2; } }
.hb { margin: 0; background: var(--sheet); border: 1px solid var(--rule); padding: 14px 16px; display: grid; gap: 12px; }
.hb figcaption { font-size: 12.5px; color: var(--ink-2); max-width: 90ch; }
.hb-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 18px 28px; }
.hb-title { font: 600 15px/1.2 var(--f-display); margin-bottom: 6px; }
.hb-row { display: grid; grid-template-columns: 9ch minmax(0, 1fr) 6ch; gap: 8px; align-items: center; padding: 3px 4px; }
.hb-row:hover { background: var(--tint); }
.hb-label { font: 12px var(--f-mono); color: var(--ink-2); white-space: nowrap; }
.hb-track { height: 12px; border-inline-start: 1px solid var(--ink-2); }
.hb-bar { display: block; height: 100%; background: var(--accent); border-start-end-radius: 4px; border-end-end-radius: 4px; min-width: 2px; }
.hb-v { font: 12.5px var(--f-mono); text-align: end; font-variant-numeric: tabular-nums; }
.foot { font: 12px var(--f-mono); color: var(--ink-2); border-top: 1px solid var(--rule); padding-top: 12px; }
@media (max-width: 900px) {
  .grid { grid-template-columns: minmax(0, 1fr); gap: 24px; }
  .toc { position: static; }
  .toc ol { grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); }
  .bar-row { grid-template-columns: minmax(0, 1fr) 9ch; }
  .bar-label { grid-column: 1 / -1; }
}
/* Arabic: an Arabic face behind every Latin one, no letter-spacing or capitals (they break joined letters),
   codes and numbers kept left to right inside the right-to-left page */
[lang="ar"] { --f-body: "IBM Plex Sans Arabic", "IBM Plex Sans", "Segoe UI", Tahoma, Arial, sans-serif;
  --f-display: "IBM Plex Sans Arabic", "IBM Plex Sans Condensed", "Segoe UI", Tahoma, Arial, sans-serif; line-height: 1.7; }
[lang="ar"] .eyebrow, [lang="ar"] th, [lang="ar"] .toc-h, [lang="ar"] .note strong { letter-spacing: 0; text-transform: none; font-family: var(--f-body); }
[lang="ar"] th { font-size: 12px; font-weight: 600; }
[lang="ar"] .tile-s { font-family: var(--f-body); font-size: 12.5px; }
[lang="ar"] .eyebrow { font-size: 13px; }
[lang="ar"] code, [lang="ar"] .hb-v, [lang="ar"] .bar-n, [lang="ar"] .bar-label { direction: ltr; unicode-bidi: isolate; }
[lang="ar"] td.num { direction: ltr; }
@media (prefers-reduced-motion: reduce) { * { scroll-behavior: auto !important; } }
"""


