"""
BizLens data I/O — load teaching data from package files, URLs, Excel, or Google Sheets.

Version: 2.3.8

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


# ---------------------------------------------------------------------------
# Textbook / homework contract: CONFIG roles, schema, templates, Excel export
# ---------------------------------------------------------------------------

# Standard problem types → required roles (analysis cells use roles, not raw headers)
PROBLEM_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "regression": {
        "required_roles": ["y", "x"],  # x is list
        "description": "Numeric outcome y and one or more predictors x",
        "template": "template_regression.csv",
    },
    "classification": {
        "required_roles": ["y", "x"],
        "description": "Label y (binary/multiclass) and predictors x",
        "template": "template_classification.csv",
    },
    "association": {
        "required_roles": ["row", "col"],
        "description": "Two categorical columns for contingency / chi-square",
        "template": "template_association.csv",
    },
    "event_log": {
        "required_roles": ["case_id", "activity", "timestamp"],
        "description": "Process-mining event log",
        "template": "template_event_log.csv",
    },
    "conjoint": {
        "required_roles": ["y", "attributes"],
        "description": "Preference rating y plus attribute columns",
        "template": "template_conjoint.csv",
    },
}


def apply_column_map(df: pd.DataFrame, rename: Dict[str, str]) -> pd.DataFrame:
    """
    Rename textbook/source headers to analysis names.

    Example
    -------
    >>> df = apply_column_map(df, {"ExamScore": "y", "Hours": "hours_study"})
    """
    out = df.copy()
    missing = [k for k in rename if k not in out.columns]
    if missing:
        raise KeyError(
            f"⚠️ Cannot rename — source columns not found: {missing}. "
            f"Available: {list(out.columns)}"
        )
    out = out.rename(columns=rename)
    console.print(f"[green]✅ Renamed columns:[/green] {rename}")
    return out


def validate_schema(
    df: pd.DataFrame,
    *,
    required: Optional[list] = None,
    y: Optional[str] = None,
    x: Optional[list] = None,
    group: Optional[str] = None,
    row: Optional[str] = None,
    col: Optional[str] = None,
    case_id: Optional[str] = None,
    activity: Optional[str] = None,
    timestamp: Optional[str] = None,
    problem_type: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Check that ``df`` has the columns needed for the next analysis cells.

    Call this at the **end of the DATA cell** so textbook swaps fail fast
    with a plain-English message.

    Parameters
    ----------
    required :
        Explicit list of column names that must exist.
    y, x, group, row, col, case_id, activity, timestamp :
        Role bindings used by notebooks (analysis cells read these names).
    problem_type :
        One of ``PROBLEM_SCHEMAS`` keys — used only for messaging.

    Returns
    -------
    dict with keys ``ok``, ``roles``, ``missing``
    """
    cols = set(map(str, df.columns))
    needed: list = list(required or [])
    roles: Dict[str, Any] = {}

    if y is not None:
        needed.append(y)
        roles["y"] = y
    if x:
        needed.extend(list(x))
        roles["x"] = list(x)
    if group is not None:
        needed.append(group)
        roles["group"] = group
    if row is not None:
        needed.append(row)
        roles["row"] = row
    if col is not None:
        needed.append(col)
        roles["col"] = col
    if case_id is not None:
        needed.append(case_id)
        roles["case_id"] = case_id
    if activity is not None:
        needed.append(activity)
        roles["activity"] = activity
    if timestamp is not None:
        needed.append(timestamp)
        roles["timestamp"] = timestamp

    # unique preserve order
    seen = set()
    ordered = []
    for c in needed:
        if c not in seen:
            seen.add(c)
            ordered.append(c)

    missing = [c for c in ordered if c not in cols]
    table = RichTable(title="Schema check (DATA → analysis contract)", header_style="bold blue")
    table.add_column("Role / column", style="cyan")
    table.add_column("Status")
    for c in ordered:
        table.add_row(str(c), "✓ present" if c in cols else "✗ MISSING")
    if problem_type:
        table.add_row("problem_type", str(problem_type))
    console.print(table)

    if missing:
        hint = (
            f"⚠️ Schema check failed — missing columns: {missing}\n"
            f"   Available columns: {list(df.columns)}\n"
            "   Fix in the DATA/CONFIG cell:\n"
            "   • Rename textbook headers with apply_column_map(...), or\n"
            "   • Change CONFIG role strings (Y, X, …) to match your file, or\n"
            "   • Start from templates/ (see list_templates())."
        )
        raise ValueError(hint)

    console.print("[green]✅ Schema OK — analysis cells may use these roles.[/green]")
    return {"ok": True, "roles": roles, "missing": [], "columns": list(df.columns)}


def export_excel(
    df: pd.DataFrame,
    path: Union[str, Path],
    sheet_name: str = "data",
    *,
    index: bool = False,
) -> Path:
    """
    Export a DataFrame to ``.xlsx`` (values only — not live statistical formulas).

    Requires ``openpyxl``. Creates parent folders if needed.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        df.to_excel(path, sheet_name=sheet_name, index=index)
    except ImportError as exc:
        raise ImportError(
            "⚠️ Excel export needs openpyxl. Run:  %pip install openpyxl"
        ) from exc
    console.print(
        f"[green]✅ Exported Excel[/green] → {path}  "
        f"({len(df)} rows × {df.shape[1]} cols, sheet={sheet_name!r})"
    )
    console.print(
        "[dim]Note: this file stores values/tables, not live OLS/logistic equations. "
        "For full methods + narrative, export the notebook to PDF/HTML.[/dim]"
    )
    return path


def export_results_workbook(
    path: Union[str, Path],
    sheets: Dict[str, pd.DataFrame],
    *,
    meta: Optional[Dict[str, Any]] = None,
) -> Path:
    """
    Multi-sheet workbook for homework submission: data + results tables.

    Parameters
    ----------
    sheets :
        Map of sheet_name → DataFrame (e.g. ``{"data": df, "coefficients": coef_df}``).
    meta :
        Optional key/value pairs written to a ``_meta`` sheet (problem id, n, notes).

    Notes
    -----
    Equations are **not** embedded as Excel formulas. Put formula *text* in a
    markdown/PDF solution if needed for grading.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for name, frame in sheets.items():
                safe = str(name)[:31] or "sheet"
                frame.to_excel(writer, sheet_name=safe, index=False)
            if meta:
                pd.DataFrame(
                    [{"key": k, "value": str(v)} for k, v in meta.items()]
                ).to_excel(writer, sheet_name="_meta", index=False)
    except ImportError as exc:
        raise ImportError(
            "⚠️ Excel export needs openpyxl. Run:  %pip install openpyxl"
        ) from exc
    console.print(f"[green]✅ Results workbook[/green] → {path}  sheets={list(sheets)}")
    return path


def list_templates() -> Dict[str, Path]:
    """
    Locate CSV/Excel templates for textbook-style data submission.

    Search order: package ``templates/``, repo ``templates/``.
    """
    roots = []
    try:
        from importlib import resources

        roots.append(Path(str(resources.files("bizlens") / "templates")))
    except Exception:
        pass
    here = Path(__file__).resolve()
    roots.append(here.parent / "templates")
    roots.append(here.parents[2] / "templates")

    found: Dict[str, Path] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.glob("template_*.*"):
            found[p.name] = p
    table = RichTable(title="BizLens data templates", header_style="bold blue")
    table.add_column("File", style="cyan")
    table.add_column("Path")
    for name, p in sorted(found.items()):
        table.add_row(name, str(p))
    if not found:
        table.add_row("(none found)", "Install package data or clone repo templates/")
    console.print(table)
    console.print(
        "[dim]Fill a template → save CSV/Excel → point CONFIG['source'] at your file "
        "→ run validate_schema → re-run analysis cells.[/dim]"
    )
    return found


def resolve_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize a notebook CONFIG dict and print it for the learner.

    Expected keys (flexible)
    ------------------------
    * ``id``: problem label
    * ``source``: bundled name, path, URL, or dict ``{"type": "csv"|"excel"|"sheet"|"open", ...}``
    * ``y``, ``x`` (list), ``group``, ``row``, ``col``, …
    * ``rename``: optional map from file headers → analysis names
    * ``problem_type``: regression | classification | association | event_log | conjoint
    """
    cfg = dict(config)
    table = RichTable(title="CONFIG (edit this for textbook problems)", header_style="bold blue")
    table.add_column("Key", style="cyan")
    table.add_column("Value")
    for k, v in cfg.items():
        table.add_row(str(k), str(v)[:80])
    console.print(table)
    return cfg


def load_from_config(config: Dict[str, Any], *, show_preview: bool = True) -> pd.DataFrame:
    """
    Load a frame from CONFIG['source'], apply CONFIG['rename'], return df.

    ``source`` may be:
    * str short name → ``load_open_dataset``
    * str path/url ending in .csv → ``load_csv``
    * str path ending in .xlsx → ``load_excel``
    * dict with ``type`` in csv|excel|sheet|open
    """
    cfg = resolve_config(config)
    source = cfg.get("source")
    if source is None:
        raise ValueError("CONFIG must include 'source'")

    if isinstance(source, dict):
        stype = source.get("type", "csv")
        if stype == "open":
            df = load_open_dataset(source["name"], prefer=source.get("prefer", "bundled"),
                                   show_preview=show_preview)
        elif stype == "csv":
            df = load_csv(source["path"], description=cfg.get("id", ""), show_preview=show_preview)
        elif stype == "excel":
            df = load_excel(source["path"], sheet_name=source.get("sheet_name", 0),
                            description=cfg.get("id", ""), show_preview=show_preview)
        elif stype == "sheet":
            df = load_google_sheet(source["id"], gid=source.get("gid", 0),
                                   description=cfg.get("id", ""), show_preview=show_preview)
        else:
            raise ValueError(f"Unknown source type: {stype}")
    else:
        s = str(source)
        if s.endswith((".xlsx", ".xls")):
            df = load_excel(s, description=cfg.get("id", ""), show_preview=show_preview)
        elif s.startswith("http") or s.endswith(".csv") or "/" in s or "\\" in s:
            # path or url
            if Path(s).suffix.lower() in {".xlsx", ".xls"}:
                df = load_excel(s, description=cfg.get("id", ""), show_preview=show_preview)
            elif s.startswith("http") or s.endswith(".csv") or Path(s).is_file():
                if Path(s).is_file() or s.startswith("http") or s.endswith(".csv"):
                    try:
                        df = load_csv(s, description=cfg.get("id", ""), show_preview=show_preview)
                    except FileNotFoundError:
                        df = load_open_dataset(s, show_preview=show_preview)
                else:
                    df = load_open_dataset(s, show_preview=show_preview)
            else:
                df = load_open_dataset(s, show_preview=show_preview)
        else:
            df = load_open_dataset(s, show_preview=show_preview)

    rename = cfg.get("rename") or {}
    if rename:
        df = apply_column_map(df, rename)

    return df
