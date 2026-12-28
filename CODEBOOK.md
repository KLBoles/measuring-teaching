# Codebook for coding measures

Each measure in `data/seed.json` is coded into `data/coded/<id>.json`, using its harvested literature in `data/raw/<id>.json`.

## Audience and lens
The site is for teacher educators who are designing pre-service teacher (PST) education across subjects. Content-general measures are the core; mathematics is an additional branch. It reads measures through two lenses:
- **Teacher quality:** what layer of teaching a measure captures.
- **Practice-based teacher education (PBTE):** Grossman et al.'s representations, decompositions and approximations of practice, plus core and high-leverage practices.

The scope covers observation protocols, rubrics, assessments, approximations of practice and practical measures. Large summative and licensure instruments are out of scope. These include edTPA, PACT, PPAT, Praxis, VAM and self-efficacy scales.

## Integrity rules (non-negotiable)
1. **Citations must come only from the raw file.** Every `key_papers` and `pst_papers` entry must be an `openalex` id that appears in `data/raw/<id>.json`. Never invent or recall a citation.
2. **Base facts about the instrument on the abstracts where possible.** Facts include its dimensions, its scale and its developer. Well-established facts you are highly confident of may be stated. If you are not sure, leave it out or put it in `verify`. It is better to say less than to be wrong.
3. **Ground PST-use and evidence claims in the harvested abstracts,** and reference the openalex ids that support them.
4. **Write plainly.** Use full sentences with no hype, and write for teacher educators.

## Schema
```json
{
  "id": "mqi",
  "name": "Mathematical Quality of Instruction",
  "short": "MQI",
  "kind": "measure | framework | evidence",
  "category": "one of CATEGORIES",
  "subject": "Mathematics | Content-general | STEM",
  "grades": "e.g. K–8, K–12, Secondary",
  "developer": "who developed it (only if confident)",
  "summary": "2–4 sentences: what it is and what it is for.",
  "dimensions": ["names of the instrument's own domains/dimensions, only if confident"],
  "format": "how it is used: live or video, segment length, scale, number of items, training — only what you are confident of",
  "practice_domains": ["subset of PRACTICE_DOMAINS this measure gives evidence on"],
  "tq_layer": ["subset of TQ_LAYERS"],
  "pbte_uses": ["subset of PBTE_USES that are realistic for this measure"],
  "preservice_status": "Designed for PSTs | Used or adapted with PSTs | Little PST evidence found",
  "preservice_notes": "2–4 sentences on how it has been or could be used with PSTs, grounded in harvested abstracts",
  "evidence_notes": "2–4 sentences on reliability/validity/rater issues, grounded in harvested abstracts",
  "access": "Open | Free with registration/training | Licensed or certification required | Varies/unclear",
  "access_note": "short",
  "considerations": ["3–5 practical bullets for a teacher educator thinking of using it with PSTs"],
  "key_papers": [{"openalex": "https://openalex.org/W...", "why": "development / validation / review / etc."}],
  "pst_papers": [{"openalex": "https://openalex.org/W...", "why": "how PSTs were involved"}],
  "related": ["ids of other seed measures that are closely related"],
  "verify": ["claims a human should double-check"]
}
```

### Field guidance
- `key_papers`: about 3–8 entries.
- `pst_papers`: 0–8 entries. Leave it empty if none of the papers are about PSTs.

## Controlled vocabularies
**CATEGORIES**
- Observation protocol (math-specific vs general is carried by `subject`)
- Approximation of practice / performance task
- Knowledge assessment
- Noticing / video-based assessment
- Practice framework
- Planning & task tool
- Practical measure / formative tool
- Evidence base

**PRACTICE_DOMAINS**
- Task selection & cognitive demand
- Eliciting & interpreting student thinking
- Orchestrating discussion & discourse
- Explanation & representation of content
- Mathematical precision & richness
- Equity & participation
- Classroom environment & management
- Relational & emotional support
- Formative assessment & feedback
- Planning
- Student sense-making & agency

**TQ_LAYERS** (teacher-quality lens)
- Knowledge for teaching
- Situated perception & decision-making
- Enacted instructional practice
- Classroom interactions & climate
- Student experience

**PBTE_USES**
- Representation (making practice visible)
- Decomposition (naming components of practice)
- Approximation (scoring rehearsals/simulations)
- Field observation (practicum/student teaching)
- Feedback & coaching
- Program improvement & research

Use `kind: "framework"` for practice frameworks such as HLPs, core practices, the NCTM Mathematics Teaching Practices and TRU. Fill the fields as they apply. Use `kind: "evidence"` for MET: summarize its main findings about measures that are relevant to teacher educators, such as how observers and lessons affect reliability, the comparison of instruments, and combining measures.
