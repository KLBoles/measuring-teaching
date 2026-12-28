# Measuring Teaching for Pre-Service Teacher Education

This is a static site cataloguing observation protocols, rubrics, assessments, approximations of practice and practical measures that can inform mathematics pre-service teacher education. It reads each one through a teacher-quality lens and a practice-based teacher education lens.

## Pipeline
1. `data/seed.json` lists the measures, their OpenAlex search expressions, and the excluded instruments.
2. `python3 scripts/harvest.py [ids]` writes OpenAlex and Semantic Scholar data to `data/raw/<id>.json`. It needs `OPENALEX_API_KEY` and `S2_API_KEY` in `~/.Renviron`.
3. `python3 scripts/discover.py` runs broad sweeps for instruments that are not seeded and writes `data/discovery.json`.
4. `python3 scripts/seminal.py` looks up named foundational works by title and writes `data/raw/_seminal.json`.
5. `data/coded/<id>.json` holds the coded entries; see `CODEBOOK.md`. Citations must be OpenAlex ids from the harvested files.
6. `python3 build.py` writes `docs/`, which GitHub Pages serves at https://kellylboles.com/measuring-teaching/. Open `docs/index.html` to preview locally.
