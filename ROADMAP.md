# BizLens roadmap (phase-wise)

This document maps **product phases** to **shippable artifacts** (PyPI vs GitHub notebooks vs sister apps).

---

## Phase model

| Phase | Goal | Primary deliverable | PyPI? |
|-------|------|---------------------|-------|
| **1 — Trust** | Correct, installable engine | Bugfixes, tests, version sync | **2.3.5** (this release) |
| **2 — Curriculum** | Academic notebooks, real data first | Colab quality, shared sales case | API stable; no forced bump |
| **3 — Process mining flagship** | DFG, resources, animation path | PM APIs + notebooks | 2.4.x increments |
| **4 — Prescriptive polish** | Decision framing, what-if | Notebooks + light helpers | optional |
| **5 — ML diversity** | Classical ML in package | `bizlens.ml` (started in 2.3.5) | grow carefully |
| **6 — AI literacy** | GenAI for analysts | Optional extra / separate project | **not** core deps |

Sister products (not inside the wheel):

- [Regression Explorer](https://regression-explorer.lovable.app/) — interactive OLS  
- [NLPPlayground](https://nlpplayground.streamlit.app/) — code + NLP  

---

## Phase 1 — Trust (✅ in 2.3.5)

- [x] Integer-column outlier injection  
- [x] Honest Z-score display  
- [x] Generator exports match `list_datasets()`  
- [x] Version banners = package version  
- [x] Regression tests  
- [x] Deploy-ready packaging docs  

## Phase 2 — Curriculum (in progress with this release)

- [x] README curriculum map (only notebooks that exist)  
- [x] Bundled `sales_india_store_revenue` for regression alignment  
- [x] Notebook setup cells pin `bizlens>=2.3.5`, real data first  
- [ ] Deep interpretation markdown on every notebook (ongoing polish)  
- [ ] Instructor guide PDF (optional)  

## Phase 3 — Process mining

- [x] DFG edge list + resource analysis  
- [ ] Plotly animation helpers (`dotted_chart`, case replay)  
- [ ] Dedicated Master Process Mining notebook restored on `main`  

## Phase 4 — Prescriptive

- [ ] Decision-table / cost-matrix teaching helper  
- [ ] Conjoint & Q-learning notebook academic rewrite  

## Phase 5 — ML package growth

- [x] Initial `bizlens.ml` reports (linear, logistic, trees, RF, k-means)  
- [ ] PCA helper, model-comparison table  
- [ ] Optional `pip install bizlens[notebooks]` meta-extra  

## Phase 6 — AI (explicitly later)

- [ ] Separate optional track: LLM-assisted interpretation with citations  
- [ ] Never hard-require API keys for `pip install bizlens`  

---

## Release cadence guideline

1. **Patch** (2.3.x): fixes and docs that keep classrooms unblocked.  
2. **Minor** (2.4): new PM/ML helpers with tests.  
3. **Major** (3.0): only if public API nesting or deps change incompatibly.  

Notebooks may improve between package releases if they remain compatible with the last published version.
