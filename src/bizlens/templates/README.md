# BizLens data templates (textbook / homework)

Fill these headers (or rename your textbook columns to match), save as CSV or Excel,
then point the notebook CONFIG at your file.

| File | Problem type | Required idea |
|------|--------------|---------------|
| template_regression.csv | Multiple regression | `y` + `x1,x2,...` numeric |
| template_classification.csv | Logistic / trees | `y` label + numeric `x*` |
| template_association.csv | Chi-square | two categoricals `row`, `col` |
| template_event_log.csv | Process mining | `case_id`, `activity`, `timestamp` |
| template_conjoint.csv | Conjoint-style | attributes + `rating` |

In a notebook:

```python
CONFIG = {
  "id": "homework_q1",
  "source": "templates/template_regression.csv",  # or your filled path
  "problem_type": "regression",
  "y": "y",
  "x": ["x1", "x2", "x3"],
}
df = bl.data_io.load_from_config(CONFIG)
bl.data_io.validate_schema(df, y=CONFIG["y"], x=CONFIG["x"], problem_type="regression")
```

Excel copies (`.xlsx`) are generated alongside when openpyxl is available.
