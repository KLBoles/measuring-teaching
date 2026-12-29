#!/usr/bin/env python3
"""Harvest Jen Munson and colleagues' work on side-by-side coaching and in-the-moment coaching.
Writes data/raw/_sidebyside.json."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, oa_search, OA_KEY, OA_FIELDS, ROOT

MUNSON = "A5013685272"  # OpenAlex author id: Jen Munson (Northwestern)
papers = {}
d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
    {"filter": f"author.id:{MUNSON}", "per_page": 100, "sort": "publication_year:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
for w in d["results"]:
    p = slim(w); papers.setdefault(p["openalex"], {**p, "groups": []})["groups"].append("munson")
cnt, ps = oa_search('("side-by-side coaching" OR "side by side coaching" OR "in-the-moment coaching" OR "in the moment coaching")', per_page=50)
for p in ps:
    papers.setdefault(p["openalex"], {**p, "groups": []})["groups"].append("in_the_moment")
out = list(papers.values())
(ROOT / "data" / "raw" / "_sidebyside.json").write_text(json.dumps({"id": "sidebyside", "meta": {"groups": ["munson", "in_the_moment"]}, "papers": out}, indent=1, ensure_ascii=False))
print("saved", len(out))
