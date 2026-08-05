"""
BizLens ML helpers — teaching-first classical machine learning.

Version: 2.3.8

Design notes
------------
* Built for BBA/MBA and introductory data-science courses.
* Wraps scikit-learn with Rich summaries and explicit train/test discipline.
* Does **not** replace sklearn; use these helpers for fast, interpretable reports,
  then drop down to sklearn for research-grade pipelines.
* Always set ``random_state`` for reproducibility in classroom demos.

Typical flow::

    from bizlens.ml import ml
    import bizlens as bl

    tips = bl.load_dataset("tips")
    result = ml.linear_regression_report(
        tips, features=["total_bill", "size"], target="tip"
    )
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd
from rich.console import Console
from rich.table import Table as RichTable
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    silhouette_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from .utils import to_pandas

console = Console()


def _frame(data) -> pd.DataFrame:
    """Normalize input to a pandas DataFrame copy."""
    return to_pandas(data).copy()


def _xy(
    df: pd.DataFrame,
    features: Sequence[str],
    target: str,
) -> Tuple[pd.DataFrame, pd.Series]:
    """Extract feature matrix X and target y; drop rows with missing values.

    Raises learner-friendly errors when categoricals slip into feature lists.
    """
    missing = [c for c in list(features) + [target] if c not in df.columns]
    if missing:
        raise ValueError(
            f"⚠️ BizLens: column(s) not found: {missing}. "
            f"Available columns: {list(df.columns)}"
        )
    sub = df[list(features) + [target]].dropna()
    if len(sub) < 5:
        raise ValueError(
            "⚠️ BizLens: need at least 5 complete rows after dropping missing values. "
            "Check missing data with bl.diagnostic.diagnostic.missing_value_analysis(df) "
            "or impute/drop nulls first."
        )

    non_numeric = [
        c
        for c in features
        if not pd.api.types.is_numeric_dtype(sub[c])
    ]
    if non_numeric:
        sample_vals = {c: sub[c].dropna().astype(str).unique()[:4].tolist() for c in non_numeric}
        raise TypeError(
            "⚠️ BizLens: these feature columns are not numeric: "
            f"{non_numeric} (examples: {sample_vals}).\n"
            "Models need numbers — category labels like 'Sat' or 'Female' cannot be slopes.\n"
            "Fix (self-paced):\n"
            "  encoded, info = bl.preprocess.preprocess.encode_categorical(df)\n"
            "  # then pass only numeric columns, e.g. encoded.select_dtypes('number')\n"
            "Or manually map binaries:  df['sex_m'] = (df['sex'] == 'male').astype(int)\n"
            "See notebook: notebooks/New_Data_Prep_101.ipynb"
        )

    # Target: allow classification labels (object) — callers choose task
    return sub[list(features)].astype(float), sub[target]


class ml:
    """
    Classical ML reports for teaching.

    All methods return a plain ``dict`` of metrics/models so notebooks can
    continue analysis without depending on Rich table objects.
    """

    @staticmethod
    def train_test_overview(
        df,
        features: Sequence[str],
        target: str,
        test_size: float = 0.25,
        random_state: int = 42,
        stratify: bool = False,
    ) -> Dict[str, Any]:
        """
        Show a transparent train/test split (shape, class balance if applicable).

        Parameters
        ----------
        df : DataFrame-like
            Source data (pandas or Polars via ``to_pandas``).
        features, target : column names
        test_size : float
            Fraction held out for testing (default 0.25).
        random_state : int
            Seed for reproducibility.
        stratify : bool
            If True and target is discrete with ≥2 classes, stratify the split.
        """
        df = _frame(df)
        X, y = _xy(df, features, target)
        strat = y if stratify and y.nunique() > 1 and y.nunique() < len(y) // 2 else None
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=strat
        )

        table = RichTable(title="Train / Test Split", header_style="bold blue")
        table.add_column("Split", style="cyan")
        table.add_column("Rows", justify="right")
        table.add_column("Share", justify="right")
        n = len(X)
        table.add_row("Train", str(len(X_train)), f"{100 * len(X_train) / n:.1f}%")
        table.add_row("Test", str(len(X_test)), f"{100 * len(X_test) / n:.1f}%")
        table.add_row("Features", str(list(features)), "")
        table.add_row("Target", target, "")
        console.print(table)
        console.print(
            "[dim]Interpretation: evaluate generalization on the test set only. "
            "Never tune model choices on the final test numbers without a validation fold.[/dim]"
        )

        return {
            "X_train": X_train,
            "X_test": X_test,
            "y_train": y_train,
            "y_test": y_test,
            "n_train": len(X_train),
            "n_test": len(X_test),
            "random_state": random_state,
        }

    @staticmethod
    def linear_regression_report(
        df,
        features: Sequence[str],
        target: str,
        test_size: float = 0.25,
        random_state: int = 42,
    ) -> Dict[str, Any]:
        """
        Fit OLS-style linear regression (sklearn) with train/test metrics.

        Notes
        -----
        Coefficients are in original feature units (no scaling). For causal
        claims you need design/assumptions beyond this helper — association only.
        """
        split = ml.train_test_overview(
            df, features, target, test_size=test_size, random_state=random_state
        )
        model = LinearRegression()
        model.fit(split["X_train"], split["y_train"])
        pred_tr = model.predict(split["X_train"])
        pred_te = model.predict(split["X_test"])

        metrics = {
            "r2_train": float(r2_score(split["y_train"], pred_tr)),
            "r2_test": float(r2_score(split["y_test"], pred_te)),
            "rmse_test": float(np.sqrt(mean_squared_error(split["y_test"], pred_te))),
            "mae_test": float(mean_absolute_error(split["y_test"], pred_te)),
            "intercept": float(model.intercept_),
            "coefficients": dict(zip(features, map(float, model.coef_))),
        }

        table = RichTable(title="Linear Regression Report", header_style="bold blue")
        table.add_column("Item", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Intercept (β₀)", f"{metrics['intercept']:.4f}")
        for name, coef in metrics["coefficients"].items():
            table.add_row(f"Coef · {name}", f"{coef:.4f}")
        table.add_row("R² train", f"{metrics['r2_train']:.4f}")
        table.add_row("R² test", f"{metrics['r2_test']:.4f}")
        table.add_row("RMSE test", f"{metrics['rmse_test']:.4f}")
        table.add_row("MAE test", f"{metrics['mae_test']:.4f}")
        console.print(table)
        console.print(
            "[dim]Managerial reading: each coefficient is the expected change in "
            f"{target} for a one-unit rise in that feature, holding others fixed "
            "(linear association, not proof of causation). Compare R² train vs test "
            "for overfitting.[/dim]"
        )

        return {"model": model, "metrics": metrics, "split": split, "y_test_pred": pred_te}

    @staticmethod
    def logistic_regression_report(
        df,
        features: Sequence[str],
        target: str,
        test_size: float = 0.25,
        random_state: int = 42,
        max_iter: int = 1000,
    ) -> Dict[str, Any]:
        """
        Binary (or multinomial) logistic regression with accuracy and confusion matrix.
        """
        split = ml.train_test_overview(
            df,
            features,
            target,
            test_size=test_size,
            random_state=random_state,
            stratify=True,
        )
        model = LogisticRegression(max_iter=max_iter, random_state=random_state)
        model.fit(split["X_train"], split["y_train"])
        pred = model.predict(split["X_test"])
        acc = float(accuracy_score(split["y_test"], pred))
        cm = confusion_matrix(split["y_test"], pred)

        table = RichTable(title="Logistic Regression Report", header_style="bold blue")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")
        table.add_row("Test accuracy", f"{acc:.4f}")
        table.add_row("Classes", str(list(model.classes_)))
        console.print(table)
        console.print("[bold]Confusion matrix (rows=true, cols=pred):[/bold]")
        console.print(pd.DataFrame(cm, index=model.classes_, columns=model.classes_))
        console.print(
            "[dim]Limitations: default threshold 0.5; for imbalanced classes prefer "
            "precision/recall/ROC and domain cost ratios.[/dim]"
        )

        return {
            "model": model,
            "accuracy": acc,
            "confusion_matrix": cm,
            "classification_report": classification_report(
                split["y_test"], pred, output_dict=True, zero_division=0
            ),
            "split": split,
            "y_test_pred": pred,
        }

    @staticmethod
    def tree_report(
        df,
        features: Sequence[str],
        target: str,
        task: str = "auto",
        max_depth: int = 4,
        test_size: float = 0.25,
        random_state: int = 42,
    ) -> Dict[str, Any]:
        """
        Decision tree (classifier or regressor) with feature importances.

        Parameters
        ----------
        task : {'auto', 'classification', 'regression'}
            ``auto`` uses classification when the target has ≤15 unique values.
        """
        df = _frame(df)
        X, y = _xy(df, features, target)
        if task == "auto":
            task = "classification" if y.nunique() <= 15 and y.dtype != float else "regression"
            # Prefer classification for object/bool
            if y.dtype == object or str(y.dtype) == "bool" or y.nunique() <= 10:
                task = "classification"
            elif np.issubdtype(y.dtype, np.floating) and y.nunique() > 15:
                task = "regression"

        split = ml.train_test_overview(
            df,
            features,
            target,
            test_size=test_size,
            random_state=random_state,
            stratify=(task == "classification"),
        )

        if task == "classification":
            model = DecisionTreeClassifier(max_depth=max_depth, random_state=random_state)
            model.fit(split["X_train"], split["y_train"])
            pred = model.predict(split["X_test"])
            score_name, score = "accuracy", float(accuracy_score(split["y_test"], pred))
        else:
            model = DecisionTreeRegressor(max_depth=max_depth, random_state=random_state)
            model.fit(split["X_train"], split["y_train"])
            pred = model.predict(split["X_test"])
            score_name, score = "r2", float(r2_score(split["y_test"], pred))

        importances = dict(zip(features, map(float, model.feature_importances_)))
        table = RichTable(
            title=f"Decision Tree ({task}, max_depth={max_depth})",
            header_style="bold blue",
        )
        table.add_column("Feature", style="cyan")
        table.add_column("Importance", justify="right")
        for name, imp in sorted(importances.items(), key=lambda x: -x[1]):
            table.add_row(name, f"{imp:.4f}")
        table.add_row(score_name + " (test)", f"{score:.4f}")
        console.print(table)
        console.print(
            "[dim]Trees capture non-linear splits but overfit if deep; "
            "importances are relative within this fitted tree, not causal ranks.[/dim]"
        )

        return {
            "model": model,
            "task": task,
            "score_name": score_name,
            "score": score,
            "feature_importances": importances,
            "split": split,
            "y_test_pred": pred,
        }

    @staticmethod
    def random_forest_report(
        df,
        features: Sequence[str],
        target: str,
        task: str = "auto",
        n_estimators: int = 100,
        max_depth: Optional[int] = None,
        test_size: float = 0.25,
        random_state: int = 42,
    ) -> Dict[str, Any]:
        """Random forest ensemble with test score and feature importances."""
        df = _frame(df)
        X, y = _xy(df, features, target)
        if task == "auto":
            task = (
                "classification"
                if (y.dtype == object or y.nunique() <= 10)
                else "regression"
            )

        split = ml.train_test_overview(
            df,
            features,
            target,
            test_size=test_size,
            random_state=random_state,
            stratify=(task == "classification"),
        )

        if task == "classification":
            model = RandomForestClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                random_state=random_state,
            )
            model.fit(split["X_train"], split["y_train"])
            pred = model.predict(split["X_test"])
            score_name, score = "accuracy", float(accuracy_score(split["y_test"], pred))
        else:
            model = RandomForestRegressor(
                n_estimators=n_estimators,
                max_depth=max_depth,
                random_state=random_state,
            )
            model.fit(split["X_train"], split["y_train"])
            pred = model.predict(split["X_test"])
            score_name, score = "r2", float(r2_score(split["y_test"], pred))

        importances = dict(zip(features, map(float, model.feature_importances_)))
        table = RichTable(title=f"Random Forest ({task})", header_style="bold blue")
        table.add_column("Feature", style="cyan")
        table.add_column("Importance", justify="right")
        for name, imp in sorted(importances.items(), key=lambda x: -x[1]):
            table.add_row(name, f"{imp:.4f}")
        table.add_row(score_name + " (test)", f"{score:.4f}")
        console.print(table)

        return {
            "model": model,
            "task": task,
            "score_name": score_name,
            "score": score,
            "feature_importances": importances,
            "split": split,
            "y_test_pred": pred,
        }

    @staticmethod
    def kmeans_report(
        df,
        features: Sequence[str],
        n_clusters: int = 3,
        random_state: int = 42,
        scale: bool = True,
    ) -> Dict[str, Any]:
        """
        K-Means clustering with silhouette score and cluster sizes.

        Parameters
        ----------
        scale : bool
            Standardize features before clustering (recommended when units differ).
        """
        df = _frame(df)
        missing = [c for c in features if c not in df.columns]
        if missing:
            raise ValueError(f"Columns not found: {missing}")
        X = df[list(features)].dropna()
        if len(X) < n_clusters:
            raise ValueError("Not enough rows for the requested number of clusters.")

        X_fit = X.values.astype(float)
        scaler = None
        if scale:
            scaler = StandardScaler()
            X_fit = scaler.fit_transform(X_fit)

        model = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
        labels = model.fit_predict(X_fit)
        sil = float(silhouette_score(X_fit, labels)) if n_clusters > 1 and len(X) > n_clusters else float("nan")

        sizes = pd.Series(labels).value_counts().sort_index()
        table = RichTable(title=f"K-Means (k={n_clusters})", header_style="bold blue")
        table.add_column("Cluster", style="cyan")
        table.add_column("Size", justify="right")
        table.add_column("%", justify="right")
        for cid, size in sizes.items():
            table.add_row(str(int(cid)), str(int(size)), f"{100 * size / len(X):.1f}%")
        table.add_row("Silhouette", f"{sil:.4f}" if sil == sil else "—", "")
        console.print(table)
        console.print(
            "[dim]Silhouette ≈1: well-separated clusters; ≈0: overlapping. "
            "k is a modelling choice — try an elbow/silhouette sweep for teaching.[/dim]"
        )

        out = X.copy()
        out["cluster"] = labels
        return {
            "model": model,
            "scaler": scaler,
            "labels": labels,
            "silhouette": sil,
            "cluster_sizes": sizes.to_dict(),
            "assigned": out,
        }
