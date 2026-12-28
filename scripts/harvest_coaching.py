#!/usr/bin/env python3
"""Harvest research on coaching pre-service teachers and on how coaching is measured.
Writes data/raw/_ev_coaching.json with papers tagged by search group."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, oa_search, s2_batch, OA_KEY, OA_FIELDS, ROOT

def enrich(papers):
    """Add Semantic Scholar TLDRs; skipped quietly if S2 throttles."""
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

PST = '("student teachers" OR "student teaching" OR "preservice teachers" OR "pre-service teachers" OR "preservice teacher" OR "teacher candidates" OR "prospective teachers" OR "novice teachers")'
COACH = '(coaching OR coach OR mentoring OR "supervisory feedback" OR "post-observation conference")'
GROUPS = {
    "pst_coaching": (f"{COACH} AND {PST}", 60, ""),
    "pst_coaching_recent": (f"{COACH} AND {PST}", 30, "from_publication_date:2019-01-01"),
    "pst_coaching_measure": (f'{COACH} AND {PST} AND (rubric OR instrument OR "coding scheme" OR "observation protocol" OR scale OR "feedback quality" OR "quality of feedback" OR "conversation analysis" OR fidelity)', 40, ""),
    "pst_coaching_math": (f"{COACH} AND {PST} AND (mathematics OR math)", 40, ""),
    "modalities": ('("bug-in-ear" OR "bug in ear" OR "in-ear coaching" OR "real-time coaching" OR "in-the-moment coaching" OR "video coaching" OR "video-based coaching" OR "coached rehearsal" OR "coaching rehearsals" OR "remote coaching" OR "e-coaching")', 40, ""),
    "mentors": (f'("cooperating teacher" OR "cooperating teachers" OR "mentor teacher" OR "mentor teachers" OR "university supervisor" OR "university supervisors" OR "field instructor") AND (feedback OR coaching OR "mentoring practices" OR "educative mentoring" OR conference)', 50, ""),
    "inservice_effects": ('("instructional coaching" OR "teacher coaching" OR "coaching program") AND (meta-analysis OR "student achievement" OR randomized OR experiment)', 30, ""),
    "math_coaching": ('("mathematics coach" OR "mathematics coaches" OR "math coach" OR "math coaches" OR "content-focused coaching" OR "mathematics coaching")', 30, ""),
}
SEMINAL = [
    "The Effect of Teacher Coaching on Instruction and Achievement: A Meta-Analysis of the Causal Evidence",
    "Cooperating Teacher as Model and Coach",
    "Helping Novices Learn to Teach",
    "Content-Focused Coaching",
]

def norm(s): return "".join(c for c in (s or "").lower() if c.isalnum())

papers = {}
for g, (expr, n, extra) in GROUPS.items():
    cnt, ps = oa_search(expr, per_page=n, extra_filter=extra)
    print(f"{g:22} total={cnt:6} kept={len(ps)}", flush=True)
    for p in ps:
        papers.setdefault(p["openalex"], {**p, "groups": []})["groups"].append(g)
for t in SEMINAL:
    q = t.split(":")[0]
    d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"filter": f"title.search:{q}", "per_page": 10, "sort": "cited_by_count:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
    best = next((slim(w) for w in d["results"] if norm(slim(w)["title"]).startswith(norm(q)[:35])), None)
    print("OK " if best else "-- ", t[:70], "|", best and f"{best['year']} {', '.join(best['authors'][:3])}", flush=True)
    if best:
        papers.setdefault(best["openalex"], {**best, "groups": []})["groups"].append("seminal")
ps = enrich(list(papers.values()))
(ROOT / "data" / "raw" / "_ev_coaching.json").write_text(json.dumps({"id": "coaching", "meta": {"groups": list(GROUPS)}, "papers": ps}, indent=1, ensure_ascii=False))
print("saved", len(ps))
