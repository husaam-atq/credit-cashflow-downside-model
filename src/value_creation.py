from __future__ import annotations

from copy import deepcopy

import pandas as pd

from src.lbo_model import get_sources_uses_value


def build_value_creation_scenario_assumptions(assumptions: dict) -> dict:
    base = deepcopy(assumptions["scenarios"]["base"])
    value_creation = assumptions["value_creation"]
    base["label"] = value_creation["label"]
    base["revenue_growth"] = [
        growth + uplift
        for growth, uplift in zip(base["revenue_growth"], value_creation["incremental_revenue_growth"])
    ]
    base["ebitda_margin"] = [
        margin + uplift
        for margin, uplift in zip(base["ebitda_margin"], value_creation["incremental_ebitda_margin"])
    ]
    base["capex_pct_revenue"] = [
        max(0.0, capex - float(value_creation["capex_reduction_pct_revenue"]))
        for capex in base["capex_pct_revenue"]
    ]
    base["working_capital_drag_pct_revenue"] = max(
        0.0,
        float(base["working_capital_drag_pct_revenue"])
        - float(value_creation["working_capital_improvement_pct_revenue"]),
    )
    base["exit_ev_ebitda_multiple"] = float(value_creation["exit_ev_ebitda_multiple"])
    return base


def add_cost_savings_to_value_creation_case(financials: pd.DataFrame, assumptions: dict) -> pd.DataFrame:
    financials = financials.copy()
    savings = assumptions["value_creation"]["cost_savings_annual"]
    for idx, saving in enumerate(savings):
        if idx < len(financials):
            financials.loc[financials.index[idx], "ebitda"] += float(saving)
            financials.loc[financials.index[idx], "ebitda_margin"] = (
                financials.loc[financials.index[idx], "ebitda"]
                / financials.loc[financials.index[idx], "revenue"]
            )
            financials.loc[financials.index[idx], "free_cash_flow_before_debt_service"] += float(saving)
    return financials


def create_value_creation_bridge(
    assumptions: dict,
    historical: pd.DataFrame,
    base_financials: pd.DataFrame,
    value_creation_financials: pd.DataFrame,
    sources_and_uses: pd.DataFrame,
) -> pd.DataFrame:
    entry_ev = get_sources_uses_value(sources_and_uses, "Entry Enterprise Value")
    entry_multiple = float(assumptions["lbo"]["entry_ev_ebitda_multiple"])
    opening_debt = float(assumptions["opening_balance_sheet"]["senior_secured_debt"])
    opening_cash = float(assumptions["opening_balance_sheet"]["opening_cash"])
    entry_equity_value = entry_ev - opening_debt + opening_cash

    entry_ebitda = float(historical.sort_values("year").iloc[-1]["ebitda"])
    base_exit = base_financials.sort_values("year").iloc[-1]
    vc_exit = value_creation_financials.sort_values("year").iloc[-1]
    exit_multiple = float(assumptions["value_creation"]["exit_ev_ebitda_multiple"])

    ebitda_growth = (float(base_exit["ebitda"]) - entry_ebitda) * entry_multiple
    operational_improvement = (float(vc_exit["ebitda"]) - float(base_exit["ebitda"])) * entry_multiple
    multiple_expansion = float(vc_exit["ebitda"]) * (exit_multiple - entry_multiple)
    debt_paydown = opening_debt - float(vc_exit["ending_gross_debt"])
    cash_accumulation = float(vc_exit["ending_cash"]) - opening_cash
    exit_equity_value = (
        entry_equity_value
        + ebitda_growth
        + operational_improvement
        + multiple_expansion
        + debt_paydown
        + cash_accumulation
    )

    rows = [
        ("Entry Equity Value", entry_equity_value),
        ("EBITDA Growth", ebitda_growth),
        ("Operational Improvement / Margin Expansion", operational_improvement),
        ("Multiple Expansion / (Contraction)", multiple_expansion),
        ("Debt Paydown / Deleveraging", debt_paydown),
        ("Cash Accumulation", cash_accumulation),
        ("Exit Equity Value", exit_equity_value),
    ]
    cumulative = 0.0
    output = []
    for idx, (item, amount) in enumerate(rows):
        if idx == 0 or item == "Exit Equity Value":
            cumulative = amount
        else:
            cumulative += amount
        output.append(
            {
                "bridge_item": item,
                "amount_gbp_m": amount,
                "cumulative_equity_value_gbp_m": cumulative,
            }
        )
    return pd.DataFrame(output)
