"""
BizLens Shared Utilities v2.3.7
Central helper functions to avoid code duplication.
"""

import pandas as pd
import numpy as np

try:
    import polars as pl
except ImportError:
    pl = None


def to_pandas(data):
    """
    Convert any input (pandas, polars, list, numpy) to pandas DataFrame/Series.

    Polars conversion prefers ``to_pandas()``; if PyArrow is missing (common on
    minimal installs), falls back to a pure-Python column copy so teaching demos
    still work.
    """
    if isinstance(data, pd.DataFrame):
        return data
    if isinstance(data, pd.Series):
        return data
    if pl and isinstance(data, pl.DataFrame):
        try:
            return data.to_pandas()
        except (ModuleNotFoundError, ImportError):
            # No pyarrow / arrow bridge — slower but dependency-light fallback
            return pd.DataFrame({c: data[c].to_list() for c in data.columns})
    if pl and isinstance(data, pl.Series):
        try:
            return data.to_pandas()
        except (ModuleNotFoundError, ImportError):
            return pd.Series(data.to_list(), name=data.name)
    if isinstance(data, (list, np.ndarray)):
        return pd.Series(data)
    try:
        return pd.DataFrame(data)
    except Exception as exc:
        raise TypeError(f"BizLens: Unsupported data type: {type(data)}") from exc


def get_numeric_columns(df):
    """Return list of numeric columns."""
    return df.select_dtypes(include=[np.number]).columns.tolist()


def get_categorical_columns(df):
    """Return list of categorical columns."""
    return df.select_dtypes(include=['object', 'category']).columns.tolist()