#!/usr/bin/env python3
"""Harvest works by named researchers/topics for the evidence pages (OpenAlex), plus S2 enrichment.
Writes data/raw/_ev_<key>.json."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, s2_batch, OA_KEY, OA_FIELDS, ROOT, oa_search

def author_id(name, hint):
    d = get_json("https://api.openalex.org/authors?" + urllib.parse.urlencode({"search": name, "per_page": 10, "api_key": OA_KEY}))
    for a in d["results"]:
        topics = " ".join(t.get("display_name", "") for t in (a.get("topics") or [])[:10]).lower()
        if hint in topics or hint in json.dumps(a.get("last_known_institutions") or []).lower():
            return a["id"].split("/")[-1], a["display_name"], a["works_count"]
    a = d["results"][0]; return a["id"].split("/")[-1], a["display_name"], a["works_count"]

def works_by(aid, extra=""):
    filt = f"authorships.author.id:{aid}" + (f",{extra}" if extra else "")
    d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": filt, "per_page": 100, "sort": "cited_by_count:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
    return [slim(w) for w in d["results"]]

def enrich(papers):
    dois = [p["doi"] for p in papers if p["doi"]]
    s2 = {}
    for i in range(0, len(dois), 100):
        s2.update(s2_batch(dois[i:i + 100]))
    for p in papers:
        if p["doi"]:
            p.update(s2.get(p["doi"].replace("https://doi.org/", "").lower(), {}))
    return papers

def save(key, papers, meta):
    seen = {}
    for p in papers:
        seen.setdefault(p["openalex"], p)
    papers = enrich(list(seen.values()))
    (ROOT / "data" / "raw" / f"_ev_{key}.json").write_text(json.dumps({"id": key, "meta": meta, "papers": papers}, indent=1, ensure_ascii=False))
    print(key, len(papers))

# Ronfeldt and clinical-preparation research
aid, nm, wc = author_id("Matthew Ronfeldt", "teacher")
print("author:", nm, aid, wc)
ron = works_by(aid)
_, clin = oa_search('("student teaching" OR "clinical preparation" OR "field placement" OR "cooperating teacher" OR "mentor teacher" OR "placement school") AND (effectiveness OR "observation ratings" OR "value-added" OR retention OR "teacher performance") AND (preservice OR "teacher candidates" OR "student teachers" OR "teacher preparation")', per_page=60)
save("clinical", ron + clin, {"ronfeldt_author": aid})

# MKT and student achievement line (Hill, Ball, and others)
aid, nm, wc = author_id("Heather C. Hill", "mathemat")
print("author:", nm, aid, wc)
hill = works_by(aid)
_, mktach = oa_search('("mathematical knowledge for teaching" OR "content knowledge for teaching" OR "pedagogical content knowledge") AND ("student achievement" OR "student learning" OR "instructional quality" OR "quality of instruction") AND (mathematics OR math)', per_page=60)
save("mkt", hill + mktach, {"hill_author": aid})

# MET extras: observation reliability / predictive validity
_, met2 = oa_search('("Measures of Effective Teaching" OR "MET project" OR "MET study") AND (observation OR reliability OR "student surveys" OR "value-added" OR "random assignment")', per_page=60)
save("met", met2, {})
