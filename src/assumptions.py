from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from src.utils import ASSUMPTIONS_DIR


DEFAULT_ASSUMPTIONS_PATH = ASSUMPTIONS_DIR / "base_assumptions.yaml"


def load_assumptions(path: str | Path = DEFAULT_ASSUMPTIONS_PATH) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as file:
        assumptions = yaml.safe_load(file)
    validate_assumptions(assumptions)
    return assumptions


def validate_assumptions(assumptions: dict[str, Any]) -> None:
    required_sections = [
        "company",
        "timeline",
        "historical_financials",
        "opening_balance_sheet",
        "debt",
        "covenants",
        "scenarios",
        "recovery",
        "restructuring",
        "lbo",
        "value_creation",
    ]
    missing = [section for section in required_sections if section not in assumptions]
    if missing:
        raise ValueError(f"Missing assumption sections: {', '.join(missing)}")

    forecast_years = assumptions["timeline"]["forecast_years"]
    for scenario_name, scenario in assumptions["scenarios"].items():
        for key in ["revenue_growth", "gross_margin", "ebitda_margin", "capex_pct_revenue"]:
            if len(scenario[key]) != len(forecast_years):
                raise ValueError(f"{scenario_name}.{key} must match forecast year count")


def flatten_assumptions(assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    def walk(prefix: str, value: Any) -> None:
        if isinstance(value, dict):
            for child_key, child_value in value.items():
                walk(f"{prefix}.{child_key}" if prefix else child_key, child_value)
        elif isinstance(value, list):
            rows.append({"assumption": prefix, "value": ", ".join(map(str, value))})
        else:
            rows.append({"assumption": prefix, "value": value})

    walk("", assumptions)
    return rows

