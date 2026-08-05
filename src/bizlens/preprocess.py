"""
BizLens Preprocessing Module v2.3.6
Creates realistic messy data and provides cleaning pipeline.
Designed to be better than textbook examples.
"""

import pandas as pd
import numpy as np
import time
from rich.console import Console
from . import ENABLE_PROFILING
from .utils import to_pandas
from .quality import quality
from .diagnostic import diagnostic

console = Console()


class preprocess:
    """
    Controlled messy data generation + cleaning tools for teaching real-world workflow.
    """

    @staticmethod
    def make_clean_data(base_df, show_timing: bool = False):
        """Return a guaranteed clean copy."""
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()
        clean = to_pandas(base_df).copy()
        console.print("[green]✅ Created clean baseline dataset[/green]")
        if ENABLE_PROFILING or show_timing:
            console.print(f"[dim][Profiling] preprocess.make_clean_data in {time.perf_counter()-start:.4f}s[/dim]")
        return clean


    @staticmethod
    def add_outliers(df, columns=None, rate=0.05, severity=3.0, show_timing: bool = False):
        """Inject realistic outliers.

        Numeric columns are coerced to float before assignment so integer
        columns (e.g. tips['size']) do not raise on float outlier injection.
        """
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()
        df = to_pandas(df).copy()
        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()
        for col in columns:
            if col not in df.columns:
                continue
            if not pd.api.types.is_numeric_dtype(df[col]):
                continue
            # Coerce to float so mean + noise assignment works on int64/nullable ints
            if not pd.api.types.is_float_dtype(df[col]):
                df[col] = df[col].astype(float)
            mask = np.random.rand(len(df)) < rate
            n_out = int(mask.sum())
            if n_out == 0:
                continue
            mean = df[col].mean()
            std = df[col].std()
            if pd.isna(std) or std == 0:
                std = 1.0
            df.loc[mask, col] = mean + severity * std * np.random.randn(n_out)
        console.print(f"[yellow]⚠️ Injected outliers in {len(columns)} columns ({rate*100:.1f}% rate)[/yellow]")
        if ENABLE_PROFILING or show_timing:
            console.print(f"[dim][Profiling] preprocess.add_outliers completed in {time.perf_counter()-start:.4f}s[/dim]")
        return df


    @staticmethod
    def add_duplicates(df, rate=0.03, show_timing: bool = False):
        """Inject duplicate rows."""
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()
        df = to_pandas(df).copy()
        n_duplicates = int(len(df) * rate)
        duplicates = df.sample(n_duplicates, replace=True)
        df = pd.concat([df, duplicates], ignore_index=True)
        console.print(f"[yellow]⚠️ Injected {n_duplicates} duplicate rows ({rate*100:.1f}% rate)[/yellow]")
        if ENABLE_PROFILING or show_timing:
            console.print(f"[dim][Profiling] preprocess.add_duplicates completed in {time.perf_counter()-start:.4f}s[/dim]")
        return df


    @staticmethod
    def add_missing_values(df, rate=0.08, columns=None, show_timing: bool = False):
        """Inject missing values."""
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()
        df = to_pandas(df).copy()
        if columns is None:
            columns = df.columns.tolist()
        for col in columns:
            if col in df.columns:
                mask = np.random.rand(len(df)) < rate
                df.loc[mask, col] = np.nan
        console.print(f"[yellow]⚠️ Injected missing values ({rate*100:.1f}% rate)[/yellow]")
        if ENABLE_PROFILING or show_timing:
            console.print(f"[dim][Profiling] preprocess.add_missing_values completed in {time.perf_counter()-start:.4f}s[/dim]")
        return df


    @staticmethod
    def encode_categorical(
        df,
        columns=None,
        drop_first: bool = True,
        prefix_sep: str = "_",
        show_timing: bool = False,
    ):
        """
        One-hot encode categorical columns so models can use them as numbers.

        Self-paced teaching note
        ------------------------
        Algorithms like linear/logistic regression and trees-in-sklearn need
        **numeric** inputs. A value like ``day="Sat"`` is a *label*, not a
        quantity. One-hot encoding creates columns such as ``day_Sat`` with
        0/1 flags ("is this Saturday?").

        Parameters
        ----------
        columns : list or None
            Columns to encode. Default: all object/category columns.
        drop_first : bool
            Drop one dummy per feature to reduce collinearity (recommended for
            linear/logistic models).

        Returns
        -------
        encoded : DataFrame
        info : dict
            ``{"encoded_columns": [...], "new_columns": [...], "mapping_notes": str}``
        """
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        out = to_pandas(df).copy()
        if columns is None:
            columns = out.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
        columns = [c for c in columns if c in out.columns]
        if not columns:
            console.print(
                "[yellow]⚠️ No categorical columns to encode "
                "(object/category/bool). Returning a copy unchanged.[/yellow]"
            )
            return out, {"encoded_columns": [], "new_columns": [], "mapping_notes": "none"}

        before_cols = set(out.columns)
        # Show level counts so learners see what will expand
        from rich.table import Table as RichTable

        preview = RichTable(title="Categorical encoding plan", header_style="bold blue")
        preview.add_column("Column", style="cyan")
        preview.add_column("Type")
        preview.add_column("# levels", justify="right")
        preview.add_column("Example levels")
        for c in columns:
            levels = out[c].dropna().astype(str).unique().tolist()
            preview.add_row(
                c,
                str(out[c].dtype),
                str(len(levels)),
                ", ".join(levels[:5]) + ("…" if len(levels) > 5 else ""),
            )
        console.print(preview)
        console.print(
            "[dim]Why encode? 'Sat' is a category name — models need numbers. "
            "day_Sat=1 means 'this row is Saturday'; day_Sat=0 means 'not Saturday'.[/dim]"
        )

        out = pd.get_dummies(
            out,
            columns=columns,
            drop_first=drop_first,
            prefix_sep=prefix_sep,
            dtype=float,
        )
        new_cols = sorted(set(out.columns) - before_cols)
        console.print(
            f"[green]✅ Encoded {len(columns)} column(s) → "
            f"{len(new_cols)} dummy feature(s)"
            f"{' (drop_first=True)' if drop_first else ''}[/green]"
        )
        if new_cols:
            console.print(f"[dim]New columns: {new_cols[:12]}{'…' if len(new_cols) > 12 else ''}[/dim]")

        if ENABLE_PROFILING or show_timing:
            console.print(
                f"[dim][Profiling] preprocess.encode_categorical "
                f"in {time.perf_counter() - start:.4f}s[/dim]"
            )

        info = {
            "encoded_columns": columns,
            "new_columns": new_cols,
            "drop_first": drop_first,
            "mapping_notes": (
                "One-hot dummies: 1 = level present, 0 = absent. "
                "Baseline level omitted when drop_first=True."
            ),
        }
        return out, info

    @staticmethod
    def make_messy_data(clean_df, outlier_rate=0.05, duplicate_rate=0.03, missing_rate=0.08, show_timing: bool = False):
        """One-command function to create realistic messy data for teaching."""
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        messy = to_pandas(clean_df).copy()
        messy = preprocess.add_outliers(messy, rate=outlier_rate)
        messy = preprocess.add_duplicates(messy, rate=duplicate_rate)
        messy = preprocess.add_missing_values(messy, rate=missing_rate)

        console.print(f"[bold yellow]📦 Created messy dataset with realistic issues — ready for preprocessing practice![/bold yellow]")

        if ENABLE_PROFILING or show_timing:
            console.print(f"[dim][Profiling] preprocess.make_messy_data completed in {time.perf_counter()-start:.4f}s[/dim]")

        return messy


    @staticmethod
    def clean_data(df, show_timing: bool = False):
        """Full automated cleaning pipeline with educational reports."""
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        df = to_pandas(df).copy()

        console.print("[bold cyan]🧹 Starting Data Cleaning Pipeline[/bold cyan]")

        quality.data_profile(df)

        # Remove duplicates
        before = len(df)
        df = df.drop_duplicates()
        console.print(f"[green]✓ Removed {before - len(df)} duplicate rows[/green]")

        # Simple median imputation for teaching
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if df[col].isnull().sum() > 0:
                df[col] = df[col].fillna(df[col].median())
                console.print(f"[green]✓ Imputed missing values in {col} with median[/green]")

        quality.data_profile(df)

        if ENABLE_PROFILING or show_timing:
            duration = time.perf_counter() - start
            console.print(f"[dim][Profiling] preprocess.clean_data completed in {duration:.4f}s[/dim]")

        console.print("[bold green]✅ Data is now clean and ready for analysis![/bold green]")
        return df