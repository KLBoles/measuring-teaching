#!/usr/bin/env python3
"""Broad OpenAlex sweeps to surface instruments not in the seed list.
Writes data/discovery.json (titles/abstracts for review)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import oa_search, ROOT, SEED
pre, mathc = SEED["preservice_clause"], SEED["math_clause"]
SWEEPS = {
 "obs_protocol": f"(\"observation protocol\" OR \"observation instrument\" OR \"observation tool\" OR \"observation rubric\") AND {pre} AND {mathc}",
 "rubric": f"(rubric OR \"scoring guide\") AND (\"teaching practice\" OR \"instructional practice\" OR enactment) AND {pre} AND {mathc}",
 "practice_assessment": f"(\"assessment of teaching practice\" OR \"assessing teaching practice\" OR \"measure of teaching\" OR \"measuring teaching\") AND {pre}",
 "core_practice_measure": f"(\"high-leverage practices\" OR \"core practices\" OR \"ambitious teaching\" OR \"ambitious instruction\") AND (rubric OR measure OR assessment OR instrument OR scoring) AND {pre}",
 "discourse_measure": f"(discourse OR discussion OR questioning) AND (rubric OR \"coding scheme\" OR instrument OR measure) AND {pre} AND {mathc}",
 "video_feedback": f"(video OR coaching OR feedback) AND (rubric OR \"observation tool\" OR instrument) AND \"student teaching\" AND {mathc}",
}
out = {}
for k, q in SWEEPS.items():
    seen = {}
    for sort, extra in (("cited_by_count:desc", ""), ("relevance_score:desc", "from_publication_date:2018-01-01")):
        n, res = oa_search(q, sort=sort, per_page=50, extra_filter=extra)
        for p in res:
            seen.setdefault(p["openalex"], p)
    out[k] = {"query": q, "count": n, "papers": list(seen.values())}
    print(k, n, len(seen))
(ROOT / "data" / "discovery.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
