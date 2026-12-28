#!/usr/bin/env python3
"""Harvest literature per practice domain (data/domains.json) into data/raw/dom_<id>.json.
Groups: pst (with pre-service terms), pst_measure (+ measurement terms), outcomes (+ student outcome terms), recent (pst since 2019)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from harvest import oa_search, s2_batch, SEED, ROOT
from datetime import date
DOM = json.loads((ROOT / "data" / "domains.json").read_text())
pre, mathc = SEED["preservice_clause"], SEED["math_clause"]
meas = "(rubric OR instrument OR measure OR measuring OR \"observation protocol\" OR scale OR assessment OR coding OR scoring OR validity)"
outc = "(\"student achievement\" OR \"student learning\" OR \"student outcomes\" OR \"learning gains\" OR \"value-added\")"
want = set(sys.argv[1:])
for t in DOM["tracks"]:
    for d in t["domains"]:
        if want and d["id"] not in want:
            continue
        base = f"({d['q']})" + (f" AND {mathc}" if t["id"] == "math" else " AND (teacher OR teachers OR teaching)")
        papers, counts = {}, {}
        for g, q, extra, n in (("pst", f"{base} AND {pre}", "", 40),
                               ("pst_measure", f"{base} AND {pre} AND {meas}", "", 30),
                               ("outcomes", f"{base} AND {outc}", "", 30),
                               ("recent", f"{base} AND {pre}", "from_publication_date:2019-01-01", 25)):
            c, res = oa_search(q, per_page=n, extra_filter=extra)
            counts[g] = c
            for p in res:
                papers.setdefault(p["openalex"], dict(p, groups=[]))["groups"].append(g)
        dois = [p["doi"] for p in papers.values() if p["doi"]]
        s2 = {}
        for i in range(0, len(dois), 100):
            try:
                s2.update(s2_batch(dois[i:i + 100]))
            except Exception as ex:
                print('  S2 enrichment skipped:', ex)
        for p in papers.values():
            if p["doi"]:
                p.update(s2.get(p["doi"].replace("https://doi.org/", "").lower(), {}))
        (ROOT / "data" / "raw" / f"dom_{d['id']}.json").write_text(json.dumps(
            {"id": d["id"], "query": base, "harvested": date.today().isoformat(), "counts": counts, "papers": list(papers.values())}, indent=1, ensure_ascii=False))
        print(f"{d['id']:18} {counts} papers={len(papers)}")
