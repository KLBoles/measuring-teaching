# Brief: writing practice-domain and evidence pages

The site is for teacher educators (pre-service focus), across subjects; mathematics is an additional branch. It is organized around practice domains, with two tracks: mathematics (`m-*`) and content-general (`g-*`). Read `data/domains.json` for each domain's definition, the frameworks it appears in, and the catalog tools mapped to it. Catalog entries are in `data/coded/<id>.json`; read the relevant ones so you describe the tools accurately.

The user does NOT want evidence ratings. Each page is a factual map of the research.

## Integrity rules (non-negotiable)
- Cite only papers that appear in `data/raw/*.json`, by inline id such as (W2152881131). Several ids can go in one parenthesis: (W1, W2).
  - The domain's own harvest is in `data/raw/dom_<id>.json`, which has groups pst, pst_measure, outcomes and recent. Any other raw file may also be used, including `_ev_*.json`, `_seminal.json` and catalog raw files.
  - Never cite from memory.
- Claims about what a study found must come from its abstract or Semantic Scholar TLDR.
  - If a paper has no abstract, cite it only for what its title shows.
  - Put anything from general knowledge in `verify`.
- Ignore off-topic noise. The searches were broad, so many hits are off-topic, from another subject, or about in-service teachers. Prefer studies about pre-service teachers, and about mathematics for `m-*` domains.
- Style: plain, specific, no hype; write for teacher educators. Paragraphs of 3–6 sentences. Say what is NOT known when the research is thin.

## Domain file: write `data/domains/<id>.json`
```json
{
  "id": "m-tasks",
  "overview": ["1–2 paragraphs: what research says this domain involves and why it matters, with inline cites"],
  "measured": [
    {"tool": "<catalog id>", "how": "1–2 sentences: which part of the tool captures this domain and how (live/video, rubric levels, items...)", "cites": ["W..."]},
    {"tool": null, "name": "<instrument not in the catalog>", "how": "...", "cites": ["W..."]}
  ],
  "pst_research": [
    {"heading": "short heading, e.g. 'Learning to select tasks in methods courses'", "paragraphs": ["what has been studied with PSTs: interventions, approximations, how PSTs' skill was measured and what changed; with inline cites"]}
  ],
  "outcomes": ["1–3 paragraphs: what is known about links to student learning and to later teaching practice, with cites; be explicit about gaps"],
  "key_papers": [{"openalex": "https://openalex.org/W...", "why": "short"}],
  "verify": ["claims to double-check"]
}
```

### Field guidance
- **measured:**
  - Include every catalog tool listed for the domain in `domains.json`, unless it clearly does not fit. If so, omit it and note that in verify.
  - Add up to 5 non-catalog instruments found in the harvest, such as research coding schemes or rubrics developed for a study.
- **pst_research:** 2–4 headed sections.
- **key_papers:** 6–12 entries.

## Evidence file: write `data/evidence/<id>.json`
```json
{
  "id": "mkt",
  "title": "...",
  "lede": "2–3 sentences",
  "sections": [{"heading": "...", "paragraphs": ["... (W...)"]}],
  "implications": ["4–6 bullets for pre-service teacher education, each grounded in the sections"],
  "key_papers": [{"openalex": "...", "why": "..."}],
  "verify": ["..."]
}
```

## Validation (run before finishing)
For each file:
- The JSON parses.
- Every `W\d+` id that appears anywhere in it exists as `https://openalex.org/W...` in some `data/raw/*.json` file.
- Every `tool` value is a catalog id, meaning a `data/coded/<id>.json` file exists.
