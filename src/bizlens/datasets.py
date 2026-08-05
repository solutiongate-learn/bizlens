"""
BizLens v2.3.7 — Datasets & Event Log Repository
"""

import pandas as pd
import numpy as np
import seaborn as sns
import warnings
import time
from rich.console import Console
from . import ENABLE_PROFILING
from .utils import to_pandas

warnings.filterwarnings("ignore")
console = Console()


def load_dataset(name: str, show_timing: bool = False) -> pd.DataFrame:
    """
    Load a named teaching dataset (offline-first).

    Resolution order
    ----------------
    1. Bundled package CSV under ``bizlens/data/`` (no network)
    2. Special cases (``sales_india_store_revenue``)
    3. seaborn (requires network/cache) as last resort

    Built-in short names include: tips, titanic, penguins, iris,
    sales_india_store_revenue, diabetes_sklearn, breast_cancer_sklearn.
    """
    if ENABLE_PROFILING or show_timing:
        t0 = time.perf_counter()

    key = name.strip().lower().replace("-", "_")
    if key in {"sales_india_store_revenue", "sales_india", "india_sales"}:
        df = load_sales_india_store_revenue()
        if ENABLE_PROFILING or show_timing:
            console.print(
                f"[dim][Profiling] load_dataset in {time.perf_counter() - t0:.4f}s[/dim]"
            )
        return df

    # Offline package CSV (preferred for self-paced / SSL-hostile environments)
    try:
        from .data_io import _find_bundled_csv

        path = _find_bundled_csv(key)
        if path is not None:
            df = pd.read_csv(path)
            console.print(
                f"[green]✅ Loaded '{key}' from package data "
                f"({len(df)} rows, offline)[/green]"
            )
            if ENABLE_PROFILING or show_timing:
                console.print(
                    f"[dim][Profiling] load_dataset in {time.perf_counter() - t0:.4f}s[/dim]"
                )
            return df
    except Exception:
        pass

    try:
        df = sns.load_dataset(name)
        console.print(f"[green]✅ Loaded '{name}' via seaborn ({len(df)} rows)[/green]")
        if ENABLE_PROFILING or show_timing:
            console.print(
                f"[dim][Profiling] load_dataset in {time.perf_counter() - t0:.4f}s[/dim]"
            )
        return df
    except Exception as e:
        console.print(f"[red]Error loading '{name}': {e}[/red]")
        raise


def list_datasets() -> dict:
    """
    Advertise datasets and generators that are actually available.

    Classic names are loaded via seaborn (requires network/cache on first use).
    ``sales_india_store_revenue`` is a bundled teaching CSV (always offline).
    """
    return {
        "Classic Datasets (seaborn)": [
            "tips",
            "iris",
            "titanic",
            "penguins",
            "diamonds",
            "mpg",
            "flights",
        ],
        "Bundled teaching cases": [
            "sales_india_store_revenue",  # load_dataset("sales_india_store_revenue")
        ],
        "Process Mining Event Logs": [
            "generate_hr_onboarding_event_log()",
            "generate_healthcare_event_log()",
            "generate_manufacturing_event_log()",
            "generate_tech_support_event_log()",
            "generate_clean_ecommerce_data()",
        ],
        "Helpers": [
            "bizlens.utils.to_pandas(df)",
        ],
    }


# Explicit licensing for self-paced learners (also printed by data_source_info)
DATA_SOURCES = {
    "tips": {
        "origin": "seaborn / mwaskom seaborn-data",
        "license": "BSD-compatible teaching data (see seaborn-data repo)",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Classic restaurant tips sample; free for teaching and research demos.",
    },
    "titanic": {
        "origin": "seaborn / public Titanic passenger records (curated)",
        "license": "Public historical data via seaborn-data",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Historical disaster data; use for teaching association/classification.",
    },
    "penguins": {
        "origin": "Palmer Penguins via seaborn-data",
        "license": "CC0 (Palmer Station data products; see seaborn-data)",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Biological measurements; great for clustering/PCA demos.",
    },
    "iris": {
        "origin": "Fisher iris via seaborn-data",
        "license": "Public domain / teaching classic",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Classic multivariate dataset.",
    },
    "diamonds": {
        "origin": "seaborn-data diamonds sample",
        "license": "See seaborn-data repository",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Price vs carat style regressions.",
    },
    "mpg": {
        "origin": "seaborn-data / UCI Auto MPG lineage",
        "license": "See seaborn-data / UCI notices",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Fuel economy teaching set.",
    },
    "flights": {
        "origin": "seaborn-data flights",
        "license": "See seaborn-data repository",
        "url": "https://github.com/mwaskom/seaborn-data",
        "note": "Small time-series style table.",
    },
    "sales_india_store_revenue": {
        "origin": "Original BizLens teaching case (Solution Gate Learn)",
        "license": "CC0 1.0 (public domain dedication) — free to reuse",
        "url": "https://github.com/solutiongate-learn/bizlens",
        "note": "Synthetic but realistic ₹ Lakh retail drivers; fixed seed CSV.",
    },
    "diabetes_sklearn": {
        "origin": "scikit-learn load_diabetes (Efron et al. disease progression)",
        "license": "Bundled via scikit-learn; free for teaching/research",
        "url": "https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_diabetes.html",
        "note": "Numeric regression features; good predictive demo.",
    },
    "breast_cancer_sklearn": {
        "origin": "scikit-learn load_breast_cancer (UCI Wisconsin)",
        "license": "Open UCI-derived via scikit-learn",
        "url": "https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_breast_cancer.html",
        "note": "Binary classification on cell measurements.",
    },
    "process_generators": {
        "origin": "BizLens synthetic event-log generators",
        "license": "CC0 1.0 — activity names are generic, not third-party IP",
        "url": "https://github.com/solutiongate-learn/bizlens",
        "note": "HR, healthcare, manufacturing, tech support, e-commerce simulations.",
    },
}


def data_source_info(name: str = None) -> dict:
    """
    Print licensing / origin for teaching datasets (self-paced transparency).

    Parameters
    ----------
    name : str or None
        Dataset key (e.g. ``\"tips\"``) or None to show all known entries.
    """
    from rich.table import Table as RichTable

    table = RichTable(title="BizLens data sources & licensing", header_style="bold blue")
    table.add_column("Dataset", style="cyan")
    table.add_column("Origin")
    table.add_column("License")
    table.add_column("Notes")

    if name is None:
        items = DATA_SOURCES.items()
    else:
        key = name.strip().lower().replace("-", "_")
        if key not in DATA_SOURCES:
            # fuzzy: process generators
            if "generate" in key or key in {
                "hr", "healthcare", "manufacturing", "ecommerce", "event_log"
            }:
                key = "process_generators"
            elif key not in DATA_SOURCES:
                console.print(
                    f"[yellow]No license card for '{name}'. "
                    f"Known keys: {list(DATA_SOURCES)}[/yellow]"
                )
                return {}
        items = [(key, DATA_SOURCES[key])]

    out = {}
    for key, meta in items:
        table.add_row(key, meta["origin"], meta["license"], meta["note"])
        out[key] = meta
    console.print(table)
    console.print(
        "[dim]Conscientious reuse: prefer citing the URL above in coursework. "
        "Seaborn tables: https://github.com/mwaskom/seaborn-data[/dim]"
    )
    return out


def load_sales_india_store_revenue() -> pd.DataFrame:
    """
    Fixed Indian retail teaching case (₹ Lakh units, positive revenue).

    Columns: AdSpend_Lakh, PriceIndex, SalesStaff, PromoDays, Revenue_Lakh.
    Used by Regression Explorer-aligned notebooks; seed-stable CSV in package data.
    """
    from importlib import resources
    from pathlib import Path

    # Prefer package data; fall back to repo data/ for editable installs
    candidates = []
    try:
        pkg = resources.files("bizlens") / "data" / "sales_india_store_revenue.csv"
        candidates.append(Path(str(pkg)))
    except Exception:
        pass
    here = Path(__file__).resolve()
    candidates.append(here.parent / "data" / "sales_india_store_revenue.csv")
    candidates.append(here.parents[2] / "data" / "sales_india_store_revenue.csv")

    for path in candidates:
        if path.is_file():
            df = pd.read_csv(path)
            console.print(
                f"[green]✅ Loaded sales_india_store_revenue ({len(df)} rows)[/green]"
            )
            return df
    raise FileNotFoundError(
        "sales_india_store_revenue.csv not found. Reinstall bizlens or check data/."
    )


def _simulate_process(process_def, n_cases, start_date='2023-01-01', seed=42):
    np.random.seed(seed)
    data = []
    base_time = pd.to_datetime(start_date)
    case_ids = [f"CASE_{i:04d}" for i in range(1, n_cases + 1)]
    
    for cid in case_ids:
        current_time = base_time + pd.Timedelta(seconds=np.random.randint(0, 30*24*3600))
        for act in process_def:
            if np.random.rand() > act.get('prob', 1.0): continue
            data.append({
                'case_id': cid,
                'activity': act['name'],
                'timestamp': current_time,
                'resource': np.random.choice(act.get('resources', ['System']))
            })
            current_time += pd.Timedelta(minutes=np.random.gamma(act.get('dur_shape', 2), act.get('dur_scale', 60)))
    return pd.DataFrame(data).sort_values('timestamp').reset_index(drop=True)

def generate_hr_onboarding_event_log(n_cases: int = 500, seed: int = 42, show_timing: bool = False) -> pd.DataFrame:
    if ENABLE_PROFILING or show_timing: t0 = time.perf_counter()
    process = [
        {'name': 'Application Received', 'prob': 1.0, 'resources': ['System']},
        {'name': 'Screening', 'prob': 1.0, 'resources': ['HR_Alice', 'HR_Bob'], 'dur_scale': 1440},
        {'name': 'Interview 1', 'prob': 0.7, 'resources': ['Mgr_X', 'Mgr_Y'], 'dur_scale': 2880},
        {'name': 'Interview 2', 'prob': 0.4, 'resources': ['Dir_Z']},
        {'name': 'Offer Extended', 'prob': 0.2, 'resources': ['HR_Alice', 'HR_Bob'], 'dur_scale': 120},
        {'name': 'Offer Accepted', 'prob': 0.18},
        {'name': 'Onboarding Completed', 'prob': 0.17, 'dur_scale': 4320}
    ]
    df = _simulate_process(process, n_cases, seed=seed)
    console.print(f"[green]✅ Generated HR Onboarding log ({len(df)} events)[/green]")
    if ENABLE_PROFILING or show_timing: console.print(f"[dim][Profiling] in {time.perf_counter()-t0:.4f}s[/dim]")
    return df

def generate_healthcare_event_log(n_cases: int = 500, seed: int = 42, show_timing: bool = False) -> pd.DataFrame:
    if ENABLE_PROFILING or show_timing: t0 = time.perf_counter()
    process = [
        {'name': 'Registration', 'prob': 1.0, 'resources': ['Receptionist']},
        {'name': 'Triage', 'prob': 1.0, 'resources': ['Nurse'], 'dur_scale': 30},
        {'name': 'Doctor Consultation', 'prob': 0.95, 'resources': ['Dr_Smith', 'Dr_Jones'], 'dur_scale': 60},
        {'name': 'X-Ray', 'prob': 0.4, 'resources': ['Radiology']},
        {'name': 'Blood Test', 'prob': 0.6, 'resources': ['Lab'], 'dur_scale': 120},
        {'name': 'Prescription', 'prob': 0.8, 'resources': ['Dr_Smith', 'Dr_Jones']},
        {'name': 'Discharge', 'prob': 1.0, 'resources': ['Receptionist'], 'dur_scale': 15}
    ]
    df = _simulate_process(process, n_cases, seed=seed)
    console.print(f"[green]✅ Generated Healthcare log ({len(df)} events)[/green]")
    if ENABLE_PROFILING or show_timing: console.print(f"[dim][Profiling] in {time.perf_counter()-t0:.4f}s[/dim]")
    return df

def generate_manufacturing_event_log(n_cases: int = 500, seed: int = 42, show_timing: bool = False) -> pd.DataFrame:
    if ENABLE_PROFILING or show_timing: t0 = time.perf_counter()
    process = [
        {'name': 'Order Received', 'prob': 1.0, 'resources': ['System']},
        {'name': 'Material Gathered', 'prob': 1.0, 'resources': ['Warehouse'], 'dur_scale': 240},
        {'name': 'Assembly', 'prob': 1.0, 'resources': ['Line_1', 'Line_2'], 'dur_scale': 480},
        {'name': 'Quality Check', 'prob': 1.0, 'resources': ['QC_Team'], 'dur_scale': 60},
        {'name': 'Rework', 'prob': 0.15, 'resources': ['Line_1', 'Line_2'], 'dur_scale': 240},
        {'name': 'Packaging', 'prob': 1.0, 'resources': ['Shipping_Dept'], 'dur_scale': 30},
        {'name': 'Dispatched', 'prob': 1.0, 'resources': ['Logistics']}
    ]
    df = _simulate_process(process, n_cases, seed=seed)
    console.print(f"[green]✅ Generated Manufacturing log ({len(df)} events)[/green]")
    if ENABLE_PROFILING or show_timing: console.print(f"[dim][Profiling] in {time.perf_counter()-t0:.4f}s[/dim]")
    return df

def generate_tech_support_event_log(n_cases: int = 500, seed: int = 42, show_timing: bool = False) -> pd.DataFrame:
    if ENABLE_PROFILING or show_timing: t0 = time.perf_counter()
    process = [
        {'name': 'Ticket Created', 'prob': 1.0, 'resources': ['System']},
        {'name': 'Assigned L1', 'prob': 1.0, 'resources': ['L1_Agent'], 'dur_scale': 15},
        {'name': 'L1 Investigation', 'prob': 1.0, 'resources': ['L1_Agent'], 'dur_scale': 60},
        {'name': 'Escalated to L2', 'prob': 0.3, 'resources': ['L2_Expert'], 'dur_scale': 120},
        {'name': 'L2 Investigation', 'prob': 0.3, 'resources': ['L2_Expert'], 'dur_scale': 240},
        {'name': 'Waiting for Customer', 'prob': 0.4, 'resources': ['System'], 'dur_scale': 1440},
        {'name': 'Resolved', 'prob': 0.95, 'resources': ['L1_Agent', 'L2_Expert']},
        {'name': 'Ticket Closed', 'prob': 1.0, 'resources': ['System'], 'dur_scale': 10}
    ]
    df = _simulate_process(process, n_cases, seed=seed)
    console.print(f"[green]✅ Generated Tech Support log ({len(df)} events)[/green]")
    if ENABLE_PROFILING or show_timing: console.print(f"[dim][Profiling] in {time.perf_counter()-t0:.4f}s[/dim]")
    return df

def generate_clean_ecommerce_data(n_rows: int = 10000, completion_rate: float = 0.85, include_web_data: bool = True, seed: int = 42, show_timing: bool = False) -> pd.DataFrame:
    if ENABLE_PROFILING or show_timing: t0 = time.perf_counter()
    np.random.seed(seed)
    n_cases = max(1, n_rows // 6)
    process = [
        {'name': 'Visit Homepage', 'prob': 1.0, 'resources': ['Web_Server']},
        {'name': 'Search Product', 'prob': 0.9, 'dur_scale': 5, 'resources': ['Search_Engine']},
        {'name': 'View Product Detail', 'prob': 0.8, 'dur_scale': 10, 'resources': ['Web_Server']},
        {'name': 'Add to Cart', 'prob': 0.6, 'dur_scale': 15, 'resources': ['Cart_Service']},
        {'name': 'Checkout Started', 'prob': 0.4, 'dur_scale': 5, 'resources': ['Checkout_API']},
        {'name': 'Payment Processed', 'prob': 0.4 * completion_rate, 'dur_scale': 2, 'resources': ['Payment_Gateway']},
        {'name': 'Order Confirmed', 'prob': 0.4 * completion_rate, 'dur_scale': 1, 'resources': ['Order_Service']}
    ]
    df = _simulate_process(process, n_cases, seed=seed)
    # Add e-commerce specific columns
    df['device'] = np.random.choice(['Mobile', 'Desktop', 'Tablet'], size=len(df), p=[0.6, 0.3, 0.1])
    if include_web_data:
        df['browser'] = np.random.choice(['Chrome', 'Safari', 'Edge', 'Firefox'], size=len(df), p=[0.5, 0.3, 0.1, 0.1])
        df['session_duration_sec'] = np.random.gamma(2, 60, size=len(df)).astype(int)
    console.print(f"[green]✅ Generated e-commerce event log ({len(df)} events, {n_cases} users)[/green]")
    if ENABLE_PROFILING or show_timing: console.print(f"[dim][Profiling] in {time.perf_counter()-t0:.4f}s[/dim]")
    return df