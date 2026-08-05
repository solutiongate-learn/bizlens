# Changelog

All notable changes to BizLens are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [2.3.6] — 2026-08-05

### Added

- **`preprocess.encode_categorical`** — one-hot encoding with Rich teaching table (“why Sat → day_Sat”)
- **`datasets.data_source_info` / `DATA_SOURCES`** — licensing cards for self-paced transparency
- **`inference.correlation_analysis`** — flexible API: `(x, y)` or full DataFrame (no more missing-method gotcha)
- **`New_Data_Prep_101.ipynb`** — foundations notebook before ML
- Learner-friendly ML errors when categorical columns are passed as features
- Licensing markdown cells in all curriculum notebooks

### Fixed

- Self-paced ML path: explicit sex encoding + intentional error demos in logistic/trees notebooks
- Polars/normality hardening retained from 2.3.5 validation

## [2.3.5] — 2026-08-05

### Added

- **`bizlens.ml`** — teaching-first classical ML reports:
  - `train_test_overview`, `linear_regression_report`, `logistic_regression_report`
  - `tree_report`, `random_forest_report`, `kmeans_report`
- **`bizlens.viz`** — `apply_theme()`, `annotate_n()`, claim-style titles, colorblind-safe palette
- **`process_mining.directly_follows_graph`** — DFG edge list for process maps
- **`process_mining.resource_analysis`** — workload by resource (when `resource` column exists)
- Bundled dataset **`sales_india_store_revenue`** (fixed Indian retail case, positive ₹ Lakh revenue)
- `load_dataset("sales_india_store_revenue")` offline path via package data
- Regression suite `tests/test_regressions.py`
- `CHANGELOG.md`, `ROADMAP.md`, `DEPLOY.md`
- Notebook template refresh: single setup cell, real-data-first structure, v2.3.5 pins

### Fixed

- **`preprocess.add_outliers`** — coerce integer / nullable-int columns to float before injection (fixes `tips["size"]` crashes)
- **`diagnostic.detect_outliers`** — Z-Score column uses full-series scores (no more `stats.zscore([value])` → NaN)
- Top-level export of all five event-log generators (`manufacturing`, `tech_support` included)
- Version string skew across modules and `describe()` banner (was still advertising older versions)
- `deploy.show_options` no longer advertises a non-existent Gradio API

### Changed

- `list_datasets()` only advertises loaders/generators that exist
- Public `__all__` expanded for generators, `ml`, `viz`, `deploy`
- README rewritten to match shipped surface area (honest feature list)

## [2.3.4] — 2026-05-14

- Prior public release on PyPI (notebook version labels aligned in tree).

## [2.3.3] and earlier

- Rapid teaching releases (2.2.x–2.3.x). See git history for detail.
