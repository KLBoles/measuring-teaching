#!/usr/bin/env python3
"""Harvest literature for each seed measure from OpenAlex and Semantic Scholar.

Keys are read from ~/.Renviron (OPENALEX_API_KEY, S2_API_KEY) and never printed.
Writes data/raw/<id>.json. Re-run with ids as arguments to refresh only those.

Usage: python3 scripts/harvest.py [id ...]
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = json.loads((ROOT / "data" / "seed.json").read_text())
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)


def read_keys():
    keys = {}
    for line in (Path.home() / ".Renviron").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            keys[k.strip()] = v.strip().strip("'\"")
    return keys.get("OPENALEX_API_KEY"), keys.get("S2_API_KEY")


OA_KEY, S2_KEY = read_keys()
OA_FIELDS = "id,doi,display_name,publication_year,cited_by_count,authorships,primary_location,abstract_inverted_index,type"


def get_json(url, headers=None, data=None, tries=6):
    for i in range(tries):
        req = urllib.request.Request(url, headers=headers or {}, data=data)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (i + 1))
                continue
            raise
    raise RuntimeError(f"gave up on {url.split('?')[0]}")


def abstract(inv):
    if not inv:
        return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def slim(w):
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {}).get("display_name")
    authors = [a["author"]["display_name"] for a in w.get("authorships", [])]
    return {
        "openalex": w["id"],
        "doi": w.get("doi"),
        "title": w.get("display_name"),
        "year": w.get("publication_year"),
        "cited_by": w.get("cited_by_count"),
        "authors": authors,
        "venue": src,
        "type": w.get("type"),
        "abstract": abstract(w.get("abstract_inverted_index"))[:2500],
    }


def oa_search(expr, sort="cited_by_count:desc", per_page=25, extra_filter=""):
    filt = f"title_and_abstract.search:{expr}"
    if extra_filter:
        filt += "," + extra_filter
    params = {"filter": filt, "per_page": per_page, "sort": sort, "select": OA_FIELDS, "api_key": OA_KEY}
    d = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(params))
    return d["meta"]["count"], [slim(w) for w in d["results"]]


def s2_batch(dois):
    """Look up TLDRs and influential-citation counts for DOIs (one call)."""
    ids = [f"DOI:{d.replace('https://doi.org/', '')}" for d in dois if d]
    if not ids:
        return {}
    url = "https://api.semanticscholar.org/graph/v1/paper/batch?fields=externalIds,tldr,influentialCitationCount,citationCount,openAccessPdf,url"
    time.sleep(1.1)
    out = get_json(url, headers={"x-api-key": S2_KEY, "Content-Type": "application/json"},
                   data=json.dumps({"ids": ids}).encode())
    res = {}
    for p in out:
        if not p:
            continue
        doi = (p.get("externalIds") or {}).get("DOI")
        if doi:
            res[doi.lower()] = {
                "s2_url": p.get("url"),
                "tldr": (p.get("tldr") or {}).get("text"),
                "influential": p.get("influentialCitationCount"),
                "oa_pdf": (p.get("openAccessPdf") or {}).get("url") or None,
            }
    return res


def harvest(m):
    pre, mathc = SEED["preservice_clause"], SEED["math_clause"]
    q = f"({m['q']})"
    n_all, top = oa_search(q)
    n_pre, top_pre = oa_search(f"{q} AND {pre}")
    n_pre_math, _ = oa_search(f"{q} AND {pre} AND {mathc}", per_page=1)
    _, recent_pre = oa_search(f"{q} AND {pre}", extra_filter="from_publication_date:2020-01-01", per_page=15)
    by_year = get_json("https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"filter": f"title_and_abstract.search:{q}", "group_by": "publication_year", "api_key": OA_KEY}))
    papers = {}
    for group, lst in (("top", top), ("top_preservice", top_pre), ("recent_preservice", recent_pre)):
        for p in lst:
            papers.setdefault(p["openalex"], dict(p, groups=[]))["groups"].append(group)
    s2 = s2_batch([p["doi"] for p in papers.values()])
    for p in papers.values():
        if p["doi"]:
            p.update(s2.get(p["doi"].replace("https://doi.org/", "").lower(), {}))
    return {
        "id": m["id"], "name": m["name"], "query": m["q"], "harvested": date.today().isoformat(),
        "counts": {"all": n_all, "preservice": n_pre, "preservice_math": n_pre_math},
        "by_year": {g["key"]: g["count"] for g in by_year.get("group_by", [])},
        "papers": list(papers.values()),
    }


def main():
    want = set(sys.argv[1:])
    for m in SEED["measures"]:
        if want and m["id"] not in want:
            continue
        try:
            r = harvest(m)
        except Exception as ex:  # keep going; report at end
            print(f"FAIL {m['id']}: {ex}")
            continue
        (RAW / f"{m['id']}.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
        c = r["counts"]
        print(f"{m['id']:14} all={c['all']:6} pre={c['preservice']:5} pre+math={c['preservice_math']:5} papers={len(r['papers'])}")


if __name__ == "__main__":
    main()
