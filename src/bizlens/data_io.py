"""
BizLens data I/O — load teaching data from package files, URLs, Excel, or Google Sheets.

Version: 2.3.7

Design goals
------------
* Keep **data loading separate from analysis code** in notebooks.
* Prefer **open / free sources** (bundled CSV, public URLs, published sheets).
* Document every step so self-paced learners know what is happening.
* Fail with plain-English hints (not only raw stack traces).

Standard notebook pattern
-------------------------
1. Choose a source (bundled name, HTTPS URL, Excel path, or public Google Sheet).
2. Load with one of the helpers below.
3. Print shape + head + ``data_source_info`` / license notes.
4. Only then run exploratory / descriptive / predictive cells.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any, Dict, Optional, Union
from urllib.parse import urlparse

import pandas as pd
from rich.console import Console
from rich.table import Table as RichTable

console = Console()

# Public raw mirrors for popular open teaching tables (same content as seaborn-data).
PUBLIC_CSV_URLS = {
    "tips": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/tips.csv",
    "titanic": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/titanic.csv",
    "penguins": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv",
    "diamonds": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/diamonds.csv",
    "mpg": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/mpg.csv",
    "iris": "https://raw.githubusercontent.com/mwaskom/seaborn-data/master/iris.csv",
}


def _find_bundled_csv(name: str) -> Optional[Path]:
    """Locate a CSV shipped inside the package or repo ``data/`` folder."""
    key = name if name.endswith(".csv") else f"{name}.csv"
    key = key.replace("-", "_")
    candidates = []
    try:
        from importlib import resources

        candidates.append(Path(str(resources.files("bizlens") / "data" / key)))
    except Exception:
        pass
    here = Path(__file__).resolve()
    candidates.append(here.parent / "data" / key)
    candidates.append(here.parents[2] / "data" / key)
    for p in candidates:
        if p.is_file():
            return p
    return None


def load_csv(
    source: Union[str, Path],
    *,
    description: str = "",
    show_preview: bool = True,
    **read_csv_kwargs: Any,
) -> pd.DataFrame:
    """
    Load a CSV from a local path, package bundle name, or HTTPS URL.

    Parameters
    ----------
    source :
        * Path to a ``.csv`` file, or
        * Bundled short name (``\"tips\"``, ``\"penguins\"``, …), or
        * ``https://...`` URL to a CSV.
    description :
        Optional human label printed for the learner (e.g. \"Restaurant tips\").
    show_preview :
        If True, print shape and first rows summary.
    **read_csv_kwargs :
        Forwarded to ``pandas.read_csv`` (sep, encoding, …).

    Returns
    -------
    pandas.DataFrame
    """
    src = str(source).strip()
    label = description or src
    console.print(f"[bold cyan]📥 Loading data:[/bold cyan] {label}")

    # Step 1 — resolve where the bytes come from
    if src.startswith("http://") or src.startswith("https://"):
        console.print("[dim]Step 1: Fetch CSV over HTTPS…[/dim]")
        try:
            df = pd.read_csv(src, **read_csv_kwargs)
            console.print(f"[green]✅ Downloaded from URL[/green] ({urlparse(src).netloc})")
        except Exception as exc:
            raise RuntimeError(
                "⚠️ Could not download CSV from URL.\n"
                f"   URL: {src}\n"
                "   Hints: check network/SSL; try a raw GitHub link "
                "(…/raw.githubusercontent.com/…/file.csv); "
                "or use a bundled name like load_csv('tips').\n"
                f"   Underlying error: {type(exc).__name__}: {exc}"
            ) from exc
    else:
        path = Path(src)
        if not path.is_file():
            # try bundled short name
            bundled = _find_bundled_csv(Path(src).stem)
            if bundled is None:
                raise FileNotFoundError(
                    f"⚠️ File not found: {src}\n"
                    "   Hints: pass a full path, a https URL, or a bundled name "
                    f"({', '.join(PUBLIC_CSV_URLS)})."
                )
            path = bundled
            console.print(f"[dim]Step 1: Read bundled package file → {path.name}[/dim]")
        else:
            console.print(f"[dim]Step 1: Read local file → {path}[/dim]")
        df = pd.read_csv(path, **read_csv_kwargs)
        console.print("[green]✅ Loaded CSV[/green]")

    # Step 2 — basic structure for the learner
    if show_preview:
        _preview_frame(df, title=label)
    return df


def load_excel(
    source: Union[str, Path],
    sheet_name: Union[str, int] = 0,
    *,
    description: str = "",
    show_preview: bool = True,
    **read_excel_kwargs: Any,
) -> pd.DataFrame:
    """
    Load an Excel workbook (``.xlsx`` / ``.xls``) from path or HTTPS URL.

    Requires ``openpyxl`` for modern ``.xlsx`` files::

        %pip install openpyxl
    """
    src = str(source).strip()
    label = description or src
    console.print(f"[bold cyan]📥 Loading Excel:[/bold cyan] {label}")
    console.print(f"[dim]Step 1: Read sheet={sheet_name!r}…[/dim]")
    try:
        df = pd.read_excel(src, sheet_name=sheet_name, **read_excel_kwargs)
    except ImportError as exc:
        raise ImportError(
            "⚠️ Excel support needs openpyxl.\n"
            "   Run:  %pip install openpyxl\n"
            "   Then re-run this cell."
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            f"⚠️ Could not read Excel source: {src}\n"
            "   Hints: use a local .xlsx path or a direct download URL "
            "(not a Google Drive 'view' link).\n"
            f"   Underlying error: {type(exc).__name__}: {exc}"
        ) from exc
    console.print("[green]✅ Loaded Excel sheet[/green]")
    if show_preview:
        _preview_frame(df, title=label)
    return df


def load_google_sheet(
    sheet_id_or_url: str,
    gid: Union[str, int] = 0,
    *,
    description: str = "",
    show_preview: bool = True,
) -> pd.DataFrame:
    """
    Load a **public** Google Sheet as CSV (no Google account required).

    How sharing works
    -----------------
    1. In Google Sheets: Share → General access → **Anyone with the link** (Viewer).
    2. Copy the browser URL, or just the long spreadsheet id.
    3. Call this helper — we convert it to Google's CSV export endpoint.

    Parameters
    ----------
    sheet_id_or_url :
        Full sheet URL or bare spreadsheet id.
    gid :
        Worksheet tab id (0 = first tab). Visible in the sheet URL as ``gid=...``.
    """
    raw = sheet_id_or_url.strip()
    # Extract spreadsheet id
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", raw)
    sheet_id = m.group(1) if m else raw.split("/")[0]
    if not re.fullmatch(r"[a-zA-Z0-9-_]+", sheet_id):
        raise ValueError(
            "⚠️ Could not parse Google Sheet id.\n"
            "   Paste either the full URL or the id between /d/ and /edit."
        )
    export = (
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export"
        f"?format=csv&gid={gid}"
    )
    console.print(f"[bold cyan]📥 Loading public Google Sheet[/bold cyan] (gid={gid})")
    console.print(
        "[dim]Step 1: Sheet must be shared as 'Anyone with the link' (Viewer).[/dim]"
    )
    console.print(f"[dim]Step 2: CSV export URL → …/d/{sheet_id[:8]}…/export?format=csv[/dim]")
    try:
        df = pd.read_csv(export)
    except Exception as exc:
        raise RuntimeError(
            "⚠️ Google Sheet download failed.\n"
            "   Checklist:\n"
            "   • Share → Anyone with the link → Viewer\n"
            "   • Correct gid for the tab\n"
            "   • Network allows docs.google.com\n"
            f"   Underlying error: {type(exc).__name__}: {exc}"
        ) from exc
    console.print("[green]✅ Loaded Google Sheet as CSV[/green]")
    if show_preview:
        _preview_frame(df, title=description or f"Google Sheet {sheet_id[:8]}…")
    return df


def load_open_dataset(
    name: str,
    *,
    prefer: str = "bundled",
    show_preview: bool = True,
) -> pd.DataFrame:
    """
    Load a well-known open teaching dataset by short name.

    Resolution order when ``prefer='bundled'`` (default):
    1. Package/repo ``data/<name>.csv`` (offline, reliable)
    2. Public GitHub raw URL (seaborn-data mirror)
    3. ``bizlens.load_dataset`` / seaborn fallback

    Examples
    --------
    >>> df = load_open_dataset("tips")
    >>> df = load_open_dataset("penguins")
    """
    key = name.strip().lower().replace("-", "_")
    console.print(f"[bold cyan]📚 Open dataset:[/bold cyan] {key} (prefer={prefer})")

    if prefer == "bundled":
        path = _find_bundled_csv(key)
        if path is not None:
            console.print(f"[dim]Using offline bundle → {path.name}[/dim]")
            df = pd.read_csv(path)
            console.print("[green]✅ Loaded from package data (no network)[/green]")
            if show_preview:
                _preview_frame(df, title=key)
            return df
        console.print("[yellow]Bundle miss — trying public URL…[/yellow]")

    if key in PUBLIC_CSV_URLS:
        try:
            return load_csv(
                PUBLIC_CSV_URLS[key],
                description=f"{key} (public seaborn-data mirror)",
                show_preview=show_preview,
            )
        except Exception as exc:
            console.print(f"[yellow]URL load failed ({exc}); trying seaborn…[/yellow]")

    # Final fallback
    from .datasets import load_dataset

    df = load_dataset(key)
    if show_preview:
        _preview_frame(df, title=key)
    return df


def data_dictionary(df: pd.DataFrame, descriptions: Optional[Dict[str, str]] = None) -> RichTable:
    """
    Print a data dictionary: column, dtype, non-null count, sample values.

    Parameters
    ----------
    descriptions :
        Optional map of column → plain-English meaning.
    """
    descriptions = descriptions or {}
    table = RichTable(title="Data dictionary", header_style="bold blue")
    table.add_column("Column", style="cyan")
    table.add_column("Dtype")
    table.add_column("Non-null", justify="right")
    table.add_column("Unique", justify="right")
    table.add_column("Example values")
    table.add_column("Description")
    n = len(df)
    for col in df.columns:
        s = df[col]
        ex = s.dropna().astype(str).unique()[:3].tolist()
        table.add_row(
            str(col),
            str(s.dtype),
            f"{s.notna().sum()}/{n}",
            str(s.nunique(dropna=True)),
            ", ".join(ex),
            descriptions.get(col, ""),
        )
    console.print(table)
    return table


def _preview_frame(df: pd.DataFrame, title: str = "Dataset") -> None:
    table = RichTable(title=f"Loaded: {title}", header_style="bold blue")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")
    table.add_row("Rows", str(len(df)))
    table.add_row("Columns", str(df.shape[1]))
    table.add_row("Column names", ", ".join(map(str, df.columns[:12]))
                  + ("…" if df.shape[1] > 12 else ""))
    mem = df.memory_usage(deep=True).sum() / 1024
    table.add_row("Approx. memory", f"{mem:.1f} KB")
    console.print(table)
    console.print("[dim]First rows:[/dim]")
    console.print(df.head())
