#!/usr/bin/env python3
"""Turn 'study instrument' rows (tool: null) into catalog-tool rows.
Usage: python3 scripts/relink.py MAP.json   where MAP is {"relink":[{"name":..., "tool":..., "file": optional}], "rows": {...optional domain rows}}
If the file already has a row for that tool, the study row's cites are merged into it and the study row is dropped
(its text is appended only if it adds a new sentence)."""
import json, sys, glob
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = json.load(open(sys.argv[1]))
dom = json.loads((ROOT / "data/domains.json").read_text())
byid = {x["id"]: x for t in dom["tracks"] for x in t["domains"]}
files = sorted(glob.glob(str(ROOT / "data/domains/*.json")) + glob.glob(str(ROOT / "data/evidence/*.json")))
for item in spec.get("relink", []):
    targets = [str(ROOT / item["file"])] if item.get("file") else files
    for f in targets:
        w = json.loads(Path(f).read_text()); rows = w.get("measured", [])
        hit = [r for r in rows if not r.get("tool") and r.get("name") == item["name"]]
        if not hit:
            continue
        r = hit[0]; t = item["tool"]
        ex = next((x for x in rows if x.get("tool") == t), None)
        if ex:
            ex["cites"] = list(dict.fromkeys(ex["cites"] + [c.rsplit("/", 1)[-1] for c in r.get("cites", [])]))
            rows.remove(r); print("merged ", Path(f).name, item["name"][:50], "->", t, "(review text)")
        else:
            rows[rows.index(r)] = {"tool": t, "how": r["how"], "cites": r.get("cites", [])}; print("relinked", Path(f).name, item["name"][:50], "->", t)
        did = Path(f).stem
        if did in byid and t not in byid[did]["tools"]:
            byid[did]["tools"].append(t)
        Path(f).write_text(json.dumps(w, indent=2, ensure_ascii=False))
for did, rs in spec.get("rows", {}).items():
    f = ROOT / f"data/domains/{did}.json"; w = json.loads(f.read_text())
    have = {r.get("tool") for r in w["measured"]}
    for r in rs:
        r["cites"] = [c.rsplit("/", 1)[-1] for c in r.get("cites", [])]
        if not r["cites"] or r["tool"] in have:
            continue
        w["measured"].append(r); print("row     ", did, r["tool"])
        if r["tool"] not in byid[did]["tools"]:
            byid[did]["tools"].append(r["tool"])
    f.write_text(json.dumps(w, indent=2, ensure_ascii=False))
(ROOT / "data/domains.json").write_text(json.dumps(dom, indent=2, ensure_ascii=False))
