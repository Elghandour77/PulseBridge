"""Print the verified abstracts of chosen references: python show_abstracts.py key1 key2 ..."""
import json, sys
from pathlib import Path

here = Path(__file__).parent
recs = {}
for f in ("verified.json", "verified2.json"):
    if (here / f).exists():
        for r in json.load(open(here / f, encoding="utf-8-sig")):
            if r.get("verified"):
                recs[r["key"]] = r
for k in sys.argv[1:]:
    r = recs.get(k)
    if not r:
        print(f"### {k}: not in the verified set\n"); continue
    a = r.get("abstract") or "(no abstract in OpenAlex)"
    print(f"### {k} | {r.get('year_found')} | {r.get('venue')}\n{r.get('found_title')}\n{a[:1500]}\n")
