from __future__ import annotations

from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
ASSUMPTIONS_DIR = DATA_DIR / "assumptions"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"
EXCEL_DIR = OUTPUTS_DIR / "excel"
REPORTS_DIR = OUTPUTS_DIR / "reports"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"


def ensure_directories() -> None:
    for path in [
        ASSUMPTIONS_DIR,
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        CHARTS_DIR,
        EXCEL_DIR,
        REPORTS_DIR,
        NOTEBOOKS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)


def pct(value: float | int | None, decimals: int = 1) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.{decimals}f}%"


def multiple(value: float | int | None, decimals: int = 1) -> str:
    if value is None:
        return "n/a"
    return f"{value:.{decimals}f}x"


def gbp(value: float | int | None, decimals: int = 1) -> str:
    if value is None:
        return "n/a"
    return f"GBP {value:.{decimals}f}m"


def slugify(label: str) -> str:
    return (
        label.lower()
        .replace("&", "and")
        .replace("/", " ")
        .replace("-", " ")
        .replace("  ", " ")
        .strip()
        .replace(" ", "_")
    )


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator in (0, 0.0) or denominator is None:
        return default
    return numerator / denominator


def first_existing(paths: Iterable[Path]) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None
