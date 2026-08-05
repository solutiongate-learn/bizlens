"""
BizLens — Integrated Analytics Platform for teaching and practice.

Version 2.3.7

Public surface
--------------
* Core: ``describe``, ``BizDesc``, profiling toggle
* Modules: ``tables``, ``diagnostic``, ``quality``, ``inference``,
  ``process_mining``, ``eda``, ``preprocess``, ``ml``, ``viz``, ``deploy``, ``datasets``
* Data: ``load_dataset``, ``list_datasets``, synthetic process-log generators

Release notes: see CHANGELOG.md in the repository root.
"""

__version__ = "2.3.7"
__author__ = "Sudhanshu Singh"
__email__ = "sudhanshu@solutiongate.in"

ENABLE_PROFILING = False


def set_profiling(enabled: bool = True):
    """Enable or disable timing banners across BizLens modules."""
    global ENABLE_PROFILING
    ENABLE_PROFILING = enabled
    from rich.console import Console

    console = Console()
    status = "enabled" if enabled else "disabled"
    console.print(f"[bold green]BizLens profiling {status}[/bold green]")


from .core import describe, BizDesc
from . import (
    tables,
    diagnostic,
    quality,
    inference,
    process_mining,
    eda,
    datasets,
    preprocess,
    ml,
    viz,
    deploy,
    data_io,
)
from .datasets import (
    load_dataset,
    list_datasets,
    data_source_info,
    generate_clean_ecommerce_data,
    generate_hr_onboarding_event_log,
    generate_healthcare_event_log,
    generate_manufacturing_event_log,
    generate_tech_support_event_log,
)

__all__ = [
    "__version__",
    "describe",
    "BizDesc",
    "tables",
    "diagnostic",
    "quality",
    "inference",
    "process_mining",
    "eda",
    "datasets",
    "preprocess",
    "ml",
    "viz",
    "deploy",
    "data_io",
    "load_dataset",
    "list_datasets",
    "data_source_info",
    "generate_clean_ecommerce_data",
    "generate_hr_onboarding_event_log",
    "generate_healthcare_event_log",
    "generate_manufacturing_event_log",
    "generate_tech_support_event_log",
    "set_profiling",
]
