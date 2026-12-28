#!/usr/bin/env python3
"""Build the static site in site/ from data/seed.json, data/coded/*.json, data/raw/*.json and data/site.json.

Usage: python3 build.py
"""
import json
import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
D = ROOT / "data"
OUT = ROOT / "site"
SITE = json.loads((D / "site.json").read_text())
SEED = json.loads((D / "seed.json").read_text())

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
DOMAINS = [
    "Task selection & cognitive demand",
    "Eliciting & interpreting student thinking",
    "Orchestrating discussion & discourse",
    "Explanation & representation of content",
    "Mathematical precision & richness",
    "Equity & participation",
    "Classroom environment & management",
    "Relational & emotional support",
    "Formative assessment & feedback",
    "Planning",
    "Student sense-making & agency",
]
TQ = list(SITE["tq_layers"])
PBTE = list(SITE["pbte_uses"])
PST = ["Designed for PSTs", "Used or adapted with PSTs", "Little PST evidence found"]


def e(s):
    return escape(str(s), quote=True)


def tag(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def load():
    pool = {}
    for rf in (D / "raw").glob("*.json"):
        for p in json.loads(rf.read_text())["papers"]:
            pool.setdefault(p["openalex"], p)
    measures = []
    for s in SEED["measures"]:
        cf, rf = D / "coded" / f"{s['id']}.json", D / "raw" / f"{s['id']}.json"
        if not cf.exists():
            print(f"skip {s['id']}: not coded yet")
            continue
        m = json.loads(cf.read_text())
        raw = json.loads(rf.read_text())
        papers = pool
        for key in ("key_papers", "pst_papers"):
            for ref in m.get(key, []):
                assert ref["openalex"] in papers, f"{s['id']}: {ref['openalex']} not in any raw file"
        for f, vocab in (("practice_domains", DOMAINS), ("tq_layer", TQ), ("pbte_uses", PBTE)):
            bad = set(m.get(f, [])) - set(vocab)
            assert not bad, f"{s['id']}: bad {f} {bad}"
        assert m["category"] in CATEGORIES, f"{s['id']}: bad category {m['category']}"
        m["_raw"], m["_papers"], m["_query"] = raw, papers, s["q"]
        measures.append(m)
    order = {c: i for i, c in enumerate(CATEGORIES)}
    measures.sort(key=lambda m: (order[m["category"]], m["name"].lower()))
    return measures


def page(title, body, depth=0, active=""):
    up = "../" * depth
    nav = [("index.html", "Catalog"), ("crosswalk.html", "Crosswalk"), ("anchor.html", ANCHOR["page_title"]), ("gaps.html", "Gaps"), ("lenses.html", "Two lenses"), ("methods.html", "Methods")]
    links = "".join(f'<a href="{up}{h}"{" class=on" if h == active else ""}>{t}</a>' for h, t in nav)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><link rel="stylesheet" href="{up}assets/style.css"></head>
<body><header class="site-header"><div class="wrap"><a class="brand" href="{up}index.html">{e(SITE['short'])}</a><nav>{links}</nav></div></header>
<main class="wrap">{body}</main>
<footer class="site-footer wrap">Literature harvested from <a href="https://openalex.org">OpenAlex</a> and <a href="https://www.semanticscholar.org">Semantic Scholar</a>. Summaries were drafted with AI assistance from harvested abstracts; check primary sources before relying on any claim.</footer>
<script src="{up}assets/filter.js"></script></body></html>"""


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


def spark(by_year):
    ys = {int(k): v for k, v in by_year.items() if str(k).isdigit() and 1990 <= int(k) <= 2026}
    if not ys:
        return ""
    lo, hi = 1995, 2026
    mx = max(ys.values()) or 1
    w = 4
    bars = "".join(
        f'<rect x="{(y - lo) * (w + 1)}" y="{40 - 40 * ys.get(y, 0) / mx:.1f}" width="{w}" height="{40 * ys.get(y, 0) / mx:.1f}"><title>{y}: {ys.get(y, 0)}</title></rect>'
        for y in range(lo, hi + 1))
    return (f'<figure class="spark"><svg viewBox="0 0 {(hi - lo + 1) * (w + 1)} 40" preserveAspectRatio="none" role="img" '
            f'aria-label="Publications per year">{bars}</svg><figcaption><span>{lo}</span><span>{hi}</span></figcaption><div class="spark-cap">Papers per year (OpenAlex; tallest bar = {mx})</div></figure>')


def badges(m):
    pst_cls = {"Designed for PSTs": "pst-yes", "Used or adapted with PSTs": "pst-some", "Little PST evidence found": "pst-no"}
    b = [f'<span class="badge cat">{e(m["category"])}</span>', f'<span class="badge subj {"subj-math" if m["subject"] == "Mathematics" else "subj-gen"}">{"Math-specific" if m["subject"] == "Mathematics" else e(m["subject"])}</span>']
    if m.get("kind") != "evidence":
        b.append(f'<span class="badge {pst_cls.get(m["preservice_status"], "")}">{e(m["preservice_status"])}</span>')
    return '<div class="badges">' + "".join(b) + "</div>"


def chips(name, legend, values):
    return (f'<fieldset class="filter" data-group="{name}"><legend>{legend}</legend>'
            + "".join(f'<label class="chip"><input type="checkbox" value="{e(tag(v))}"> {e(v)}</label>' for v in values)
            + "</fieldset>")


def build_index(ms):
    cards = []
    for m in ms:
        c = m["_raw"]["counts"]
        cards.append(f"""<a class="card" href="measures/{m['id']}.html" data-category="{tag(m['category'])}" data-subject="{tag(m['subject'])}"
 data-pst="{tag(m.get('preservice_status', ''))}" data-domain="{' '.join(tag(d) for d in m.get('practice_domains', []))}"
 data-tq="{' '.join(tag(d) for d in m.get('tq_layer', []))}" data-text="{e((m['name'] + ' ' + m.get('short', '') + ' ' + m['summary']).lower())}">
{badges(m)}<h3>{e(m['name'])}</h3><p class="sum">{e(m['summary'])}</p>
<p class="stats"><span>{c['all']} papers</span><span>{c['preservice']} with pre-service terms</span><span>{e(m.get('access', ''))}</span></p></a>""")
    body = f"""<section class="hero"><h1>{e(SITE['title'])}</h1><p class="lede">{e(SITE['lede'])}</p>
{''.join(f'<p>{e(p)}</p>' for p in SITE['intro'])}</section>
<form class="filters" onsubmit="return false">
{chips('category', 'Type', [c for c in CATEGORIES if any(m['category'] == c for m in ms)])}
{chips('subject', 'Subject', sorted({m['subject'] for m in ms}))}
{chips('pst', 'Pre-service evidence', PST)}
{chips('tq', 'Teacher-quality layer', TQ)}
{chips('domain', 'Practice domain', DOMAINS)}
<fieldset class="filter search"><legend>Search</legend><input type="search" id="q" placeholder="e.g. discourse, MQI, equity"></fieldset>
</form><p class="result-count" id="count"></p>
<div class="grid">{''.join(cards)}</div>"""
    (OUT / "index.html").write_text(page(SITE["title"], body, active="index.html"))


ANCHOR = json.loads((D / "anchor_team.json").read_text())
ANCHOR_BY_MEASURE = {}


def anchor_html(m):
    comps = ANCHOR_BY_MEASURE.get(m["id"], [])
    if not comps or m["id"] == ANCHOR["anchor_measure"]:
        return ""
    links = "".join(f'<a class="tag tag-fft" href="../anchor.html#c{c}" title="{e(n)}">{e(n)}</a>' for c, n in comps)
    return f'<h3>{e(ANCHOR["name"])} indicators it informs</h3><div class="tags">{links}</div>'


def inline_cites(text, papers):
    def rep(mt):
        p = papers.get("https://openalex.org/" + mt.group(1))
        if not p:
            raise AssertionError(f"inline cite {mt.group(1)} not in any raw file")
        a = p.get("authors") or ["Anon."]
        who = a[0].split()[-1] + (" et al." if len(a) > 2 else f" & {a[1].split()[-1]}" if len(a) == 2 else "")
        return f'<a class="icite" href="{e(p.get("doi") or p["openalex"])}" target="_blank" rel="noopener" title="{e(p["title"])}">{e(who)}, {e(p.get("year") or "n.d.")}</a>'
    return re.sub(r"(?<=[(;,\s])(W\d{5,})(?=[);,\s])", rep, e(text))


def build_measure(m, by_id, prev, nxt):
    c = m["_raw"]["counts"]
    facts = [("Type", m["category"]), ("Subject", m["subject"]), ("Grades", m.get("grades")), ("Developer", m.get("developer")),
             ("Format", m.get("format")), ("Access", " — ".join(x for x in (m.get("access"), m.get("access_note")) if x))]
    facts_html = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in facts if v)

    def lst(items):
        return "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>" if items else '<p class="muted">—</p>'

    def taglist(items, href):
        return "".join(f'<a class="tag" href="../{href}#{tag(i)}">{e(i)}</a>' for i in items) or '<span class="muted">—</span>'

    related = [by_id[r] for r in m.get("related", []) if r in by_id and r != m["id"]]
    rel_html = ", ".join(f'<a href="{r["id"]}.html">{e(r["name"])}</a>' for r in related)
    key = "".join(cite(m["_papers"][r["openalex"]], r.get("why", "")) for r in m.get("key_papers", []))
    pst = "".join(cite(m["_papers"][r["openalex"]], r.get("why", "")) for r in m.get("pst_papers", []))
    pst_status = "" if m.get("kind") == "evidence" else f'<p><b>{e(m["preservice_status"])}.</b></p>'
    pst_section = (f'<h2>Use with pre-service teachers</h2>{pst_status}<p>{inline_cites(m.get("preservice_notes", ""), m["_papers"])}</p>'
                   if m.get("preservice_notes") and not m.get("extended") else "")
    body = f"""<p class="crumbs"><a href="../index.html">Catalog</a> › {e(m['category'])}</p>
<header class="m-head">{badges(m)}<h1>{e(m['name'])}</h1></header>
<p class="lede">{e(m['summary'])}</p>
<div class="two">
<div><dl class="facts">{facts_html}</dl>
{('<h2>Dimensions</h2>' + lst(m['dimensions'])) if m.get('dimensions') else ''}
</div>
<aside class="lens-box"><h3>Teacher-quality layer</h3><div class="tags">{taglist(m.get('tq_layer', []), 'lenses.html')}</div>
<h3>PBTE uses</h3><div class="tags">{taglist(m.get('pbte_uses', []), 'lenses.html')}</div>
{anchor_html(m)}<h3>Practice domains</h3><div class="tags">{taglist(m.get('practice_domains', []), 'crosswalk.html')}</div>
{spark(m['_raw'].get('by_year', {}))}
<p class="note">{c['all']} papers match in OpenAlex; {c['preservice']} also use pre-service terms; {c['preservice_math']} pre-service + mathematics.</p></aside>
</div>
{pst_section}
{''.join(f'<h2>{e(x["heading"])}</h2>' + ''.join(f'<p>{inline_cites(t, m["_papers"])}</p>' for t in x["paragraphs"]) for x in m.get("extended", []))}
<h2>Evidence and cautions</h2><p>{inline_cites(m.get('evidence_notes', ''), m['_papers'])}</p>
<h2>Considerations for teacher educators</h2><ul>{''.join(f"<li>{inline_cites(c, m['_papers'])}</li>" for c in m.get('considerations', []))}</ul>
<h2>Key papers</h2><ol class="refs">{key}</ol>
{('<h2>Papers involving pre-service teachers</h2><ol class="refs">' + pst + '</ol>') if pst else ''}
{('<p><b>Related:</b> ' + rel_html + '</p>') if rel_html else ''}
{('<div class="notes"><h2>To verify</h2>' + lst(m['verify']) + '</div>') if m.get('verify') else ''}
<p class="note">Search used: <code>{e(m['_query'])}</code> · harvested {e(m['_raw']['harvested'])}</p>
<nav class="pager"><span>{f'<a href="{prev["id"]}.html">← {e(prev["name"])}</a>' if prev else ''}</span><span>{f'<a href="{nxt["id"]}.html">{e(nxt["name"])} →</a>' if nxt else ''}</span></nav>"""
    (OUT / "measures" / f"{m['id']}.html").write_text(page(m["name"], body, depth=1))


def is_math(m):
    return m["subject"] == "Mathematics"


def build_crosswalk(ms):
    ms = [m for m in ms if m.get("kind") != "evidence"]
    blocks = [("math", "Mathematics-specific measures", [m for m in ms if is_math(m)]),
              ("gen", "Content-general and STEM-wide measures", [m for m in ms if not is_math(m)])]
    head = "".join(f'<th id="{tag(d)}"><span>{e(d)}</span></th>' for d in DOMAINS)

    def table(key, title, group):
        rows = []
        for cat in CATEGORIES:
            sub = [m for m in group if m["category"] == cat]
            if not sub:
                continue
            rows.append(f'<tr class="cat-row"><th colspan="{len(DOMAINS) + 1}">{e(cat)}</th></tr>')
            for m in sub:
                cells = "".join(f'<td class="{"on" if d in m.get("practice_domains", []) else ""}">{"●" if d in m.get("practice_domains", []) else ""}</td>' for d in DOMAINS)
                note = f' <span class="subj-note">{e(m["subject"])}</span>' if m["subject"] == "STEM" else ""
                rows.append(f'<tr><th class="mname"><a href="measures/{m["id"]}.html">{e(m.get("short") or m["name"])}</a>{note}</th>{cells}</tr>')
        totals = "".join(f'<td class="tot">{sum(d in m.get("practice_domains", []) for m in group)}</td>' for d in DOMAINS)
        return (f'<section class="xblock xb-{key}" data-block="{key}"><h2><span class="sw sw-{key}"></span>{e(title)} <span class="count">({len(group)})</span></h2>'
                f'<div class="xwrap"><table class="xwalk x-{key}"><thead><tr><th></th>{head}</tr></thead><tbody>{"".join(rows)}'
                f'<tr class="tot-row"><th>Measures addressing each domain</th>{totals}</tr></tbody></table></div></section>')

    # Paired coverage bars: math vs general per domain
    mx = max(max(sum(d in m.get("practice_domains", []) for m in g) for _, _, g in blocks) for d in DOMAINS) or 1
    cov = []
    for d in DOMAINS:
        nm = sum(d in m.get("practice_domains", []) for m in blocks[0][2])
        ng = sum(d in m.get("practice_domains", []) for m in blocks[1][2])
        cov.append(f'<tr><th>{e(d)}</th><td><div class="bar bar-math" style="width:{100 * nm / mx:.0f}%"></div><span>{nm}</span></td>'
                   f'<td><div class="bar bar-gen" style="width:{100 * ng / mx:.0f}%"></div><span>{ng}</span></td></tr>')
    body = f"""<h1>Crosswalk: measures × practice domains</h1>
<p class="lede">This page shows which aspects of teaching each measure gives evidence on, with mathematics-specific measures kept separate from content-general ones. A generic tool and a mathematics tool may both address "discussion", but only the mathematics tool judges whether the discussion builds a mathematical idea.</p>
<h2>Coverage at a glance</h2>
<div class="xwrap"><table class="coverage"><thead><tr><th>Practice domain</th><th><span class="sw sw-math"></span>Mathematics-specific</th><th><span class="sw sw-gen"></span>Content-general / STEM</th></tr></thead><tbody>{''.join(cov)}</tbody></table></div>
<p class="note">Each bar counts the measures in the catalog that address the domain. Mathematics-specific tools cluster around tasks, student thinking, discourse and mathematical precision. Content-general tools cluster around classroom environment, management and relational support.</p>
<div class="xtoggle" role="group" aria-label="Show"><button data-show="all" class="on">Both</button><button data-show="math">Mathematics-specific only</button><button data-show="gen">Content-general only</button></div>
{table(*blocks[0])}
{table(*blocks[1])}
<p class="note">Domains were coded from each instrument's published dimensions and descriptions. A dot means the measure addresses the domain; it does not say how well. STEM-wide protocols (such as RTOP and UTOP) have science and mathematics versions or items, but are not mathematics-specific. For how these line up with the TEAM rubric's indicators, see <a href="anchor.html">Building on TEAM</a>.</p>"""
    (OUT / "crosswalk.html").write_text(page("Crosswalk", body, active="crosswalk.html"))


def mchip(m, depth=0):
    up = "../" * depth
    href = f"{up}measures/{m['id']}.html" if depth == 0 else f"{m['id']}.html"
    return f'<a class="mchip {"mc-math" if is_math(m) else "mc-gen"}" href="{href}">{e(m.get("short") or m["name"])}</a>'


def build_anchor(ms, by_id, fftmap):
    rows = []
    for dom in fftmap["domains"]:
        rows.append(f'<tr class="cat-row"><th colspan="4">{e(dom["name"])}</th></tr>')
        for c in dom["components"]:
            gen = " ".join(mchip(by_id[i]) for i in c["generic"] if i in by_id) or '<span class="muted">—</span>'
            mat = " ".join(mchip(by_id[i]) for i in c["math"] if i in by_id) or '<span class="muted">—</span>'
            rows.append(f'<tr id="c{e(c["id"])}"><td class="comp"><b>{e(c["name"])}</b><div class="gloss">{e(c["gloss"])}</div></td>'
                        f'<td class="gen-col">{gen}</td><td class="math-col">{mat}</td><td class="gap">{e(c["gap"])}</td></tr>')
    body = f"""<h1>{e(fftmap["page_title"])}</h1>
<p class="lede">{e(fftmap['intro'])}</p>
<p><a href="measures/{fftmap['anchor_measure']}.html">About {e(fftmap['name'])} as a measure</a> (research on its ratings, use with candidates) · <a href="gaps.html">Gap analysis for mathematics</a> · <a href="measures/fft.html">Danielson's Framework for Teaching</a></p>
<div class="xwrap"><table class="fftmap"><thead><tr><th>Indicator</th><th><span class="sw sw-gen"></span>Content-general tools that address it</th><th><span class="sw sw-math"></span>Mathematics-specific tools that add depth</th><th>What a {e(fftmap["name"])} observation of a math PST may miss</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="note">{e(fftmap['source_note'])}</p>"""
    (OUT / "anchor.html").write_text(page(fftmap["page_title"], body, active="anchor.html"))


def build_gaps(ms, by_id, gaps, fftmap):
    comp = {c["id"]: c["name"] for d in fftmap["domains"] for c in d["components"]}
    cards = []
    for g in gaps["gaps"]:
        f = ", ".join(f'<a href="anchor.html#c{c}">{e(comp[c])}</a>' for c in g["anchor"])
        cards.append(f"""<section class="gapcard"><h2>{e(g['title'])}</h2><p class="fftref">{e(fftmap["name"])} indicators: {f}</p>
<p>{e(g['why'])}</p><p class="mlist"><b>Measures that fill the gap:</b> {' '.join(mchip(by_id[i]) for i in g['measures'] if i in by_id)}</p>
<p class="where"><b>Where in the program:</b> {e(g['where'])}</p></section>""")
    mn = gaps["measurement_note"]
    stages = "".join(f'<div class="stage"><h3>{e(s["stage"])}</h3><p>{" ".join(mchip(by_id[i]) for i in s["measures"] if i in by_id)}</p></div>' for s in gaps["stages"])
    body = f"""<h1>Gap analysis: a {e(fftmap["name"])}-based program and mathematics</h1>
<p class="lede">{e(gaps['intro'])}</p>
{''.join(cards)}
<section class="notes"><h2>{e(mn['title'])}</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in mn['points'])}</ul>
<p>See {' '.join(mchip(by_id[i]) for i in mn['links'] if i in by_id)} for the evidence.</p></section>
<h2>One way to layer measures across a program</h2>
<p class="note">This is an illustration, not a recommendation from the literature. Mathematics-specific tools are shown in orange, content-general tools in grey.</p>
<div class="stages">{stages}</div>"""
    (OUT / "gaps.html").write_text(page("Gap analysis", body, active="gaps.html"))


def build_lenses(ms):
    def section(title, intro, defs, field):
        out = [f"<h2>{e(title)}</h2><p>{e(intro)}</p>"]
        for k, v in defs.items():
            hits = [m for m in ms if k in m.get(field, [])]
            links = ", ".join(f'<a href="measures/{m["id"]}.html">{e(m.get("short") or m["name"])}</a>' for m in hits)
            out.append(f'<div class="layer" id="{tag(k)}"><h3>{e(k)} <span class="count">({len(hits)})</span></h3><p>{e(v)}</p><p class="mlist">{links or "—"}</p></div>')
        return "".join(out)
    body = f"""<h1>Two lenses</h1>
{section('Teacher quality: what layer of teaching is measured?', SITE['tq_intro'], SITE['tq_layers'], 'tq_layer')}
{section('Practice-based teacher education: how can a measure be used?', SITE['pbte_intro'], SITE['pbte_uses'], 'pbte_uses')}"""
    (OUT / "lenses.html").write_text(page("Two lenses", body, active="lenses.html"))


def build_methods(ms):
    rows = "".join(f'<tr><td><a href="measures/{m["id"]}.html">{e(m.get("short") or m["name"])}</a></td><td><code>{e(m["_query"])}</code></td>'
                   f'<td class="n">{m["_raw"]["counts"]["all"]}</td><td class="n">{m["_raw"]["counts"]["preservice"]}</td><td class="n">{m["_raw"]["counts"]["preservice_math"]}</td></tr>' for m in ms)
    excl = "".join(f"<li>{e(x['name'])}</li>" for x in SEED.get("excluded", []))
    body = f"""<h1>Methods</h1>
<h2>Harvest</h2>
<p>Each measure has a search expression. It was run against titles and abstracts in OpenAlex in four ways:</p>
<ul>
<li>alone, keeping the 25 most-cited papers</li>
<li>combined with pre-service terms, keeping the 25 most-cited papers</li>
<li>combined with pre-service and mathematics terms (count only)</li>
<li>combined with pre-service terms for papers since 2020, keeping the 15 most-cited</li>
</ul>
<p>The papers found were then looked up in Semantic Scholar by DOI to add short summaries (TLDRs), influential-citation counts and open-access PDF links. Broad sweeps for observation protocols, rubrics and practice assessments used with pre-service mathematics teachers surfaced instruments that were not in the starting list.</p>
<p class="note">Pre-service terms: <code>{e(SEED['preservice_clause'])}</code></p>
<h2>Coding</h2><p>Each measure was coded against a fixed codebook (category, practice domains, teacher-quality layer, PBTE uses, pre-service status, access) from its harvested abstracts, with AI assistance. Every cited paper had to come from the harvested records, and nothing was cited from memory. Claims that need checking are listed under "To verify" on each page.</p>
<h2>Excluded by design</h2><p>{e(SEED.get('excluded_reason', ''))}</p><ul>{excl}</ul>
<h2>Caveats</h2><ul class="caveats">{''.join(f'<li>{e(c)}</li>' for c in SITE['caveats'])}</ul>
<h2>Searches and counts</h2>
<div class="xwrap"><table class="courses"><thead><tr><th>Measure</th><th>OpenAlex search (title & abstract)</th><th>All</th><th>Pre-service</th><th>Pre-service + math</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    (OUT / "methods.html").write_text(page("Methods", body, active="methods.html"))


def main():
    ms = load()
    by_id = {m["id"]: m for m in ms}
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "measures").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    build_index(ms)
    for dom in ANCHOR["domains"]:
        for c in dom["components"]:
            for i in c["generic"] + c["math"]:
                ANCHOR_BY_MEASURE.setdefault(i, []).append((c["id"], c["name"]))
    for i, m in enumerate(ms):
        build_measure(m, by_id, ms[i - 1] if i else None, ms[i + 1] if i + 1 < len(ms) else None)
    build_crosswalk(ms)
    fftmap = ANCHOR
    gaps = json.loads((D / "gaps.json").read_text())
    for dom in fftmap["domains"]:
        for c in dom["components"]:
            for i in c["generic"] + c["math"]:
                assert i in by_id, f"anchor: unknown measure {i}"
    build_anchor(ms, by_id, fftmap)
    build_gaps(ms, by_id, gaps, fftmap)
    build_lenses(ms)
    build_methods(ms)
    print(f"built {len(ms)} measures into {OUT}")


if __name__ == "__main__":
    main()
