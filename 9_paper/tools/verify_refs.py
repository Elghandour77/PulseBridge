"""Verify candidate references against OpenAlex: real DOI, authors, venue, year, pages, abstract, free PDF link.

    python 9_paper/tools/verify_refs.py candidates.json out.json

candidates.json: [{"key": "paluch2022", "title": "...", "year": 2022, "author": "Paluch"}, ...]
A candidate is accepted only when the best OpenAlex match has a near-identical title, the same year (+-1) and the
named first author. Everything else is reported as NOT VERIFIED and must not be cited.
"""
import difflib, json, re, sys, time, urllib.parse, urllib.request

API = "https://api.openalex.org/works"
UA = {"User-Agent": "PulseBridge-reference-check (academic project)"}


def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.loads(r.read().decode("utf8"))
        except Exception as e:  # network hiccup: retry
            last = e
            time.sleep(2 + attempt * 2)
    raise last


def norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).split()


def abstract(inv):
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def check(c):
    q = urllib.parse.quote(c["title"][:250])
    res = get(f"{API}?search={q}&per-page=8")["results"]
    best, score = None, 0.0
    for w in res:
        s = difflib.SequenceMatcher(None, " ".join(norm(c["title"])), " ".join(norm(w.get("title")))).ratio()
        if s > score:
            best, score = w, s
    if not best:
        return {**c, "verified": False, "why": "no result"}
    authors = [a["author"]["display_name"] for a in best.get("authorships", [])]
    first_ok = any(c["author"].lower() in a.lower() for a in authors[:3]) if c.get("author") else True
    year_ok = abs((best.get("publication_year") or 0) - c["year"]) <= 1 if c.get("year") else True
    ok = score >= 0.88 and first_ok and year_ok
    src = (best.get("primary_location") or {}).get("source") or {}
    bib = best.get("biblio") or {}
    oa = best.get("best_oa_location") or {}
    return {**c, "verified": ok, "match": round(score, 3), "found_title": best.get("title"), "doi": (best.get("doi") or "").replace("https://doi.org/", ""),
            "authors": authors, "year_found": best.get("publication_year"), "venue": src.get("display_name"), "publisher": src.get("host_organization_name"),
            "volume": bib.get("volume"), "issue": bib.get("issue"), "first_page": bib.get("first_page"), "last_page": bib.get("last_page"),
            "type": best.get("type"), "cited_by": best.get("cited_by_count"), "is_oa": (best.get("open_access") or {}).get("is_oa"),
            "pdf_url": oa.get("pdf_url"), "landing": oa.get("landing_page_url") or best.get("doi"), "openalex": best.get("id"),
            "abstract": abstract(best.get("abstract_inverted_index")),
            "why": "" if ok else f"title {score:.2f}, first author {'ok' if first_ok else 'NO'}, year {'ok' if year_ok else 'NO'}"}


def main():
    cands = json.load(open(sys.argv[1], encoding="utf-8-sig"))   # -sig: also reads files saved by Windows PowerShell
    out = []
    for c in cands:
        try:
            r = check(c)
        except Exception as e:
            r = {**c, "verified": False, "why": f"error {e}"}
        out.append(r)
        print(f"{'OK ' if r['verified'] else 'NO '} {c['key']:<22} {r.get('match', '')!s:<6} {(r.get('venue') or '')[:38]:<38} {r.get('doi', '')}  {r.get('why', '')}")
        time.sleep(1.5)
    json.dump(out, open(sys.argv[2], "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print(f"verified {sum(r['verified'] for r in out)} of {len(out)}")


if __name__ == "__main__":
    main()

