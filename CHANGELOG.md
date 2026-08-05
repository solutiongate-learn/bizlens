# Changelog

All notable changes to BizLens are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [2.3.7] — 2026-08-05

### Added

- **`bizlens.data_io`**: `load_csv`, `load_excel`, `load_google_sheet`, `load_open_dataset`, `data_dictionary`
- Offline bundled CSVs under `bizlens/data/` (tips, titanic, penguins, iris, sales_india, diabetes_sklearn, breast_cancer_sklearn)
- **`preprocess.encode_categorical`** — one-hot encoding with Rich teaching table
- **`datasets.data_source_info` / `DATA_SOURCES`** — licensing cards
- **`inference.correlation_analysis`** — `(x, y)` or full DataFrame
- **`New_Data_Prep_101.ipynb`** — foundations before ML
- Curriculum notebooks rewritten: **DATA separate from analysis**, exploratory → descriptive → predictive, insight markdown, charts/tables, commented code
- Learner-friendly ML errors when categoricals are passed raw

### Fixed

- PCA / seaborn SSL failures by offline-first `load_dataset` / `load_open_dataset`
- Logistic/trees encoding demos; correlation API confusion
- Notebook f-string brace artifacts

## [2.3.6] — 2026-08-05

Self-paced encoding/licensing pass (superseded by 2.3.7 notebook rewrite).

## [2.3.5] — 2026-08-05

Trust fixes: int outliers, Z-score display, generator exports, `ml`/`viz` modules, sales India case, regression tests.

## [2.3.4] — 2026-05-14

Prior public release on PyPI.
