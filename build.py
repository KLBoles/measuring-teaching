#!/usr/bin/env python3
"""Build the static site in docs/ (served by GitHub Pages).

Inputs:
  data/site.json                 site text
  data/seed.json                 catalog measures + searches
  data/coded/<id>.json           catalog entries (tools, frameworks, evidence)
  data/domains.json              practice domains (math + general): definitions, frameworks, mapped tools
  data/domains/<id>.json         domain write-ups (overview, how measured, PST research, outcomes)
  data/evidence/<id>.json        evidence pages (MKT, MET, clinical preparation)
  data/anchor_team.json          TEAM rubric alignment
  data/raw/*.json                harvested OpenAlex/S2 records; every citation must resolve here

Usage: python3 build.py
"""
import json
import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
D = ROOT / "data"
OUT = ROOT / "docs"
SITE = json.loads((D / "site.json").read_text())
SEED = json.loads((D / "seed.json").read_text())
DOMS = json.loads((D / "domains.json").read_text())
ANCHOR = json.loads((D / "anchor_team.json").read_text())

CATEGORIES = [
    "Observation protocol",
    "Approximation of practice / performance task",
    "Noticing / video-based assessment",
    "Knowledge assessment",
    "Planning & task tool",
    "Practical measure / formative tool",
    "Practice framework",
    "Evidence base",
]
TQ = list(SITE["tq_layers"])
PBTE = list(SITE["pbte_uses"])
PST = ["Designed for PSTs", "Used or adapted with PSTs", "Little PST evidence found"]
TRACK_PAGE = {"math": "math.html", "gen": "general.html"}
TRACK_LABEL = {"math": "Mathematics", "gen": "General"}
EVIDENCE = ["clinical", "coaching", "steval", "gpk", "met", "mkt"]
EV_MATH = {"mkt"}
NOTEAM_TAG = '<span class="noteam-tag" title="None of the TEAM General Educator Rubric indicators addresses this domain">Not in TEAM</span>'
MATH_TAG = '<span class="evtag">Mathematics</span>'

DOM_BY_ID = {}
TOOL_DOMS = {}
for _t in DOMS["tracks"]:
    for _d in _t["domains"]:
        _d["track"] = _t["id"]
        DOM_BY_ID[_d["id"]] = _d
        for _tool in _d["tools"]:
            TOOL_DOMS.setdefault(_tool, []).append(_d["id"])
IND_BY_NAME = {c["name"]: c["id"] for dom in ANCHOR["domains"] for c in dom["components"]}
IND_DOMS = {}
for _d in DOM_BY_ID.values():
    for _name in _d["frameworks"].get("TEAM", []):
        assert _name in IND_BY_NAME, f"domains.json: unknown TEAM indicator {_name}"
        IND_DOMS.setdefault(IND_BY_NAME[_name], []).append(_d["id"])
ANCHOR_BY_MEASURE = {}
for _dom in ANCHOR["domains"]:
    for _c in _dom["components"]:
        for _i in _c["generic"] + _c["math"]:
            ANCHOR_BY_MEASURE.setdefault(_i, []).append((_c["id"], _c["name"]))


def e(s):
    return escape(str(s), quote=True)


def tag(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------- data loading ----------

def load_pool():
    pool = {}
    for rf in (D / "raw").glob("*.json"):
        for p in json.loads(rf.read_text())["papers"]:
            pool.setdefault(p["openalex"], p)
    return pool


POOL = load_pool()
# cache-busting stamp so browsers fetch new CSS/JS as soon as a page changes
import hashlib
ASSET_V = hashlib.md5(b"".join((ROOT / "assets" / f).read_bytes() for f in ("style.css", "filter.js"))).hexdigest()[:8]
EV_TITLES = {p.stem: json.loads(p.read_text())["title"] for p in (D / "evidence").glob("*.json")}
DOMS_TRACK_NAME = {t["id"]: t["name"] for t in json.loads((D / "domains.json").read_text())["tracks"]}
# Broken DOI landing pages: send readers to a working link instead (data/link_overrides.json)
for _wid, _url in json.loads((D / "link_overrides.json").read_text()).items():
    if _wid.startswith("W"):
        assert "https://openalex.org/" + _wid in POOL, f"link_overrides: unknown id {_wid}"
        POOL["https://openalex.org/" + _wid]["doi"] = _url


def check_ids(obj, where):
    for w in set(re.findall(r"W\d{5,}", json.dumps(obj))):
        assert "https://openalex.org/" + w in POOL, f"{where}: {w} not in any raw file"


def load_measures():
    measures = []
    for s in SEED["measures"]:
        cf, rf = D / "coded" / f"{s['id']}.json", D / "raw" / f"{s['id']}.json"
        if not cf.exists():
            print(f"skip {s['id']}: not coded yet")
            continue
        m = json.loads(cf.read_text())
        check_ids({k: m.get(k) for k in ("key_papers", "pst_papers", "extended", "preservice_notes", "evidence_notes", "considerations")}, s["id"])
        for f, vocab in (("tq_layer", TQ), ("pbte_uses", PBTE)):
            bad = set(m.get(f, [])) - set(vocab)
            assert not bad, f"{s['id']}: bad {f} {bad}"
        assert m["category"] in CATEGORIES, f"{s['id']}: bad category {m['category']}"
        m["_raw"], m["_query"] = json.loads(rf.read_text()), s["q"]
        measures.append(m)
    order = {c: i for i, c in enumerate(CATEGORIES)}
    measures.sort(key=lambda m: (order[m["category"]], m["subject"] == "Mathematics", m["name"].lower()))
    return measures


def load_json_dir(sub, ids):
    out = {}
    for i in ids:
        f = D / sub / f"{i}.json"
        if f.exists():
            obj = json.loads(f.read_text())
            check_ids(obj, f"{sub}/{i}")
            out[i] = obj
        else:
            print(f"note: {sub}/{i}.json not written yet")
    return out


# ---------- shared rendering ----------

NAV = [("index.html", "Home"), ("program.html", "Program design"), ("general.html", "Practice domains"), ("math.html", "Mathematics"),
       ("evidence.html", "Evidence"), ("catalog.html", "Tool catalog"), ("anchor.html", "TEAM alignment"), ("methods.html", "Methods")]


LEGEND_ITEMS = {
    "math-dom": ("lg-math", "Orange: mathematics-specific domain"),
    "gen-dom": ("lg-gen", "Grey: content-general domain"),
    "math-tool": ("lg-math", "Orange: mathematics-specific tool"),
    "gen-tool": ("lg-gen", "Grey: content-general or STEM-wide tool"),
    "align": ("lg-align", "Purple shading: evaluation rubrics (TEAM, FFT), mapped afterward for alignment only"),
}


def legend(*keys):
    return ('<p class="legend"><b class="lg-title">Key:</b> ' + "".join(
        f'<span class="lg-item"><span class="lg-sw {LEGEND_ITEMS[k][0]}"></span>{e(LEGEND_ITEMS[k][1])}</span>' for k in keys) + "</p>")


def page(title, body, depth=0, active=""):
    up = "../" * depth
    links = "".join(f'<a href="{up}{h}"{" class=on" if h == active else ""}>{t}</a>' for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><link rel="stylesheet" href="{up}assets/style.css?v={ASSET_V}"></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="{up}index.html">{e(SITE['short'])}</a><nav>{links}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="site-footer wrap">Literature harvested from <a href="https://openalex.org">OpenAlex</a> and <a href="https://www.semanticscholar.org">Semantic Scholar</a>. Summaries were drafted with AI assistance from harvested abstracts; check primary sources before relying on any claim. · <a href="{up}lenses.html">Teacher-quality and PBTE lenses</a></footer>
<script src="{up}assets/filter.js?v={ASSET_V}"></script></body></html>"""


def cite(p, why=""):
    authors = p.get("authors") or []
    a = ", ".join(authors[:3]) + (" et al." if len(authors) > 3 else "")
    url = p.get("doi") or p["openalex"]
    bits = [f'<span class="au">{e(a)}</span> ({e(p.get("year") or "n.d.")}). <a href="{e(url)}" target="_blank" rel="noopener">{e(p["title"])}</a>']
    if p.get("venue"):
        bits.append(f'. <i>{e(p["venue"])}</i>')
    meta = [f'{p.get("cited_by", 0)} citations (OpenAlex)']
    if p.get("influential"):
        meta.append(f'{p["influential"]} influential (S2)')
    links = [f'<a href="{e(p["openalex"])}" target="_blank" rel="noopener">OpenAlex</a>']
    if p.get("s2_url"):
        links.append(f'<a href="{e(p["s2_url"])}" target="_blank" rel="noopener">Semantic Scholar</a>')
    if p.get("oa_pdf"):
        links.append(f'<a href="{e(p["oa_pdf"])}" target="_blank" rel="noopener">Open PDF</a>')
    out = f'<li><div class="ref">{"".join(bits)}</div>'
    if why:
        out += f'<div class="why">{e(why)}</div>'
    if p.get("tldr"):
        out += f'<div class="tldr"><b>TLDR (S2):</b> {e(p["tldr"])}</div>'
    out += f'<div class="pmeta">{" · ".join(meta)} · {" · ".join(links)}</div></li>'
    return out


def refs(items):
    return '<ol class="refs">' + "".join(cite(POOL[r["openalex"]], r.get("why", "")) for r in items) + "</ol>" if items else ""


def icite_one(wid):
    p = POOL["https://openalex.org/" + wid]
    a = p.get("authors") or ["Anon."]
    def sur(n):
        # organizational authors (e.g. "Bill & Melinda Gates Foundation") keep their full name
        if re.search(r"Foundation|Institute|Center|Centre|Council|Association|Project|Department|Laboratory|University", n):
            return n.replace("Bill & Melinda ", "")
        return n.split()[-1]
    who = sur(a[0]) + (" et al." if len(a) > 2 else f" & {sur(a[1])}" if len(a) == 2 else "")
    return f'<a class="icite" href="{e(p.get("doi") or p["openalex"])}" target="_blank" rel="noopener" title="{e(p["title"])}">{e(who)}, {e(p.get("year") or "n.d.")}</a>'


def inline_cites(text):
    return re.sub(r"(?<=[(;,\s])(W\d{5,})(?=[);,\s])", lambda mt: icite_one(mt.group(1)), e(text))


def para(t):
    """A paragraph; lines beginning '- ' become a bullet list."""
    out, items = [], []
    for line in [l.strip() for l in t.split("\n") if l.strip()]:
        if line.startswith("- "):
            items.append(f"<li>{linkify(inline_cites(line[2:]), 1)}</li>")
            continue
        if items:
            out.append(f'<ul class="plist">{"".join(items)}</ul>'); items = []
        out.append(f"<p>{linkify(inline_cites(line), 1)}</p>")
    if items:
        out.append(f'<ul class="plist">{"".join(items)}</ul>')
    return "".join(out)


def paras(items):
    return "".join(para(t) for t in items)


def lst(items):
    return "<ul>" + "".join(f"<li>{inline_cites(i)}</li>" for i in items) + "</ul>" if items else '<p class="muted">—</p>'


def is_math(m):
    return m["subject"] == "Mathematics"


def mchip(m, depth=0):
    href = f"{'../' * depth}measures/{m['id']}.html"
    return f'<a class="mchip {"mc-math" if is_math(m) else "mc-gen"}" href="{href}">{e(m.get("short") or m["name"])}</a>'


def dchip(did, depth=0):
    d = DOM_BY_ID[did]
    return f'<a class="dchip dc-{d["track"]}" href="{"../" * depth}domains/{did}.html">{e(d["name"])}</a>'


def badges(m):
    pst_cls = {"Designed for PSTs": "pst-yes", "Used or adapted with PSTs": "pst-some", "Little PST evidence found": "pst-no"}
    b = [f'<span class="badge cat">{e(m["category"])}</span>',
         f'<span class="badge subj {"subj-math" if is_math(m) else "subj-gen"}">{"Math-specific" if is_math(m) else e(m["subject"])}</span>']
    if m.get("kind") != "evidence":
        b.append(f'<span class="badge {pst_cls.get(m["preservice_status"], "")}">{e(m["preservice_status"])}</span>')
    return '<div class="badges">' + "".join(b) + "</div>"


def chips(name, legend, values, labels=None):
    labels = labels or {}
    return (f'<fieldset class="filter" data-group="{name}"><legend>{legend}</legend>'
            + "".join(f'<label class="chip"><input type="checkbox" value="{e(v)}"> {e(labels.get(v, v))}</label>' for v in values)
            + "</fieldset>")


def spark(by_year):
    ys = {int(k): v for k, v in by_year.items() if str(k).isdigit() and 1990 <= int(k) <= 2026}
    if not ys:
        return ""
    lo, hi, w = 1995, 2026, 4
    mx = max(ys.values()) or 1
    bars = "".join(
        f'<rect x="{(y - lo) * (w + 1)}" y="{40 - 40 * ys.get(y, 0) / mx:.1f}" width="{w}" height="{40 * ys.get(y, 0) / mx:.1f}"><title>{y}: {ys.get(y, 0)}</title></rect>'
        for y in range(lo, hi + 1))
    return (f'<figure class="spark"><svg viewBox="0 0 {(hi - lo + 1) * (w + 1)} 40" preserveAspectRatio="none" role="img" '
            f'aria-label="Publications per year">{bars}</svg><figcaption><span>{lo}</span><span>{hi}</span></figcaption><div class="spark-cap">Papers per year (OpenAlex; tallest bar = {mx})</div></figure>')


def verify_box(items):
    return ('<div class="notes"><h2>To verify</h2>' + lst(items) + "</div>") if items else ""


# ---------- pages ----------

def build_home(ms, writeups, evid):
    def track_panel(t):
        cards = "".join(
            f'<a class="dcard dcard-{t["id"]}{" dcard-noteam" if not d["frameworks"].get("TEAM") else ""}" href="domains/{d["id"]}.html">{NOTEAM_TAG if not d["frameworks"].get("TEAM") else ""}<h3>{e(d["name"])}</h3><p>{e(d["def"])}</p>'
            f'<p class="stats"><span>{len(d["tools"])} tools</span>{"<span>write-up pending</span>" if d["id"] not in writeups else ""}</p></a>'
            for d in t["domains"])
        sub = ('<p class="track-sub">Subject-specific domains for preparing mathematics teachers. Several sharpen a general domain above for mathematics.</p>'
               if t["id"] == "math" else "")
        return (f'<section class="track track-{t["id"]}"><h2><span class="sw sw-{t["id"]}"></span><a href="{TRACK_PAGE[t["id"]]}">{e(t["name"])}</a></h2>{sub}'
                f'<div class="dgrid">{cards}</div></section>')
    ev = "".join(f'<a class="dcard dcard-ev" href="evidence/{i}.html">{MATH_TAG if i in EV_MATH else ""}<h3>{e(evid[i]["title"])}</h3><p>{e(evid[i]["lede"])}</p></a>' for i in EVIDENCE if i in evid)
    body = f"""<section class="hero"><h1>{e(SITE['title'])}</h1><p class="lede">{e(SITE['home_lede'])}</p>
{''.join(f'<p>{e(p)}</p>' for p in SITE['home_intro'])}</section>
<section class="track"><div class="dgrid"><a class="dcard dcard-prog" href="program.html" style="grid-column:1/-1"><h3>Start here: designing a top-quality pre-service program</h3><p>Design principles, a way to assess candidates across the program, and the main parts of a program (curriculum, knowledge, approximations of practice, coaching, placements, assessment, knowing students, new technology), each with what research suggests, design moves, measures and open questions.</p></a></div></section>
{''.join(track_panel(t) for t in DOMS['tracks'])}
<section class="track"><h2><a href="evidence.html">Evidence on measuring teaching and preparing teachers</a></h2><div class="dgrid">{ev}</div></section>
<section class="track"><h2>Tools and alignment</h2><div class="dgrid">
<a class="dcard" href="catalog.html"><h3>Tool catalog ({len(ms)})</h3><p>Observation protocols, rubrics, assessments, approximations of practice and practical measures, each with its research, use with pre-service teachers and practical considerations.</p></a>
<a class="dcard" href="anchor.html"><h3>TEAM alignment</h3><p>How Tennessee's TEAM General Educator Rubric lines up with the practice domains and tools, with a worked example of what a TEAM observation of a mathematics pre-service teacher may miss.</p></a>
</div></section>"""
    (OUT / "index.html").write_text(page(SITE["title"], body, active="index.html"))


def build_track(t, by_id, writeups):
    tools = []
    for d in t["domains"]:
        for i in d["tools"]:
            if i in by_id and i not in tools:
                tools.append(i)
    tools.sort(key=lambda i: (is_math(by_id[i]) != (t["id"] == "math"), (by_id[i].get("short") or by_id[i]["name"]).lower()))
    head = "".join(f'<th><span><a href="domains/{d["id"]}.html">{e(d["name"])}</a></span></th>' for d in t["domains"])
    rows = []
    for i in tools:
        m = by_id[i]
        cells = "".join(f'<td class="{"on" if i in d["tools"] else ""}">{"●" if i in d["tools"] else ""}</td>' for d in t["domains"])
        rows.append(f'<tr class="{"r-math" if is_math(m) else "r-gen"}"><th class="mname">{mchip(m)}</th>{cells}</tr>')
    cards = "".join(
        f'<a class="dcard dcard-{t["id"]}{" dcard-noteam" if not d["frameworks"].get("TEAM") else ""}" href="domains/{d["id"]}.html">{NOTEAM_TAG if not d["frameworks"].get("TEAM") else ""}<h3>{e(d["name"])}</h3><p>{e(d["def"])}</p>'
        f'<p class="fw">{e(" · ".join(k for k in d["frameworks"] if k not in ("TEAM", "FFT")))}</p></a>' for d in t["domains"])
    other = [x for x in DOMS["tracks"] if x["id"] != t["id"]][0]
    body = f"""<h1><span class="sw sw-{t['id']}"></span>{e(t['name'])}</h1>
<p class="lede">{e(t['intro'])}</p>
<p class="note">See also: <a href="{TRACK_PAGE[other['id']]}">{e(other['name'])}</a> · <a href="methods.html#domains">How these domains were chosen</a></p>
<div class="dgrid">{cards}</div>
<h2>Tools × domains</h2>{legend("math-tool", "gen-tool")}
<p class="note">Rows are tools in the catalog; a dot means the tool gives evidence on the domain.</p>
<div class="xwrap"><table class="xwalk x-{t['id']}"><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"""
    (OUT / TRACK_PAGE[t["id"]]).write_text(page(t["name"], body, active=TRACK_PAGE[t["id"]]))


def measured_table(items, by_id, how_label, depth=1):
    rows = []
    # catalog tools first, then instruments not in the catalog (stable within each group)
    for x in sorted(items, key=lambda x: not (x.get("tool") and x["tool"] in by_id)):
        if x.get("tool") and x["tool"] in by_id:
            m = by_id[x["tool"]]
            name, cls = mchip(m, depth), "r-math" if is_math(m) else "r-gen"
        else:
            name, cls = f'<span class="extool">{e(x.get("name", ""))}</span><div class="note">study instrument · no catalog page</div>', "r-other"
        srcs = ", ".join(icite_one(cid) for cid in x.get("cites", []))
        rows.append(f'<tr class="{cls}"><td class="tname">{name}</td><td>{inline_cites(x["how"])}</td><td class="srcs">{srcs}</td></tr>')
    note = ('<p class="note">Tools with a chip have a full entry in the <a href="' + "../" * depth + 'catalog.html">tool catalog</a>. '
            'Rows marked “study instrument” are rubrics, tests or coding schemes developed in particular studies; they have no catalog page, so follow the source links for details.</p>'
            if any(not (x.get("tool") and x["tool"] in by_id) for x in items) else "")
    return note + (f'<div class="xwrap"><table class="mtable"><thead><tr><th>Tool or approach</th><th>{e(how_label)}</th><th>Sources</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def build_domain(d, w, by_id):
    t = d["track"]
    fw = "".join(f'<dt>{e(k)}</dt><dd>{"; ".join(e(x) for x in v)}</dd>' for k, v in d["frameworks"].items() if k not in ("TEAM", "FFT"))
    team = "".join(f'<a class="tag tag-fft" href="../anchor.html#c{IND_BY_NAME[n]}">{e(n)}</a>' for n in d["frameworks"].get("TEAM", []))
    cov = ANCHOR.get("domain_coverage", {}).get(d["id"])
    cp_ids = d.get("generic_counterpart") or d.get("math_counterpart") or []
    cp = (f'<p class="counterpart">{"General counterpart" if t == "math" else "Mathematics counterpart"}: {" ".join(dchip(c, 1) for c in cp_ids)}</p>') if cp_ids else ""
    raw = json.loads((D / "raw" / f"dom_{d['id']}.json").read_text())
    c = raw["counts"]
    aside = f"""<aside class="lens-box"><h3>Where it appears in research frameworks</h3><dl class="fwlist">{fw or '<dd class="muted">—</dd>'}</dl>
<h3>Danielson FFT (alignment)</h3><p class="note">{"; ".join(e(x) for x in d["frameworks"].get("FFT", [])) or "—"}</p>
<h3>TEAM indicators</h3><div class="tags">{team or '<span class="muted">—</span>'}</div>
{f'<p class="cov"><b>TEAM coverage: {e(cov[0])}.</b> {e(cov[1])}</p>' if cov else ''}
<h3>Literature found (OpenAlex)</h3><p class="note">{c['pst']} papers with pre-service terms; {c['pst_measure']} of these also use measurement terms; {c['outcomes']} with student-outcome terms.</p></aside>"""
    if w:
        measured = measured_table(w.get("measured", []), by_id, "How it captures this domain")
        pst = "".join(f'<h3 id="{re.sub(r"[^a-z0-9]+", "-", s["heading"].lower()).strip("-")}">{e(s["heading"])}</h3>{paras(s["paragraphs"])}' for s in w.get("pst_research", []))
        main = f"""{paras(w.get('overview', []))}</div>{aside}</div>
<h2>How it has been measured</h2>{measured}
<h2>Research with pre-service teachers</h2>{pst}
<h2>Links to student learning and later practice</h2>{paras(w.get('outcomes', []))}
<h2>Key papers</h2>{refs(w.get('key_papers', []))}
{verify_box(w.get('verify', []))}"""
    else:
        tools = " ".join(mchip(by_id[i], 1) for i in d["tools"] if i in by_id)
        main = f"""<p class="muted">The research write-up for this domain is being prepared.</p><p>Tools mapped to this domain: {tools}</p></div>{aside}</div>"""
    body = f"""<p class="crumbs"><a href="../{TRACK_PAGE[t]}">{e(DOMS_TRACK_NAME[t])}</a></p>
<header class="m-head"><div class="badges"><span class="badge {'subj-math' if t == 'math' else 'subj-gen'}">{'Mathematics domain' if t == 'math' else 'General domain'}</span>{NOTEAM_TAG if not d["frameworks"].get("TEAM") else ""}</div><h1>{e(d['name'])}</h1></header>
<p class="lede">{e(d['def'])}</p>{cp}
<div class="two"><div>{main}
<p class="note">Search used: <code>{e(raw['query'])}</code> · harvested {e(raw['harvested'])}</p>"""
    (OUT / "domains" / f"{d['id']}.html").write_text(page(d["name"], body, depth=1, active=TRACK_PAGE[t]))


def build_evidence(evid, by_id):
    cards = "".join(f'<a class="dcard dcard-ev" href="evidence/{i}.html">{MATH_TAG if i in EV_MATH else ""}<h3>{e(evid[i]["title"])}</h3><p>{e(evid[i]["lede"])}</p></a>' for i in EVIDENCE if i in evid)
    body = f"""<h1>Evidence</h1><p class="lede">{e(SITE['evidence_intro'])}</p><div class="dgrid">{cards}</div>"""
    (OUT / "evidence.html").write_text(page("Evidence", body, active="evidence.html"))
    for i in EVIDENCE:
        if i not in evid:
            continue
        v = evid[i]
        secs = "".join(f'<h2>{e(s["heading"])}</h2>{paras(s["paragraphs"])}' for s in v["sections"])
        tool_link = (f'<p class="counterpart">Catalog entry: {mchip(by_id[i], 1)}</p>' if i in by_id and i != "met" else "")
        body = f"""<p class="crumbs"><a href="../evidence.html">Evidence</a></p><h1>{e(v['title'])}</h1><p class="lede">{e(v['lede'])}</p>{tool_link}{('<p class="counterpart">' + linkify(inline_cites(v['related']), 1) + '</p>') if v.get('related') else ''}
{secs}{('<h2>Measures at a glance</h2>' + measured_table(v['measured'], by_id, 'What it measures and how')) if v.get('measured') else ''}<div class="implications"><h2>What this means for pre-service teacher education</h2>{lst(v.get('implications', []))}</div>
<h2>Key papers</h2>{refs(v.get('key_papers', []))}{verify_box(v.get('verify', []))}"""
        (OUT / "evidence" / f"{i}.html").write_text(page(v["title"], body, depth=1, active="evidence.html"))


def build_catalog(ms):
    cards = []
    for m in ms:
        c = m["_raw"]["counts"]
        cards.append(f"""<a class="card" href="measures/{m['id']}.html" data-category="{tag(m['category'])}" data-subject="{tag(m['subject'])}"
 data-pst="{tag(m.get('preservice_status', ''))}" data-domain="{' '.join(TOOL_DOMS.get(m['id'], []))}"
 data-text="{e((m['name'] + ' ' + m.get('short', '') + ' ' + m['summary']).lower())}">
{badges(m)}<h3>{e(m['name'])}</h3><p class="sum">{e(m['summary'])}</p>
<p class="stats"><span>{c['all']} papers</span><span>{c['preservice']} with pre-service terms</span><span>{e(m.get('access', ''))}</span></p></a>""")
    cats = [c for c in CATEGORIES if any(m["category"] == c for m in ms)]
    mdom = [d["id"] for d in DOMS["tracks"][0]["domains"]]
    gdom = [d["id"] for d in DOMS["tracks"][1]["domains"]]
    names = {k: v["name"] for k, v in DOM_BY_ID.items()}
    body = f"""<h1>Tool catalog</h1><p class="lede">{e(SITE['lede'])}</p>
{''.join(f'<p>{e(p)}</p>' for p in SITE['intro'])}
<form class="filters" onsubmit="return false">
{chips('category', 'Type', [tag(c) for c in cats], {tag(c): c for c in cats})}
{chips('subject', 'Subject', [tag(s) for s in sorted({m['subject'] for m in ms}, key=lambda s: (s == 'Mathematics', s))], {tag(s): s for s in {m['subject'] for m in ms}})}
{chips('pst', 'Pre-service evidence', [tag(p) for p in PST], {tag(p): p for p in PST})}
{chips('domain', 'Practice domain', gdom, names)}
{chips('domain', 'Mathematics domain', mdom, names)}
<fieldset class="filter search"><legend>Search</legend><input type="search" id="q" placeholder="e.g. discourse, MQI, equity"></fieldset>
</form><p class="result-count" id="count"></p>
<div class="grid">{''.join(cards)}</div>"""
    (OUT / "catalog.html").write_text(page("Tool catalog", body, active="catalog.html"))


def build_measure(m, by_id, prev, nxt):
    c = m["_raw"]["counts"]
    facts = [("Type", m["category"]), ("Subject", m["subject"]), ("Grades", m.get("grades")), ("Developer", m.get("developer")),
             ("Format", m.get("format")), ("Access", " — ".join(x for x in (m.get("access"), m.get("access_note")) if x))]
    facts_html = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in facts if v)

    def taglist(items, href):
        return "".join(f'<a class="tag" href="../{href}#{tag(i)}">{e(i)}</a>' for i in items) or '<span class="muted">—</span>'

    doms = TOOL_DOMS.get(m["id"], [])
    dom_html = "".join(dchip(d, 1) for d in doms) or '<span class="muted">—</span>'
    comps = ANCHOR_BY_MEASURE.get(m["id"], [])
    team_html = ("<h3>TEAM indicators it informs</h3><div class=\"tags\">" + "".join(
        f'<a class="tag tag-fft" href="../anchor.html#c{ci}">{e(n)}</a>' for ci, n in comps) + "</div>") if comps and m["id"] != "team" else ""
    related = [by_id[r] for r in m.get("related", []) if r in by_id and r != m["id"]]
    rel_html = ", ".join(f'<a href="{r["id"]}.html">{e(r["name"])}</a>' for r in related)
    pst_status = "" if m.get("kind") == "evidence" else f'<p><b>{e(m["preservice_status"])}.</b></p>'
    pst_section = (f'<h2>Use with pre-service teachers</h2>{pst_status}<p>{inline_cites(m.get("preservice_notes", ""))}</p>'
                   if m.get("preservice_notes") and not m.get("extended") else "")
    ev_link = (f'<p class="counterpart">Evidence page: <a href="../evidence/{m["id"]}.html">{e(EV_TITLES[m["id"]])}</a></p>'
               if m["id"] in EV_TITLES else "")
    body = f"""<p class="crumbs"><a href="../catalog.html">Tool catalog</a> › {e(m['category'])}</p>
<header class="m-head">{badges(m)}<h1>{e(m['name'])}</h1></header>
<p class="lede">{e(m['summary'])}</p>{ev_link}
<div class="two">
<div><dl class="facts">{facts_html}</dl>
{('<h2>Dimensions</h2>' + lst(m['dimensions'])) if m.get('dimensions') else ''}
</div>
<aside class="lens-box"><h3>Practice domains</h3><div class="tags">{dom_html}</div>
{team_html}
<h3>Teacher-quality layer</h3><div class="tags">{taglist(m.get('tq_layer', []), 'lenses.html')}</div>
<h3>PBTE uses</h3><div class="tags">{taglist(m.get('pbte_uses', []), 'lenses.html')}</div>
{spark(m['_raw'].get('by_year', {}))}
<p class="note">{c['all']} papers match in OpenAlex; {c['preservice']} also use pre-service terms; {c['preservice_math']} pre-service + mathematics.</p></aside>
</div>
{pst_section}
{''.join(f'<h2>{e(x["heading"])}</h2>' + paras(x["paragraphs"]) for x in m.get("extended", []))}
<h2>Evidence and cautions</h2><p>{inline_cites(m.get('evidence_notes', ''))}</p>
<h2>Considerations for teacher educators</h2>{lst(m.get('considerations', []))}
<h2>Key papers</h2>{refs(m.get('key_papers', []))}
{('<h2>Papers involving pre-service teachers</h2>' + refs(m['pst_papers'])) if m.get('pst_papers') else ''}
{('<p><b>Related:</b> ' + rel_html + '</p>') if rel_html else ''}
{verify_box(m.get('verify', []))}
<p class="note">Search used: <code>{e(m['_query'])}</code> · harvested {e(m['_raw']['harvested'])}</p>
<nav class="pager"><span>{f'<a href="{prev["id"]}.html">← {e(prev["name"])}</a>' if prev else ''}</span><span>{f'<a href="{nxt["id"]}.html">{e(nxt["name"])} →</a>' if nxt else ''}</span></nav>"""
    (OUT / "measures" / f"{m['id']}.html").write_text(page(m["name"], body, depth=1))


def build_anchor(by_id):
    a = ANCHOR
    rows = []
    for dom in a["domains"]:
        rows.append(f'<tr class="cat-row"><th colspan="4">{e(dom["name"])}</th></tr>')
        for c in dom["components"]:
            doms = "".join(dchip(d) for d in IND_DOMS.get(c["id"], []))
            gen = " ".join(mchip(by_id[i]) for i in c["generic"] if i in by_id) or '<span class="muted">—</span>'
            mat = " ".join(mchip(by_id[i]) for i in c["math"] if i in by_id) or '<span class="muted">—</span>'
            rows.append(f'<tr id="c{e(c["id"])}"><td class="comp"><b>{e(c["name"])}</b><div class="gloss">{e(c["gloss"])}</div><div class="idoms">{doms}</div></td>'
                        f'<td class="gen-col">{gen}</td><td class="math-col">{mat}</td><td class="gap">{e(c["gap"])}</td></tr>')
    cov_rows = []
    for t in DOMS["tracks"]:
        cov_rows.append(f'<tr class="cat-row"><th colspan="3">{e(t["name"])}</th></tr>')
        for d in t["domains"]:
            lvl, note = a["domain_coverage"].get(d["id"], ["—", ""])
            inds = ", ".join(f'<a href="#c{IND_BY_NAME[n]}">{e(n)}</a>' for n in d["frameworks"].get("TEAM", [])) or "—"
            cov_rows.append(f'<tr><td>{dchip(d["id"])}</td><td><span class="lvl lvl-{tag(lvl)}">{e(lvl)}</span><div class="inds">{inds}</div></td><td>{e(note)}</td></tr>')
    body = f"""<h1>TEAM alignment</h1>
<p class="lede">{e(a['intro'])}</p>
<p><a href="measures/team.html">About TEAM as a measure</a> (research on Tennessee observation ratings, use with candidates) · <a href="measures/fft.html">Danielson's Framework for Teaching</a></p>
<h2>Coverage of the practice domains</h2><p>{e(a['coverage_intro'])}</p>
{legend("gen-dom", "math-dom")}<div class="xwrap"><table class="covtable"><thead><tr><th>Practice domain</th><th>TEAM coverage and indicators</th><th>What TEAM captures and misses</th></tr></thead><tbody>{''.join(cov_rows)}</tbody></table></div>
<h2>Indicator by indicator</h2>
{legend("gen-tool", "math-tool")}<div class="xwrap"><table class="fftmap"><thead><tr><th>Indicator</th><th><span class="sw sw-gen"></span>Content-general tools that address it</th><th><span class="sw sw-math"></span>Mathematics-specific tools that add depth</th><th>What a TEAM observation of a math PST may miss</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="note">{e(a['source_note'])} Coverage levels are this site's judgment.</p>"""
    (OUT / "anchor.html").write_text(page("TEAM alignment", body, active="anchor.html"))


def build_lenses(ms):
    def section(title, intro, defs, field):
        out = [f"<h2>{e(title)}</h2><p>{e(intro)}</p>"]
        for k, v in defs.items():
            hits = [m for m in ms if k in m.get(field, [])]
            links = " ".join(mchip(m) for m in hits)
            out.append(f'<div class="layer" id="{tag(k)}"><h3>{e(k)} <span class="count">({len(hits)})</span></h3><p>{e(v)}</p><p class="mlist">{links or "—"}</p></div>')
        return "".join(out)
    body = f"""<h1>Teacher-quality and PBTE lenses</h1>
{section('Teacher quality: what layer of teaching is measured?', SITE['tq_intro'], SITE['tq_layers'], 'tq_layer')}
{section('Practice-based teacher education: how can a measure be used?', SITE['pbte_intro'], SITE['pbte_uses'], 'pbte_uses')}"""
    (OUT / "lenses.html").write_text(page("Lenses", body))


def linkify(html, depth=0):
    """[[path|label]] in already-escaped text becomes a link to a site page."""
    pre = "../" * depth
    return re.sub(r"\[\[([^|\]]+)\|([^\]]+)\]\]", lambda mt: f'<a href="{pre}{mt.group(1)}">{mt.group(2)}</a>', html)


def rich(t):
    return linkify(inline_cites(t))


def build_program(by_id):
    f = D / "program.json"
    if not f.exists():
        print("note: program.json not written yet")
        return
    P = json.loads(f.read_text())
    tools = lambda ids: " ".join(mchip(by_id[i]) for i in ids if i in by_id)
    princ = "".join(f'<div class="princ"><h3>{e(p["head"])}</h3><p>{rich(p["text"])}</p></div>' for p in P["principles"])
    prow = "".join(f'<tr><th>{e(r["stage"])}</th><td>{rich(r["learning"])}</td><td>{rich(r["measure"])}</td><td class="tchips">{tools(r.get("tools", []))}</td><td>{rich(r["use"])}</td></tr>'
                   for r in P["pathway"]["rows"])
    toc = "".join(f'<li><a href="#{c["id"]}">{e(c["heading"])}</a></li>' for c in P["components"])
    comps = []
    for c in P["components"]:
        ul = lambda items: "<ul>" + "".join(f"<li>{rich(x)}</li>" for x in items) + "</ul>" if items else ""
        pages = " · ".join(f'<a href="{e(p["href"])}">{e(p["label"])}</a>' for p in c.get("pages", []))
        comps.append(f"""<section class="comp" id="{c['id']}"><h2>{e(c['heading'])}</h2><p class="comp-sum">{rich(c['summary'])}</p>
<div class="comp-grid"><div><h3>What the research suggests</h3>{ul(c['research'])}</div><div><h3>Design moves</h3>{ul(c['design'])}</div></div>
{f'<p class="comp-tools"><b>Measures to use:</b> {tools(c["tools"])}</p>' if c.get("tools") else ''}
{f'<div class="comp-open"><h3>Open questions</h3>{ul(c["open"])}</div>' if c.get("open") else ''}
{f'<p class="comp-more">Go deeper: {pages}</p>' if pages else ''}</section>""")
    body = f"""<h1>{e(P['title'])}</h1><p class="lede">{rich(P['lede'])}</p>{''.join(f'<p>{rich(x)}</p>' for x in P.get('intro', []))}
<nav class="toc"><h3>On this page</h3><ol><li><a href="#principles">Design principles</a></li><li><a href="#pathway">Assessing candidates across the program</a></li>{toc}<li><a href="#limits">Where the research runs out</a></li></ol></nav>
<h2 id="principles">Design principles</h2><div class="princ-grid">{princ}</div>
<h2 id="pathway">Assessing candidates across the program</h2><p>{rich(P['pathway']['intro'])}</p>
<div class="xwrap"><table class="pathway"><thead><tr><th>Stage</th><th>What candidates are learning</th><th>What to look at</th><th>Tools</th><th>How to use it</th></tr></thead><tbody>{prow}</tbody></table></div>
{''.join(comps)}
<h2 id="limits">Where the research runs out</h2><p>{rich(P['limits_intro'])}</p><ul>{''.join(f'<li>{rich(x)}</li>' for x in P['limits'])}</ul>
{verify_box(P.get('verify', []))}"""
    check_ids(P, "program")
    (OUT / "program.html").write_text(page(P["title"], body, active="program.html"))


def build_crosswalk(by_id):
    """Domain-by-framework table, plus every framework category and the domains it feeds (unmapped ones flagged)."""
    order = [("BASIC", "basicdims"), ("CLASS", "class"), ("HLP", "hlp"), ("NCTM", "nctm"), ("TRU", "tru"), ("MQI", "mqi")]
    align = ["TEAM", "FFT"]
    alists = DOMS.get("alignment", {}).get("lists", {})
    norm = lambda x: re.sub(r"\s*\(.*\)$", "", x).strip().lower()
    rows = []
    for t in DOMS["tracks"]:
        rows.append(f'<tr class="grp"><th colspan="{len(order) + len(align) + 1}">{e(t["name"])}</th></tr>')
        for d in t["domains"]:
            cells = "".join("<td>" + "<br>".join(e(c) for c in d["frameworks"].get(k, [])) + "</td>" for k, _ in order)
            cells += "".join('<td class="al">' + "<br>".join(e(c) for c in d["frameworks"].get(k, [])) + "</td>" for k in align)
            rows.append(f'<tr><th>{dchip(d["id"])}</th>{cells}</tr>')
    head = "".join(f"<th>{e(k)}</th>" for k, _ in order) + "".join(f'<th class="al">{e(k)}</th>' for k in align)
    supra = f'<tr class="supra"><th></th><th colspan="{len(order)}">Research frameworks the domains were derived from</th><th class="al" colspan="{len(align)}">Evaluation rubrics: alignment only</th></tr>'
    table1 = f'<div class="xwrap"><table class="fwalk"><thead>{supra}<tr><th>Domain</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    blocks = []
    for k, mid in order:
        cats = by_id[mid].get("dimensions") or [] if mid in by_id else []
        items = []
        for c in cats:
            hits = [d["id"] for t in DOMS["tracks"] for d in t["domains"] if any(norm(x) == norm(c) for x in d["frameworks"].get(k, []))]
            items.append(f'<li>{e(c)}: {" ".join(dchip(h) for h in hits) if hits else "<span class=\"unmapped\">not mapped to a domain</span>"}</li>')
        blocks.append(f'<div class="xw-fw"><h3>{e(DOMS["frameworks"][k] if isinstance(DOMS["frameworks"][k], str) else DOMS["frameworks"][k].get("name", k))}</h3><ul>{"".join(items)}</ul></div>')
    for k in align:
        items = []
        for c in alists.get(k, []):
            hits = [d["id"] for t in DOMS["tracks"] for d in t["domains"] if c in d["frameworks"].get(k, [])]
            items.append(f'<li>{e(c)}: {" ".join(dchip(h) for h in hits) if hits else "<span class=\"unmapped\">not mapped to a domain</span>"}</li>')
        blocks.append(f'<div class="xw-fw al"><h3>{e(DOMS["frameworks"][k])} <span class="altag">alignment</span></h3><ul>{"".join(items)}</ul></div>')
    return (f"<h3>Crosswalk: which framework categories feed each domain</h3>"
            f'<p class="note">The six research frameworks on the left were used to derive the domains. The shaded columns show two evaluation rubrics, Tennessee\'s TEAM and Danielson\'s Framework for Teaching (2022), mapped onto the domains afterward. The domains line up with them, and could largely be reached from them together with the research frameworks, but neither rubric was used as the backbone. FFT is shown by component name only.</p>{legend('gen-dom', 'math-dom', 'align')}{table1}'
            f'<h3>Every framework category, and the domains it feeds</h3><p class="note">Categories marked "not mapped" are not represented in any domain.</p>{legend('gen-dom', 'math-dom', 'align')}<div class="xw-grid">{"".join(blocks)}</div>')


def build_methods(ms):
    crosswalk = build_crosswalk({m['id']: m for m in ms})
    rows = "".join(f'<tr><td>{mchip(m)}</td><td><code>{e(m["_query"])}</code></td>'
                   f'<td class="n">{m["_raw"]["counts"]["all"]}</td><td class="n">{m["_raw"]["counts"]["preservice"]}</td><td class="n">{m["_raw"]["counts"]["preservice_math"]}</td></tr>' for m in ms)
    drows = []
    for d in DOM_BY_ID.values():
        r = json.loads((D / "raw" / f"dom_{d['id']}.json").read_text())
        c = r["counts"]
        drows.append(f'<tr><td>{dchip(d["id"])}</td><td><code>{e(r["query"])}</code></td><td class="n">{c["pst"]}</td><td class="n">{c["pst_measure"]}</td><td class="n">{c["outcomes"]}</td></tr>')
    excl = "".join(f"<li>{e(x['name'])}</li>" for x in SEED.get("excluded", []))
    body = f"""<h1>Methods</h1>
<h2 id="domains">How the practice domains were chosen</h2>
<p>The domains are a reasoned synthesis, not the output of a formal method such as a systematic review, an expert panel or a factor analysis. They were proposed while building this site by cross-walking the frameworks that recur most in research on teaching quality and teacher preparation, and grouping categories that overlap. Another careful reader could group them differently, and a program should adapt them to its own commitments.</p>
<ul>
<li><b>Three general domains come from the three basic dimensions of teaching quality</b> (classroom management, student support, cognitive activation), which line up closely with the three CLASS domains.</li>
<li><b>Five general domains group TeachingWorks' high-leverage practices</b> (2026 list): explaining; leading discussion; eliciting, assessment and feedback; planning; and learning about students and families.</li>
<li><b>A ninth general domain, reflecting, collaborating and growing professionally, was added later</b>, when the crosswalk showed that one high-leverage practice (analyzing instruction to improve it) and three FFT Domain 4 components (4a, 4d, 4e) were not represented anywhere. The fourth unmapped component, 4b Documenting Student Progress, fits better with formative assessment and is mapped there.</li>
<li><b>The mathematics domains follow NCTM's eight Mathematics Teaching Practices</b>, checked against the TRU dimensions and the MQI. Mathematical knowledge for teaching was added as a domain, and NCTM's three task-related practices were merged into one.</li>
<li><b>TEAM and Danielson's Framework for Teaching were mapped onto the domains afterward</b> (shaded in the crosswalk). The domains line up with both rubrics and could largely be reached from them in combination with the research frameworks; they simply were not used as the backbone.</li>
</ul>
<p>The domains mix two kinds of category. The first three general domains are qualities of a lesson that observers rate; the others are practices a teacher carries out. That is one reason some domains overlap, such as cognitive activation and leading discussion. Some areas are not yet represented as domains: teaching students with disabilities and inclusive practice, supporting multilingual learners' language development, and social-emotional learning.</p>
{crosswalk}
<p>For each domain, OpenAlex titles and abstracts were searched in four ways:</p>
<ul>
<li>with pre-service terms (40 most-cited)</li>
<li>with pre-service and measurement terms (30)</li>
<li>with student-outcome terms (30)</li>
<li>with pre-service terms since 2019 (25)</li>
</ul>
<p>Mathematics domains also required mathematics terms. Write-ups were drafted with AI assistance from these records and the catalog's records, and every citation resolves to a harvested record.</p>
<div class="xwrap"><table class="courses"><thead><tr><th>Domain</th><th>Search (title & abstract)</th><th>Pre-service</th><th>+ measurement</th><th>+ student outcomes</th></tr></thead><tbody>{''.join(drows)}</tbody></table></div>
<h2>Evidence pages</h2><p>The MKT page draws on Heather C. Hill's works (all, via OpenAlex author records) and a search for MKT/PCK and student achievement or instructional quality. The clinical-preparation page draws on Matthew Ronfeldt's works (via OpenAlex author records) and a search on student teaching, placements and cooperating teachers. The MET page draws on a search for the Measures of Effective Teaching project. The general pedagogical knowledge page draws on searches for general pedagogical (pedagogical-psychological) knowledge, alone and with pre-service and outcome terms, plus three foundational works looked up by title. The student-teaching evaluation page draws on searches for student-teaching ratings with predictive-validity, instrument-quality and rater-agreement terms. The coaching page draws on searches for coaching, mentoring and supervision of pre-service teachers, ways of coaching (such as bug-in-ear, video and coached rehearsal), cooperating teachers and supervisors, in-service coaching effects and mathematics coaching, plus four foundational works looked up by title.</p>
<h2>Tool catalog</h2>
<p>Each tool has a search expression. It was run against titles and abstracts in OpenAlex in four ways:</p>
<ul>
<li>alone (25 most-cited)</li>
<li>with pre-service terms (25)</li>
<li>with pre-service and mathematics terms (count only)</li>
<li>with pre-service terms since 2020 (15)</li>
</ul>
<p>Foundational works missed by keyword searches were looked up by exact title. Papers were looked up in Semantic Scholar by DOI to add TLDR summaries, influential-citation counts and open-access PDF links.</p>
<p class="note">Pre-service terms: <code>{e(SEED['preservice_clause'])}</code></p>
<h2>Excluded by design</h2><p>{e(SEED.get('excluded_reason', ''))}</p><ul>{excl}</ul>
<h2>Caveats</h2><ul class="caveats">{''.join(f'<li>{e(c)}</li>' for c in SITE['caveats'])}</ul>
<h2>Tool searches and counts</h2>
<div class="xwrap"><table class="courses"><thead><tr><th>Tool</th><th>OpenAlex search (title & abstract)</th><th>All</th><th>Pre-service</th><th>Pre-service + math</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    (OUT / "methods.html").write_text(page("Methods", body, active="methods.html"))


def main():
    ms = load_measures()
    by_id = {m["id"]: m for m in ms}
    for d in DOM_BY_ID.values():
        for i in d["tools"]:
            assert i in by_id, f"domains.json {d['id']}: unknown tool {i}"
    for dom in ANCHOR["domains"]:
        for c in dom["components"]:
            for i in c["generic"] + c["math"]:
                assert i in by_id, f"anchor: unknown measure {i}"
    writeups = load_json_dir("domains", list(DOM_BY_ID))
    for did, w in writeups.items():
        for x in w.get("measured", []):
            assert not x.get("tool") or x["tool"] in by_id, f"domains/{did}: unknown tool {x['tool']}"
    evid = load_json_dir("evidence", EVIDENCE)
    for vid, v in evid.items():
        for x in v.get("measured", []):
            assert not x.get("tool") or x["tool"] in by_id, f"evidence/{vid}: unknown tool {x['tool']}"
    if OUT.exists():
        shutil.rmtree(OUT)
    for sub in ("measures", "domains", "evidence"):
        (OUT / sub).mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    build_home(ms, writeups, evid)
    for t in DOMS["tracks"]:
        build_track(t, by_id, writeups)
    for d in DOM_BY_ID.values():
        build_domain(d, writeups.get(d["id"]), by_id)
    build_evidence(evid, by_id)
    build_catalog(ms)
    for i, m in enumerate(ms):
        build_measure(m, by_id, ms[i - 1] if i else None, ms[i + 1] if i + 1 < len(ms) else None)
    build_anchor(by_id)
    build_lenses(ms)
    build_methods(ms)
    build_program(by_id)
    (OUT / ".nojekyll").write_text("")
    print(f"built {len(ms)} tools, {len(DOM_BY_ID)} domains ({len(writeups)} written), {len(evid)} evidence pages")


if __name__ == "__main__":
    main()
