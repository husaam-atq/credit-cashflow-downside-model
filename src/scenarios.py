from __future__ import annotations

from copy import deepcopy

SCENARIO_ORDER = ["Base Case", "Downside Case", "Stress Case"]
SCENARIO_KEY_BY_LABEL = {
    "Base Case": "base",
    "Downside Case": "downside",
    "Stress Case": "stress",
}


def scenario_label(assumptions: dict, scenario_key: str) -> str:
    return assumptions["scenarios"][scenario_key]["label"]


def scenario_key_from_label(label_or_key: str) -> str:
    if label_or_key in SCENARIO_KEY_BY_LABEL:
        return SCENARIO_KEY_BY_LABEL[label_or_key]
    normalised = label_or_key.strip().lower().replace(" ", "_").replace("_case", "")
    if normalised in {"base", "downside", "stress"}:
        return normalised
    raise KeyError(f"Unknown scenario: {label_or_key}")


def get_scenario_assumptions(
    assumptions: dict,
    scenario: str,
    revenue_growth_shock: float = 0.0,
    ebitda_margin_shock: float = 0.0,
    interest_rate_shock: float = 0.0,
) -> dict:
    key = scenario_key_from_label(scenario)
    scenario_assumptions = deepcopy(assumptions["scenarios"][key])
    scenario_assumptions["revenue_growth"] = [
        growth + revenue_growth_shock for growth in scenario_assumptions["revenue_growth"]
    ]
    scenario_assumptions["ebitda_margin"] = [
        max(0.0, margin + ebitda_margin_shock) for margin in scenario_assumptions["ebitda_margin"]
    ]
    scenario_assumptions["cash_interest_rate"] = max(
        0.0, scenario_assumptions["cash_interest_rate"] + interest_rate_shock
    )
    return scenario_assumptions

