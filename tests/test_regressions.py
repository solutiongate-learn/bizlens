"""
Regression tests for BizLens v2.3.8 (trust + curriculum release).

Covers:
- Integer-column outlier injection
- Advertised generators at package top-level
- Z-Score display (full series)
- Bundled sales_india dataset
- ML helpers smoke
- Process mining DFG / resources
- Version consistency
"""

from __future__ import annotations

import os
import re
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import pandas as pd

import bizlens as bl
from bizlens import (
    __version__,
    generate_clean_ecommerce_data,
    generate_healthcare_event_log,
    generate_hr_onboarding_event_log,
    generate_manufacturing_event_log,
    generate_tech_support_event_log,
    list_datasets,
)
from bizlens.diagnostic import diagnostic
from bizlens.ml import ml
from bizlens.preprocess import preprocess
from bizlens.process_mining import process_mining


def _silence(fn, *args, **kwargs):
    buf = StringIO()
    with redirect_stdout(buf):
        return fn(*args, **kwargs)


class TestVersion(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__, "2.3.8")


class TestAddOutliers(unittest.TestCase):
    def test_int64(self):
        df = pd.DataFrame({"size": np.array([1, 2, 3, 4, 5] * 20, dtype="int64")})
        out = _silence(preprocess.add_outliers, df, columns=["size"], rate=0.2)
        self.assertTrue(pd.api.types.is_float_dtype(out["size"]))

    def test_messy_tips_like(self):
        df = pd.DataFrame(
            {
                "size": np.array([2, 3, 4] * 30, dtype="int64"),
                "tip": np.random.randn(90),
            }
        )
        out = _silence(preprocess.make_messy_data, df, outlier_rate=0.1)
        self.assertGreaterEqual(len(out), len(df))


class TestGenerators(unittest.TestCase):
    NAMES = [
        "generate_hr_onboarding_event_log",
        "generate_healthcare_event_log",
        "generate_manufacturing_event_log",
        "generate_tech_support_event_log",
        "generate_clean_ecommerce_data",
    ]

    def test_exports(self):
        for n in self.NAMES:
            self.assertTrue(hasattr(bl, n))
            self.assertIn(n, bl.__all__)

    def test_list_datasets_aligned(self):
        listing = list_datasets()
        for entry in listing["Process Mining Event Logs"]:
            name = entry.rstrip("()")
            self.assertTrue(hasattr(bl, name) or hasattr(bl.datasets, name))

    def test_callable(self):
        df = _silence(generate_hr_onboarding_event_log, n_cases=12)
        self.assertGreater(len(df), 0)
        self.assertIn("resource", df.columns)


class TestZScore(unittest.TestCase):
    def test_finite_z(self):
        s = pd.Series(np.concatenate([np.random.normal(0, 1, 80), [30.0]]))
        idx, table = _silence(diagnostic.detect_outliers, s, method="zscore")
        from rich.console import Console

        buf = StringIO()
        Console(file=buf, force_terminal=False, width=120).print(table)
        rendered = buf.getvalue().lower()
        self.assertNotIn("nan", rendered)
        self.assertGreater(len(idx), 0)

    def test_constant(self):
        idx, _ = _silence(diagnostic.detect_outliers, pd.Series([1.0] * 20), method="zscore")
        self.assertEqual(idx, [])

    def test_normality_test_runs(self):
        """Must not crash on modern SciPy (ndtr signature issues)."""
        s = pd.Series(np.random.normal(0, 1, 100))
        out = _silence(diagnostic.normality_test, s)
        self.assertIn("is_normal", out)
        self.assertIn("recommendation", out)


class TestBundledSales(unittest.TestCase):
    def test_load(self):
        df = _silence(bl.load_dataset, "sales_india_store_revenue")
        self.assertEqual(list(df.columns), [
            "AdSpend_Lakh", "PriceIndex", "SalesStaff", "PromoDays", "Revenue_Lakh"
        ])
        self.assertTrue((df["Revenue_Lakh"] > 0).all())


class TestML(unittest.TestCase):
    def test_linear(self):
        df = _silence(bl.load_dataset, "sales_india_store_revenue")
        res = _silence(
            ml.linear_regression_report,
            df,
            features=["AdSpend_Lakh", "SalesStaff"],
            target="Revenue_Lakh",
        )
        self.assertIn("r2_test", res["metrics"])

    def test_kmeans(self):
        df = pd.DataFrame({
            "a": np.random.randn(60),
            "b": np.random.randn(60),
        })
        res = _silence(ml.kmeans_report, df, features=["a", "b"], n_clusters=3)
        self.assertEqual(len(res["labels"]), 60)


class TestProcessMining(unittest.TestCase):
    def test_dfg_and_resources(self):
        log = _silence(generate_hr_onboarding_event_log, n_cases=25)
        edges, summary = _silence(
            process_mining.directly_follows_graph, log, min_frequency=1
        )
        self.assertGreater(summary["n_edges"], 0)
        by_r, counts = _silence(process_mining.resource_analysis, log)
        self.assertGreater(len(by_r), 0)


class TestModulesExported(unittest.TestCase):
    def test_ml_viz(self):
        self.assertTrue(hasattr(bl, "ml"))
        self.assertTrue(hasattr(bl, "viz"))
        bl.viz.apply_theme()


class TestSelfPacedHelpers(unittest.TestCase):
    def test_encode_categorical(self):
        df = pd.DataFrame({"day": ["Sat", "Sun", "Sat"], "x": [1.0, 2.0, 3.0]})
        enc, info = _silence(
            bl.preprocess.preprocess.encode_categorical, df, columns=["day"]
        )
        self.assertTrue(len(info["new_columns"]) >= 1)
        self.assertTrue(all(pd.api.types.is_numeric_dtype(enc[c]) for c in info["new_columns"]))

    def test_ml_rejects_categoricals_with_hint(self):
        df = pd.DataFrame({"day": ["Sat", "Sun"] * 10, "y": np.arange(20, dtype=float)})
        with self.assertRaises(TypeError) as ctx:
            _silence(ml.linear_regression_report, df, features=["day"], target="y")
        msg = str(ctx.exception)
        self.assertIn("encode_categorical", msg)

    def test_correlation_analysis_aliases(self):
        df = pd.DataFrame({"a": np.random.randn(40), "b": np.random.randn(40)})
        _silence(bl.inference.inference.correlation_analysis, df["a"], df["b"])
        _silence(bl.inference.inference.correlation_analysis, df)

    def test_data_source_info(self):
        info = _silence(bl.data_source_info, "tips")
        self.assertIn("tips", info)

    def test_load_open_dataset_offline(self):
        df = _silence(bl.data_io.load_open_dataset, "tips", prefer="bundled")
        self.assertGreater(len(df), 100)
        self.assertIn("tip", df.columns)

    def test_data_dictionary(self):
        df = _silence(bl.data_io.load_open_dataset, "tips", prefer="bundled", show_preview=False)
        _silence(bl.data_io.data_dictionary, df)

    def test_validate_schema_and_roles(self):
        df = _silence(bl.data_io.load_open_dataset, "tips", prefer="bundled", show_preview=False)
        out = _silence(
            bl.data_io.validate_schema, df, y="tip", x=["total_bill", "size"], problem_type="regression"
        )
        self.assertTrue(out["ok"])
        with self.assertRaises(ValueError):
            _silence(bl.data_io.validate_schema, df, y="missing_col")

    def test_load_from_config(self):
        cfg = {
            "id": "t",
            "source": "tips",
            "y": "tip",
            "x": ["total_bill"],
        }
        df = _silence(bl.data_io.load_from_config, cfg, show_preview=False)
        self.assertIn("tip", df.columns)

    def test_export_excel(self):
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        path = _silence(bl.data_io.export_excel, df, "/tmp/bizlens_test_export.xlsx")
        self.assertTrue(path.exists())

    def test_list_templates(self):
        found = _silence(bl.data_io.list_templates)
        self.assertTrue(any("template_regression" in k for k in found))


if __name__ == "__main__":
    unittest.main()
