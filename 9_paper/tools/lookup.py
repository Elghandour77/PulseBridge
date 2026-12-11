"""Two helpers on OpenAlex.

    python lookup.py doi 10.1023/a:1010933404324 [more DOIs]      exact records by DOI (prints title, authors, venue, year)
    python lookup.py ieee "query one" "query two" ...              most-cited IEEE works for each query, with a short abstract
"""
import json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "PulseBridge-reference-check (academic project)"}
IEEE = "P4310319808"   # OpenAlex id of the publisher IEEE


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return json.loads(r.read().decode("utf8"))


def abstract(inv, n=60):
    if not inv:
        return ""
    words = [w for _, w in sorted((p, w) for w, ps in inv.items() for p in ps)]
    return " ".join(words[:n])


def show(w):
    a = [x["author"]["display_name"] for x in w.get("authorships", [])]
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
    print(f"- {w.get('publication_year')} | {w.get('title')}\n  {', '.join(a[:4])}{' et al.' if len(a) > 4 else ''} | {src} | doi {w.get('doi')} | cited {w.get('cited_by_count')}")


if sys.argv[1] == "doi":
    for d in sys.argv[2:]:
        try:
            show(get(f"https://api.openalex.org/works/doi:{urllib.parse.quote(d)}"))
        except Exception as e:
            print(f"- {d}: NOT FOUND ({e})")
else:
    for q in sys.argv[2:]:
        print(f"=== {q}")
        url = (f"https://api.openalex.org/works?filter=primary_location.source.host_organization:{IEEE},title_and_abstract.search:"
               f"{urllib.parse.quote(q)},publication_year:2015-2026&sort=cited_by_count:desc&per-page=6")
        for w in get(url)["results"]:
            show(w)
            print(f"  abstract: {abstract(w.get('abstract_inverted_index'))}")
