"""Build the verified bibliography of the paper.

Reads the citation keys of manuscript.md in order of first appearance, takes each DOI from the
verified OpenAlex records (with the manual corrections below), downloads CSL-JSON metadata from
doi.org (Crossref or DataCite), adds the references that have no DOI by hand, and writes
    refs/references.json   CSL-JSON   (Zotero: File > Import)
    refs/references.bib    BibTeX     (Zotero: File > Import)
    refs/references.ris    RIS        (Zotero: File > Import)
    refs/ieee.json         key -> number and IEEE-style string, used by build_paper.py
"""
import html, json, re, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parent
OUT = PAPER / "refs"
OUT.mkdir(exist_ok=True)
CACHE = OUT / "csl_cache.json"
UA = {"User-Agent": "PulseBridge-reference-builder (academic project)",
      "Accept": "application/vnd.citationstyles.csl+json"}

# DOIs corrected by hand after checking the publisher page (OpenAlex matched another version)
DOI_FIX = {
    "breiman2001": "10.1023/a:1010933404324",
    "grundy2005": "10.1161/circulationaha.105.169404",
    "whelton2018": "10.1161/hyp.0000000000000065",
    "kdigo2013": "10.1038/kisup.2012.64",
    "koffman2024": "10.13026/d7sw-f662",
    "sakib2022": "10.1109/tensymp54529.2022.9864564",
    "wang2015prov": "10.1109/bigdata.2015.7364047",
    "tang2019sac": "10.1109/icde.2019.00215",
    "akhlaghi2021": "10.1109/mcse.2021.3072860",
    "efron1993": "10.1007/978-1-4899-4541-9",
    "goldberger2000": "10.1161/01.cir.101.23.e215",
    "salem2022": "10.3390/app12030950",
    "elhasnony2022": "10.3390/s22031184",
    "shams2021": "10.1016/j.compbiomed.2021.104606",
    "singh2020": "10.3390/jimaging6060052",
    # application and usability (checked on the publisher pages, December 2026)
    "herrmann2024": "10.1016/j.jshs.2023.10.010",
    "bull2020": "10.1136/bjsports-2020-102955",
    "bangor2008": "10.1080/10447310802205776",
    "alghannam2018": "10.1080/10447318.2017.1388099",
}

# References without a usable DOI, written by hand from the publication itself
MANUAL = {
    "kimball2013": {"type": "book", "title": "The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling",
                    "author": [{"family": "Kimball", "given": "Ralph"}, {"family": "Ross", "given": "Margy"}],
                    "edition": "3", "publisher": "Wiley", "publisher-place": "Indianapolis, IN, USA",
                    "issued": {"date-parts": [[2013]]}, "ISBN": "978-1-118-53080-1"},
    "pedregosa2011": {"type": "article-journal", "title": "Scikit-learn: Machine learning in Python",
                      "author": [{"family": "Pedregosa", "given": "Fabian"}, {"family": "Varoquaux", "given": "Gaël"},
                                 {"family": "Gramfort", "given": "Alexandre"}, {"family": "Michel", "given": "Vincent"},
                                 {"family": "Thirion", "given": "Bertrand"}, {"family": "Grisel", "given": "Olivier"},
                                 {"family": "Blondel", "given": "Mathieu"}, {"family": "Prettenhofer", "given": "Peter"},
                                 {"family": "Weiss", "given": "Ron"}, {"family": "Dubourg", "given": "Vincent"},
                                 {"family": "Vanderplas", "given": "Jake"}, {"family": "Passos", "given": "Alexandre"},
                                 {"family": "Cournapeau", "given": "David"}, {"family": "Brucher", "given": "Matthieu"},
                                 {"family": "Perrot", "given": "Matthieu"}, {"family": "Duchesnay", "given": "Édouard"}],
                      "container-title": "Journal of Machine Learning Research", "container-title-short": "J. Mach. Learn. Res.",
                      "volume": "12", "page": "2825-2830", "issued": {"date-parts": [[2011]]},
                      "URL": "https://jmlr.org/papers/v12/pedregosa11a.html"},
    "lundberg2017": {"type": "paper-conference", "title": "A unified approach to interpreting model predictions",
                     "author": [{"family": "Lundberg", "given": "Scott M."}, {"family": "Lee", "given": "Su-In"}],
                     "container-title": "Advances in Neural Information Processing Systems 30 (NIPS 2017)",
                     "container-title-short": "Proc. Adv. Neural Inf. Process. Syst.",
                     "volume": "30", "page": "4765-4774", "issued": {"date-parts": [[2017]]},
                     "URL": "https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html"},
    "armbrust2021": {"type": "paper-conference",
                     "title": "Lakehouse: A new generation of open platforms that unify data warehousing and advanced analytics",
                     "author": [{"family": "Armbrust", "given": "Michael"}, {"family": "Ghodsi", "given": "Ali"},
                                {"family": "Xin", "given": "Reynold"}, {"family": "Zaharia", "given": "Matei"}],
                     "container-title": "Proceedings of the 11th Conference on Innovative Data Systems Research (CIDR)",
                     "container-title-short": "Proc. 11th Conf. Innov. Data Syst. Res. (CIDR)",
                     "publisher-place": "Online", "issued": {"date-parts": [[2021]]},
                     "URL": "https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf"},
    "johnson2014": {"type": "report", "title": "National Health and Nutrition Examination Survey: Sample design, 2011–2014",
                    "author": [{"family": "Johnson", "given": "Clifford L."}, {"family": "Dohrmann", "given": "Sylvia M."},
                               {"family": "Burt", "given": "Vicki L."}, {"family": "Mohadjer", "given": "Leyla K."}],
                    "container-title": "Vital and Health Statistics, Series 2", "container-title-short": "Vital Health Stat. 2",
                    "number": "162", "page": "1-33", "publisher": "National Center for Health Statistics",
                    "publisher-place": "Hyattsville, MD, USA", "issued": {"date-parts": [[2014]]},
                    "URL": "https://www.cdc.gov/nchs/data/series/sr_02/sr02_162.pdf"},
    "nhanes2013": {"type": "dataset", "title": "National Health and Nutrition Examination Survey 2013–2014: Data, documentation, codebooks, and frequencies",
                   "author": [{"literal": "Centers for Disease Control and Prevention, National Center for Health Statistics"}],
                   "publisher": "U.S. Department of Health and Human Services", "publisher-place": "Hyattsville, MD, USA",
                   "issued": {"date-parts": [[2016]]},
                   "URL": "https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013"},
    "nchs2019": {"type": "dataset", "title": "2019 public-use linked mortality files",
                 "author": [{"literal": "National Center for Health Statistics"}],
                 "publisher": "Centers for Disease Control and Prevention", "publisher-place": "Hyattsville, MD, USA",
                 "issued": {"date-parts": [[2022]]}, "URL": "https://www.cdc.gov/nchs/data-linkage/mortality-public.htm"},
    "who2011": {"type": "report", "title": "Haemoglobin concentrations for the diagnosis of anaemia and assessment of severity",
                "author": [{"literal": "World Health Organization"}], "number": "WHO/NMH/NHD/MNM/11.1",
                "publisher": "World Health Organization", "publisher-place": "Geneva, Switzerland",
                "issued": {"date-parts": [[2011]]}, "URL": "https://iris.who.int/handle/10665/85839"},
    "who2000": {"type": "report", "title": "Obesity: Preventing and managing the global epidemic. Report of a WHO consultation",
                "author": [{"literal": "World Health Organization"}], "collection-title": "WHO Technical Report Series",
                "number": "894", "publisher": "World Health Organization", "publisher-place": "Geneva, Switzerland",
                "issued": {"date-parts": [[2000]]}, "URL": "https://iris.who.int/handle/10665/42330"},
    "nhlbi1998": {"type": "report", "title": "Clinical guidelines on the identification, evaluation, and treatment of overweight and obesity in adults: The evidence report",
                  "author": [{"literal": "National Heart, Lung, and Blood Institute"}], "number": "NIH Publication No. 98-4083",
                  "publisher": "National Institutes of Health", "publisher-place": "Bethesda, MD, USA",
                  "issued": {"date-parts": [[1998]]}, "URL": "https://www.ncbi.nlm.nih.gov/books/NBK2003/"},
    # DOI checked (doi.org -> aaai.org/ojs/index.php/aimagazine/article/view/1230); the registrar serves no CSL metadata
    "fayyad1996": {"type": "article-journal", "title": "From data mining to knowledge discovery in databases",
                   "author": [{"family": "Fayyad", "given": "Usama"}, {"family": "Piatetsky-Shapiro", "given": "Gregory"}, {"family": "Smyth", "given": "Padhraic"}],
                   "container-title": "AI Magazine", "volume": "17", "issue": "3", "page": "37-54", "issued": {"date-parts": [[1996]]},
                   "DOI": "10.1609/aimag.v17i3.1230"},
    "brooke1996": {"type": "chapter", "title": "SUS: A ‘quick and dirty’ usability scale",
                   "author": [{"family": "Brooke", "given": "John"}],
                   "container-title": "Usability Evaluation in Industry, P. W. Jordan, B. Thomas, B. A. Weerdmeester, and I. L. McClelland, Eds",
                   "publisher": "Taylor & Francis", "publisher-place": "London, U.K.", "page": "189-194", "issued": {"date-parts": [[1996]]}},
    "lewis2018": {"type": "article-journal", "title": "Item benchmarks for the System Usability Scale",
                  "author": [{"family": "Lewis", "given": "James R."}, {"family": "Sauro", "given": "Jeff"}],
                  "container-title": "Journal of Usability Studies", "volume": "13", "issue": "3", "page": "158-167",
                  "issued": {"date-parts": [[2018]]}, "URL": "https://uxpajournal.org/wp-content/uploads/sites/7/pdf/JUS_Lewis_May2018.pdf"},
    "dga2020": {"type": "report", "title": "Dietary Guidelines for Americans, 2020–2025", "edition": "9",
                "author": [{"literal": "U.S. Department of Agriculture and U.S. Department of Health and Human Services"}],
                "publisher": "U.S. Department of Agriculture", "publisher-place": "Washington, DC, USA",
                "issued": {"date-parts": [[2020, 12]]}, "URL": "https://www.dietaryguidelines.gov"},
}


def load_verified():
    doi = {}
    for f in ["verified.json", "verified2.json", "verified3.json"]:
        for it in json.load(open(HERE / f, encoding="utf-8-sig")):
            if it.get("doi") and it["key"] not in doi:
                doi[it["key"]] = it["doi"].lower()
    doi.update(DOI_FIX)
    return doi


def cited_keys():
    md = (PAPER / "manuscript.md").read_text(encoding="utf-8")
    keys = []
    for m in re.finditer(r"\[@([^\]]+)\]", md):
        for k in m.group(1).split(";"):
            k = k.strip().lstrip("@")
            if k not in keys:
                keys.append(k)
    return keys


def fetch(doi, cache):
    if doi in cache:
        return cache[doi]
    for attempt in range(4):
        try:
            req = urllib.request.Request("https://doi.org/" + doi, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                cache[doi] = json.loads(r.read().decode("utf8"))
                CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf8")
                time.sleep(0.4)
                return cache[doi]
        except Exception as e:
            print("   retry", doi, e)
            time.sleep(3 * (attempt + 1))
    raise SystemExit("could not fetch " + doi)


KEEP = ["type", "title", "author", "editor", "container-title", "container-title-short", "volume", "issue", "page",
        "article-number", "issued", "DOI", "URL", "publisher", "publisher-place", "ISBN", "edition", "number",
        "collection-title", "event", "version"]


PATCH = {
    "ncep2002": {"author": [{"literal": "National Cholesterol Education Program (NCEP) Expert Panel on Detection, Evaluation, and Treatment of High Blood Cholesterol in Adults"}],
                 "title": "Third report of the National Cholesterol Education Program (NCEP) Expert Panel on Detection, Evaluation, and Treatment of High Blood Cholesterol in Adults (Adult Treatment Panel III) final report",
                 "page": "3143-3421"},
    "kdigo2013": {"author": [{"literal": "Kidney Disease: Improving Global Outcomes (KDIGO) CKD Work Group"}]},
    "buneman2001": {"type": "paper-conference", "author": [{"family": "Buneman", "given": "Peter"}, {"family": "Khanna", "given": "Sanjeev"},
                    {"family": "Tan", "given": "Wang-Chiew"}],
                    "container-title": "Database Theory — ICDT 2001 (Lecture Notes in Computer Science, vol. 1973)"},
    "efron1993": {"publisher": "Chapman & Hall", "publisher-place": "New York, NY, USA"},
    "riley2020": {"volume": "368"},
    "sterne2009": {"issue": None, "page": "b2393"},
    "ada2024": {"issue": "Suppl. 1"},
    "koffman2024": {"version": "1.0.2", "publisher": "PhysioNet"},
}


def fix_name(a):
    a = dict(a)
    if "name" in a and "family" not in a:
        return {"literal": a["name"]}
    for k in ("family", "given"):
        v = a.get(k, "")
        if v.isupper() and len(v) > 2:
            a[k] = v.title()
    return {k: a[k] for k in ("family", "given", "literal") if a.get(k)}


def tidy(v):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", v))).replace("-–", "–").strip()


def clean(csl, key):
    c = {k: csl[k] for k in KEEP if k in csl}
    for k in ["title", "container-title", "container-title-short", "collection-title", "publisher"]:
        if isinstance(c.get(k), list):
            c[k] = c[k][0] if c[k] else ""
        if isinstance(c.get(k), str):
            c[k] = tidy(c[k])
    sub = csl.get("subtitle")
    sub = sub[0] if isinstance(sub, list) and sub else (sub if isinstance(sub, str) else "")
    if sub and sub.lower() not in c.get("title", "").lower():
        c["title"] = c["title"].rstrip(":") + ": " + tidy(sub)
    pp = csl.get("published-print") or csl.get("journal-issue", {}).get("published-print")
    if pp and "date-parts" in pp:
        c["issued"] = {"date-parts": [pp["date-parts"][0][:1]]}
    if not c.get("issued") or "date-parts" not in c.get("issued", {}):
        for alt in ["published-online", "published", "created"]:
            if alt in csl and "date-parts" in csl[alt]:
                c["issued"] = {"date-parts": [csl[alt]["date-parts"][0][:1]]}
                break
    c["author"] = [fix_name(a) for a in c.get("author", []) if not str(a.get("name", "")).startswith("On behalf of")]
    c.pop("container-title-short", None)
    c["type"] = {"journal-article": "article-journal", "proceedings-article": "paper-conference",
                 "book-chapter": "chapter", "posted-content": "article"}.get(c.get("type"), c.get("type"))
    for k, v in PATCH.get(key, {}).items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    c["id"] = key
    c["citation-key"] = key
    return c


# ---------- IEEE formatting ----------
def initials(given):
    parts = re.split(r"([\s\-]+)", given.strip())
    out = ""
    for p in parts:
        if p.strip() == "":
            out += " " if p else ""
        elif p.strip() == "-":
            out += "-"
        else:
            out += p[0] + "."
    return re.sub(r"\s+", " ", out).strip()


def name(a):
    if "literal" in a:
        return a["literal"]
    g = a.get("given", "")
    return (initials(g) + " " if g else "") + a.get("family", "")


def authors_ieee(auth):
    if not auth:
        return ""
    if len(auth) > 6:
        return name(auth[0]) + " et al."
    names = [name(a) for a in auth]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return names[0] + " and " + names[1]
    return ", ".join(names[:-1]) + ", and " + names[-1]


def year(c):
    try:
        return str(c["issued"]["date-parts"][0][0])
    except Exception:
        return "n.d."


def pages(p):
    p = str(p).replace("--", "–").replace("-", "–")
    return ("pp. " if "–" in p else "p. ") + p


def ieee(c):
    t = c.get("type", "")
    au = authors_ieee(c.get("author", []))
    title = c.get("title", "").rstrip(".")
    venue = c.get("container-title", "")
    y = year(c)
    doi = c.get("DOI")
    tail = f", doi: {doi.lower()}." if doi else (f". [Online]. Available: {c['URL']}" if c.get("URL") else ".")
    if t == "book":
        ed = f", {c['edition']}rd ed." if c.get("edition") == "3" else ""
        return f"{au}, {title}{ed or '.'} {c.get('publisher-place', '')}: {c.get('publisher', '')}, {y}{tail}"
    if t in ("report",):
        num = f", {c['collection-title']} {c['number']}" if c.get("collection-title") else (f", {c['number']}" if c.get("number") else "")
        cont = f" {c['container-title-short']}, no. {c['number']}," if c.get("container-title-short") else ""
        if cont:
            return f"{au}, “{title},”{cont} {pages(c['page'])}, {y}{tail}"
        return f"{au}, “{title},” {c.get('publisher', '')}, {c.get('publisher-place', '')}{num}, {y}{tail}"
    if t == "dataset":
        ver = f", version {c['version']}" if c.get("version") else ""
        pub = c.get("publisher", "")
        return f"{au}, “{title},” {pub}{ver}, {y}{tail}"
    if t in ("paper-conference", "proceedings-article"):
        vol = f", vol. {c['volume']}" if c.get("volume") else ""
        pg = f", {pages(c['page'])}" if c.get("page") else ""
        return f"{au}, “{title},” in {venue}{vol}, {y}{pg}{tail}"
    if t == "chapter":
        pg = f", {pages(c['page'])}" if c.get("page") else ""
        return f"{au}, “{title},” in {venue}. {c.get('publisher-place', '')}: {c.get('publisher', '')}, {y}{pg}{tail}".replace(". :", ".")
    vol = f", vol. {c['volume']}" if c.get("volume") else ""
    iss = f", no. {c['issue']}" if c.get("issue") else ""
    pg = f", {pages(c['page'])}" if c.get("page") else (f", Art. no. {c['article-number']}" if c.get("article-number") else "")
    return f"{au}, “{title},” {venue}{vol}{iss}{pg}, {y}{tail}"


# ---------- BibTeX and RIS ----------
BIBTYPE = {"article-journal": "article", "paper-conference": "inproceedings", "proceedings-article": "inproceedings",
           "book": "book", "chapter": "incollection", "report": "techreport", "dataset": "misc"}
RISTYPE = {"article-journal": "JOUR", "paper-conference": "CONF", "proceedings-article": "CONF", "book": "BOOK",
           "chapter": "CHAP", "report": "RPRT", "dataset": "DATA"}


def bib_names(auth):
    return " and ".join("{" + a["literal"] + "}" if "literal" in a else f"{a.get('family', '')}, {a.get('given', '')}".strip(", ")
                        for a in auth)


def to_bib(c):
    t = BIBTYPE.get(c.get("type"), "misc")
    f = {"author": bib_names(c.get("author", [])), "title": "{" + c.get("title", "") + "}", "year": year(c)}
    cont = c.get("container-title", "")
    if t == "article":
        f["journal"] = cont
    elif t in ("inproceedings", "incollection"):
        f["booktitle"] = cont
    elif t == "techreport":
        f["institution"] = c.get("publisher", "")
        if c.get("number"):
            f["number"] = c["number"]
    for a, b in [("volume", "volume"), ("issue", "number"), ("page", "pages"), ("DOI", "doi"), ("URL", "url"),
                 ("publisher", "publisher"), ("ISBN", "isbn"), ("edition", "edition")]:
        if c.get(a) and b not in f:
            f[b] = str(c[a]).replace("-", "--") if b == "pages" else str(c[a])
    body = ",\n".join(f"  {k} = {{{v}}}" if not v.startswith("{") else f"  {k} = {v}" for k, v in f.items() if v)
    return f"@{t}{{{c['id']},\n{body}\n}}\n"


def to_ris(c):
    lines = [f"TY  - {RISTYPE.get(c.get('type'), 'GEN')}"]
    for a in c.get("author", []):
        lines.append("AU  - " + (a["literal"] if "literal" in a else f"{a.get('family', '')}, {a.get('given', '')}"))
    lines.append("TI  - " + c.get("title", ""))
    if c.get("container-title"):
        lines.append(("T2  - " if c.get("type") != "article-journal" else "JO  - ") + c["container-title"])
    lines.append("PY  - " + year(c))
    for a, b in [("volume", "VL"), ("issue", "IS"), ("DOI", "DO"), ("URL", "UR"), ("publisher", "PB"),
                 ("publisher-place", "CY"), ("ISBN", "SN")]:
        if c.get(a):
            lines.append(f"{b}  - {c[a]}")
    if c.get("page"):
        p = str(c["page"]).split("-")
        lines.append("SP  - " + p[0])
        if len(p) > 1:
            lines.append("EP  - " + p[-1])
    lines.append("ID  - " + c["id"])
    lines.append("ER  - ")
    return "\n".join(lines) + "\n"


def main():
    keys = cited_keys()
    dois = load_verified()
    cache = json.loads(CACHE.read_text(encoding="utf8")) if CACHE.exists() else {}
    items, ieee_out = [], {}
    for n, k in enumerate(keys, 1):
        if k in MANUAL:
            c = dict(MANUAL[k], id=k)
            c["citation-key"] = k
        elif k in dois and dois[k]:
            c = clean(fetch(dois[k], cache), k)
        else:
            raise SystemExit(f"no DOI and no manual entry for {k}")
        items.append(c)
        ieee_out[k] = {"n": n, "text": ieee(c)}
        print(f"[{n}] {ieee_out[k]['text']}")
    (OUT / "references.json").write_text(json.dumps(items, indent=1, ensure_ascii=False), encoding="utf8")
    (OUT / "references.bib").write_text("".join(to_bib(c) + "\n" for c in items), encoding="utf8")
    (OUT / "references.ris").write_text("".join(to_ris(c) + "\n" for c in items), encoding="utf8")
    (OUT / "ieee.json").write_text(json.dumps(ieee_out, indent=1, ensure_ascii=False), encoding="utf8")
    print(f"\n{len(items)} references -> refs/references.json, .bib, .ris, ieee.json")


if __name__ == "__main__":
    main()
