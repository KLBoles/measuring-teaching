#!/usr/bin/env python3
"""Extend the 'Explaining and modeling content' domain: tutoring quality, contingent scaffolding,
and the quality of instructional explanations. Writes data/raw/_ext_explaining.json."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, oa_search, OA_KEY, OA_FIELDS, ROOT

PST = '("preservice teachers" OR "pre-service teachers" OR "preservice teacher" OR "student teachers" OR "teacher candidates" OR "prospective teachers" OR "novice tutors")'
GROUPS = {
    "tutoring_effects": ('(tutoring OR tutors) AND ("meta-analysis" OR randomized OR "high-dosage" OR "high dosage") AND (students OR achievement)', 40, ""),
    "tutor_moves": ('("tutoring dialogue" OR "tutoring dialogues" OR "tutor moves" OR "tutoring moves" OR "expert tutors" OR "tutor explanations" OR "tutoring behaviors" OR "tutoring quality" OR "quality of tutoring")', 40, ""),
    "pst_tutoring": (f'(tutoring OR tutor OR tutors) AND {PST}', 40, ""),
    "scaffolding": ('("contingent teaching" OR "contingent scaffolding" OR "contingency" OR "fading" OR "transfer of responsibility") AND (scaffolding) AND (teacher OR teachers OR tutor OR tutors)', 40, ""),
    "scaffolding_pst": (f'(scaffolding OR scaffold) AND {PST}', 40, ""),
    "explanation_quality": ('("instructional explanations" OR "instructional explanation" OR "quality of explanations" OR "explanation quality" OR "explaining skills" OR "teacher explanations")', 50, ""),
    "pst_as_tutors": ('(tutoring OR tutor OR tutors) AND ("teacher preparation" OR "teacher education" OR "field experience" OR "clinical experience") AND (preservice OR pre-service OR "teacher candidates" OR "student teachers")', 40, ""),
    "tutor_training_quality": ('("high-impact tutoring" OR "high-dosage tutoring" OR "tutor training" OR "training tutors" OR "tutor quality" OR "paraprofessional tutors" OR "volunteer tutors") AND (students OR achievement OR learning)', 40, ""),
    "tutor_discourse": ('(tutor OR tutors OR tutoring) AND ("talk moves" OR discourse OR "student reasoning" OR "eliciting" OR "feedback") AND (mathematics OR reading OR literacy)', 40, "from_publication_date:2015-01-01"),
    "pst_tutoring_practice": ('(tutoring OR tutored OR tutor) AND ("preservice teachers" OR "pre-service teachers" OR "teacher candidates" OR "prospective teachers") AND (questioning OR "student thinking" OR scaffolding OR explanations OR "one-on-one" OR "practice-based")', 40, ""),
    "explanation_pst": (f'("instructional explanations" OR "explaining" OR "explanation quality" OR "explanatory knowledge") AND {PST}', 40, ""),
}
SEMINAL = [
    "The role of tutoring in problem solving",
    "Scaffolding in Teacher–Student Interaction: A Decade of Research",
    "Why Instructional Explanations Often Do Not Work",
    "Promoting teacher scaffolding in small-group work",
    "The effects of scaffolding in the classroom: support contingency and student independent working time",
    "Motivational techniques of expert human tutors",
    "Tutor CoPilot",
    "Effective tutoring practices",
    "Measuring scaffolding in teacher–small-group interactions",
    "Learning from human tutoring",
    "The Impressive Effects of Tutoring on PreK-12 Learning",
    "Patterns of contingent teaching in teacher–student interaction",
    "Collaborative dialogue patterns in naturalistic one-to-one tutoring",
]
def norm(s): return "".join(c for c in (s or "").lower() if c.isalnum())
papers = {}
for g, (expr, n, extra) in GROUPS.items():
    cnt, ps = oa_search(expr, per_page=n, extra_filter=extra)
    print(f"{g:20} total={cnt:6} kept={len(ps)}", flush=True)
    for p in ps:
        papers.setdefault(p["openalex"], {**p, "groups": []})["groups"].append(g)
for t in SEMINAL:
    q = t.split(":")[0].replace("–", " ")
    d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"filter": f"title.search:{q}", "per_page": 10, "sort": "cited_by_count:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
    best = next((slim(w) for w in d["results"] if norm(slim(w)["title"]).startswith(norm(q)[:30])), None)
    print("OK " if best else "-- ", t[:60], "|", best and f"{best['year']} {', '.join(best['authors'][:3])}", flush=True)
    if best:
        papers.setdefault(best["openalex"], {**best, "groups": []})["groups"].append("seminal")
out = list(papers.values())
(ROOT / "data" / "raw" / "_ext_explaining.json").write_text(json.dumps({"id": "ext_explaining", "meta": {"groups": list(GROUPS)}, "papers": out}, indent=1, ensure_ascii=False))
print("saved", len(out))
