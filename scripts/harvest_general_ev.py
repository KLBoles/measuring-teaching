#!/usr/bin/env python3
"""Harvest for the general evidence pages: general pedagogical knowledge (gpk) and student-teaching evaluations (steval).
Writes data/raw/_ev_gpk.json and data/raw/_ev_steval.json, papers tagged by search group."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, oa_search, s2_batch, OA_KEY, OA_FIELDS, ROOT

def enrich(papers):
    dois = [p["doi"] for p in papers if p["doi"]]
    s2 = {}
    for i in range(0, len(dois), 100):
        try:
            s2.update(s2_batch(dois[i:i + 100]))
        except Exception as ex:
            print("S2 batch skipped:", ex, flush=True)
    for p in papers:
        if p["doi"]:
            p.update(s2.get(p["doi"].replace("https://doi.org/", "").lower(), {}))
    return papers

def norm(s): return "".join(c for c in (s or "").lower() if c.isalnum())

def run(key, groups, seminal):
    papers = {}
    for g, (expr, n, extra) in groups.items():
        cnt, ps = oa_search(expr, per_page=n, extra_filter=extra)
        print(f"{key}:{g:18} total={cnt:6} kept={len(ps)}", flush=True)
        for p in ps:
            papers.setdefault(p["openalex"], {**p, "groups": []})["groups"].append(g)
    for t in seminal:
        q = t.split(":")[0]
        d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
            {"filter": f"title.search:{q}", "per_page": 10, "sort": "cited_by_count:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
        best = next((slim(w) for w in d["results"] if norm(slim(w)["title"]).startswith(norm(q)[:35])), None)
        print("  OK " if best else "  -- ", t[:70], "|", best and f"{best['year']} {', '.join(best['authors'][:3])}", flush=True)
        if best:
            papers.setdefault(best["openalex"], {**best, "groups": []})["groups"].append("seminal")
    ps = enrich(list(papers.values()))
    (ROOT / "data" / "raw" / f"_ev_{key}.json").write_text(json.dumps({"id": key, "meta": {"groups": list(groups)}, "papers": ps}, indent=1, ensure_ascii=False))
    print(key, "saved", len(ps), flush=True)

GPK = '("general pedagogical knowledge" OR "pedagogical-psychological knowledge" OR "pedagogical/psychological knowledge" OR "pedagogical and psychological knowledge" OR "professional knowledge of teachers")'
PST = '(preservice OR "pre-service" OR "teacher candidates" OR "student teachers" OR "prospective teachers" OR "future teachers" OR "teacher education")'
run("gpk", {
    "core": (GPK, 50, ""),
    "preservice": (f"{GPK} AND {PST}", 40, ""),
    "outcomes": (f'{GPK} AND ("instructional quality" OR "teaching quality" OR "student achievement" OR "student learning" OR "classroom management" OR "teaching performance")', 40, ""),
    "recent": (f"{GPK} AND {PST}", 25, "from_publication_date:2019-01-01"),
}, ["General pedagogical knowledge of future middle school teachers",
    "Assessing teacher candidates' general pedagogical/psychological knowledge",
    "Professional competence of teachers: effects on instructional quality and student development"])

ST = '("student teaching" OR "student teacher" OR "student teachers" OR "clinical practice" OR practicum OR internship OR "field experience")'
run("steval", {
    "predictive": (f'{ST} AND (evaluation OR evaluations OR ratings OR rating) AND ("predictive validity" OR "later performance" OR "value-added" OR "first-year" OR "early-career" OR "early career" OR "teacher effectiveness")', 50, ""),
    "instruments": (f'{ST} AND ("evaluation instrument" OR "evaluation form" OR "observation instrument" OR "assessment instrument" OR rubric) AND (reliability OR validity OR leniency OR inflation OR "inter-rater")', 40, ""),
    "raters": (f'{ST} AND ("university supervisor" OR "cooperating teacher" OR "mentor teacher") AND (ratings OR evaluation OR assessment) AND (agreement OR bias OR leniency OR disagreement OR consistency)', 30, ""),
    "recent": (f'{ST} AND (evaluation OR ratings) AND (validity OR "predictive" OR "teacher effectiveness")', 25, "from_publication_date:2019-01-01"),
}, [])
