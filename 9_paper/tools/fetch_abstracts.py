"""Fetch abstracts for DOIs from Semantic Scholar, then PubMed when Semantic Scholar has none.

    python fetch_abstracts.py out.json key=doi key=doi ...
"""
import json, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "PulseBridge-reference-check (academic project)"}


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        b = r.read().decode("utf8")
        return b if raw else json.loads(b)


def s2(doi):
    try:
        d = get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{urllib.parse.quote(doi)}?fields=title,abstract,tldr,year,venue")
        return d.get("abstract") or ((d.get("tldr") or {}).get("text") and "TLDR: " + d["tldr"]["text"])
    except Exception as e:
        return None


def pubmed(doi):
    try:
        ids = get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&term={urllib.parse.quote(doi)}[doi]")["esearchresult"]["idlist"]
        if not ids:
            return None
        xml = get(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={ids[0]}&retmode=xml", raw=True)
        parts = re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", xml, re.S)
        return re.sub(r"<[^>]+>", "", " ".join(parts)) or None
    except Exception:
        return None


out = {}
pairs = json.load(open(sys.argv[2], encoding="utf-8-sig")) if sys.argv[2].endswith(".json") else dict(kv.split("=", 1) for kv in sys.argv[2:])
for k, doi in pairs.items():
    a = pubmed(doi)
    src = "pubmed"
    if not a:
        time.sleep(1.2); a = s2(doi); src = "semanticscholar"
    out[k] = {"doi": doi, "source": src if a else None, "abstract": a}
    print(f"### {k} ({src if a else 'NONE'})\n{(a or '')[:1400]}\n", flush=True)
    time.sleep(0.6)
json.dump(out, open(sys.argv[1], "w", encoding="utf8"), indent=1, ensure_ascii=False)
