"""
BizLens Diagnostic Module — Data Quality & Statistical Diagnostics
Version: 2.3.5
"""

import pandas as pd
import numpy as np
import time
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import seaborn as sns
import matplotlib.pyplot as plt
from rich.table import Table as RichTable
from rich.console import Console
from typing import Union, Tuple, List, Dict
from . import ENABLE_PROFILING
from .utils import to_pandas

console = Console()


class diagnostic:
    """
    Data quality checks and diagnostic analytics.
    """

    @staticmethod
    def detect_outliers(series, method: str = 'iqr', contamination: float = 0.1, show_timing: bool = False):
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        df = to_pandas(series)
        if isinstance(series, pd.Series):
            data = series.dropna()
        else:
            data = df.iloc[:, 0].dropna() if len(df.columns) > 0 else pd.Series()

        # Full-series |z| once for display (and for zscore method).
        # Never call stats.zscore on a length-1 array — that always returns nan.
        if len(data) > 1 and np.nanstd(data.values.astype(float)) > 0:
            full_z = np.abs(stats.zscore(data.values.astype(float)))
        else:
            full_z = np.full(len(data), np.nan)
        z_series = pd.Series(full_z, index=data.index)

        if method == 'iqr':
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            outlier_mask = (data < lower) | (data > upper)
        elif method == 'zscore':
            outlier_mask = z_series > 3
            # Treat NaN (constant series) as non-outlier
            outlier_mask = outlier_mask.fillna(False)
        elif method == 'isolation':
            scaler = StandardScaler()
            data_scaled = scaler.fit_transform(data.values.reshape(-1, 1))
            iso = IsolationForest(contamination=contamination, random_state=42)
            predictions = iso.fit_predict(data_scaled)
            outlier_mask = predictions == -1
        else:
            raise ValueError(f"Unknown method: {method}")

        outlier_indices = data[outlier_mask].index.tolist()

        table = RichTable(title=f"Outlier Detection ({method.upper()})", header_style="bold blue")
        table.add_column("Index", style="cyan")
        table.add_column("Value", justify="right", style="red")
        table.add_column("Z-Score", justify="right", style="yellow")

        for idx in outlier_indices[:15]:
            value = data.loc[idx]
            zscore = z_series.loc[idx]
            z_str = "—" if pd.isna(zscore) else f"{float(zscore):.2f}"
            table.add_row(str(idx), f"{float(value):.4f}", z_str)

        console.print(table)
        console.print(f"[bold cyan]Found {len(outlier_indices)} outliers[/bold cyan]")

        if ENABLE_PROFILING or show_timing:
            duration = time.perf_counter() - start
            console.print(f"[dim][Profiling] diagnostic.detect_outliers completed in {duration:.4f}s[/dim]")

        return outlier_indices, table


    @staticmethod
    def normality_test(series, show_timing: bool = False):
        """
        Run Shapiro–Wilk, Anderson–Darling, and a robust KS check.

        Notes
        -----
        KS is applied to *standardized* values vs N(0,1). This avoids brittle
        ``kstest(..., args=(mean, std))`` call paths that break on some
        SciPy/NumPy builds (e.g. ``ndtr()`` signature mismatches).
        """
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        series = pd.Series(to_pandas(series)) if not isinstance(series, pd.Series) else series
        data = series.dropna().astype(float)
        if len(data) < 3:
            raise ValueError("normality_test needs at least 3 non-missing values.")

        # Shapiro is most reliable for n <= 5000; subsample deterministically if larger
        sw_sample = data if len(data) <= 5000 else data.sample(5000, random_state=42)
        sw_stat, sw_p = stats.shapiro(sw_sample)

        ad = stats.anderson(data, dist="norm")
        # Anderson returns critical values at significance levels; index 2 is typically 5%
        ad_crit = float(ad.critical_values[2]) if len(ad.critical_values) > 2 else float("nan")
        ad_sig = float(ad.significance_level[2]) if len(ad.significance_level) > 2 else 5.0
        ad_ok = bool(ad.statistic < ad_crit) if ad_crit == ad_crit else False

        # Standardized KS against standard normal (more portable across SciPy versions)
        std = float(data.std(ddof=1))
        if std == 0 or not np.isfinite(std):
            ks_stat, ks_p = float("nan"), float("nan")
            ks_ok = False
        else:
            z = ((data - data.mean()) / std).to_numpy()
            try:
                ks_stat, ks_p = stats.kstest(z, "norm")
            except TypeError:
                # Fallback: D'Agostino–Pearson if KS backend is incompatible
                try:
                    ks_stat, ks_p = stats.normaltest(data)
                except Exception:
                    ks_stat, ks_p = float("nan"), float("nan")
            ks_ok = bool(ks_p > 0.05) if ks_p == ks_p else False

        table = RichTable(title="Normality Tests", header_style="bold blue")
        table.add_column("Test", style="cyan")
        table.add_column("Statistic", justify="right")
        table.add_column("P-Value / crit.", justify="right")
        table.add_column("Result", style="green")

        table.add_row(
            "Shapiro-Wilk",
            f"{sw_stat:.4f}",
            f"{sw_p:.4f}",
            "✓ Normal" if sw_p > 0.05 else "✗ Not Normal",
        )
        table.add_row(
            "Anderson-Darling",
            f"{ad.statistic:.4f}",
            f"5% crit={ad_crit:.4f}" if ad_crit == ad_crit else "—",
            "✓ Normal" if ad_ok else "✗ Not Normal",
        )
        ks_p_str = f"{ks_p:.4f}" if ks_p == ks_p else "—"
        ks_stat_str = f"{ks_stat:.4f}" if ks_stat == ks_stat else "—"
        table.add_row(
            "Kolmogorov-Smirnov (std.)",
            ks_stat_str,
            ks_p_str,
            "✓ Normal" if ks_ok else "✗ Not Normal",
        )

        console.print(table)
        console.print(
            "[dim]Teaching note: with large n, tiny departures from normality yield small p-values. "
            "Use plots + domain knowledge alongside tests.[/dim]"
        )

        is_normal = sum([sw_p > 0.05, ks_ok, ad_ok]) >= 2

        if ENABLE_PROFILING or show_timing:
            duration = time.perf_counter() - start
            console.print(f"[dim][Profiling] diagnostic.normality_test completed in {duration:.4f}s[/dim]")

        return {
            "is_normal": is_normal,
            "recommendation": "parametric" if is_normal else "non-parametric",
            "shapiro": {"statistic": float(sw_stat), "pvalue": float(sw_p)},
            "anderson": {"statistic": float(ad.statistic), "critical_5pct": ad_crit},
            "ks": {"statistic": float(ks_stat) if ks_stat == ks_stat else None,
                   "pvalue": float(ks_p) if ks_p == ks_p else None},
        }


    @staticmethod
    def correlation_analysis(df, show_timing: bool = False):
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        df = to_pandas(df)
        numeric_df = df.select_dtypes(include=[np.number])

        pearson_corr = numeric_df.corr(method='pearson')

        table = RichTable(title="Correlation Analysis", header_style="bold blue")
        table.add_column("Variable Pair", style="cyan")
        table.add_column("Pearson r", justify="right", style="magenta")
        table.add_column("Strength", style="green")

        for i in range(len(pearson_corr.columns)):
            for j in range(i + 1, len(pearson_corr.columns)):
                col1 = pearson_corr.columns[i]
                col2 = pearson_corr.columns[j]
                corr = pearson_corr.loc[col1, col2]
                if abs(corr) > 0.3:
                    strength = "Strong" if abs(corr) > 0.7 else "Moderate"
                    table.add_row(f"{col1} ↔ {col2}", f"{corr:.3f}", strength)

        console.print(table)

        if ENABLE_PROFILING or show_timing:
            duration = time.perf_counter() - start
            console.print(f"[dim][Profiling] diagnostic.correlation_analysis completed in {duration:.4f}s[/dim]")

        return table, pearson_corr


    @staticmethod
    def missing_value_analysis(df, show_timing: bool = False) -> RichTable:
        if ENABLE_PROFILING or show_timing:
            start = time.perf_counter()

        df = to_pandas(df)

        table = RichTable(title="Missing Value Analysis", header_style="bold blue")
        table.add_column("Column", style="cyan")
        table.add_column("Missing Count", justify="right", style="red")
        table.add_column("Missing %", justify="right", style="yellow")
        table.add_column("Data Type", style="magenta")

        total_rows = len(df)
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            missing_pct = (missing_count / total_rows) * 100
            severity = "🔴 Critical" if missing_pct > 50 else "🟠 High" if missing_pct > 20 else "🟡 Medium" if missing_pct > 5 else "✓ Low"
            table.add_row(col, str(missing_count), f"{missing_pct:.1f}%", str(df[col].dtype))

        console.print(table)

        if ENABLE_PROFILING or show_timing:
            duration = time.perf_counter() - start
            console.print(f"[dim][Profiling] diagnostic.missing_value_analysis completed in {duration:.4f}s[/dim]")

        return table