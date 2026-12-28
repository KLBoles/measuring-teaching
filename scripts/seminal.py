#!/usr/bin/env python3
"""Look up named foundational works by title in OpenAlex (so they are API records, not recalled citations).
Writes data/raw/_seminal.json. Matches are printed for human checking."""
import json, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import get_json, slim, s2_batch, OA_KEY, OA_FIELDS, ROOT
WORKS = [
 ("hlp", "The Work of Teaching and the Challenge for Teacher Education"),
 ("corepractices", "Teaching practice: A cross-professional perspective"),
 ("corepractices", "Core Practices and Pedagogies of Teacher Education: A Call for a Common Language and Collective Activity"),
 ("rehearsal", "Keeping It Complex: Using Rehearsals to Support Novice Teacher Learning of Ambitious Teaching"),
 ("taskanalysis", "Selecting and creating mathematical tasks: From research to practice"),
 ("taskanalysis", "Mathematical tasks as a framework for reflection: From research to practice"),
 ("fivepractices", "Orchestrating Productive Mathematical Discussions: Five Practices for Helping Teachers Move Beyond Show and Tell"),
 ("crmt", "Making culturally responsive mathematics teaching explicit: a lesson analysis tool"),
 ("practical", "Practical measures of classroom discourse"),
 ("practical", "Practical measures to improve the quality of small-group and whole-class discussion"),
 ("talkmoves", "Can Automated Feedback Improve Teachers' Uptake of Student Ideas"),
 ("talkmoves", "Measuring Conversational Uptake: A Case Study on Student-Teacher Interactions"),
 ("spt", "Uncovering the skills that preservice teachers bring to teacher education: The practice of eliciting a student's thinking"),
 ("noticing", "Professional Noticing of Children's Mathematical Thinking"),
 ("pid", "Beyond Dichotomies: Competence Viewed as a Continuum"),
 ("met", "Gathering Feedback for Teaching: Combining High-Quality Observations with Student Surveys and Achievement Gains"),
 ("mkt", "Content Knowledge for Teaching: What Makes It Special?"),
]
def norm(s): return "".join(c for c in (s or "").lower() if c.isalnum())
out = []
for target, title in WORKS:
    q = title.split(":")[0]
    d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"filter": f"title.search:{q}", "per_page": 10, "sort": "cited_by_count:desc", "select": OA_FIELDS, "api_key": OA_KEY}))
    hits = [slim(w) for w in d["results"]]
    best = next((h for h in hits if norm(h["title"]).startswith(norm(q)[:40])), None)
    if best:
        best["target"] = target
        out.append(best)
        print(f"OK  {target:13} {best['year']} {best['cited_by']:5} {', '.join(best['authors'][:3])} | {best['title'][:90]}")
    else:
        print(f"--  {target:13} not found: {title[:70]}")
s2 = s2_batch([p["doi"] for p in out])
for p in out:
    if p["doi"]:
        p.update(s2.get(p["doi"].replace("https://doi.org/", "").lower(), {}))
(ROOT / "data" / "raw" / "_seminal.json").write_text(json.dumps({"papers": out}, indent=1, ensure_ascii=False))
