from __future__ import annotations

from typing import Any

import pandas as pd

from src.assumptions import load_assumptions
from src.covenants import calculate_covenant_analysis
from src.credit_metrics import calculate_credit_metrics
from src.data_generator import load_or_create_historical_financials, save_synthetic_historical_financials
from src.debt_schedule import build_debt_schedule
from src.lbo_model import calculate_lbo_returns, create_sources_and_uses
from src.recovery_analysis import calculate_recovery_analysis
from src.restructuring import evaluate_restructuring_options
from src.returns_analysis import calculate_exit_returns_sensitivity
from src.scenarios import SCENARIO_ORDER, get_scenario_assumptions, scenario_key_from_label
from src.utils import PROCESSED_DATA_DIR, ensure_directories
from src.value_creation import (
    add_cost_savings_to_value_creation_case,
    build_value_creation_scenario_assumptions,
    create_value_creation_bridge,
)

DEBT_COLUMNS = [
    "scenario",
    "year",
    "opening_senior_debt",
    "opening_rcf_drawn",
    "opening_gross_debt",
    "opening_cash",
    "cash_interest_rate",
    "rcf_interest_rate",
    "cash_interest_expense",
    "pik_interest_added",
    "mandatory_amortisation",
    "optional_cash_sweep",
    "asset_sale_proceeds",
    "debt_haircut",
    "rcf_draw",
    "rcf_repayment",
    "ending_senior_debt",
    "ending_rcf_drawn",
    "ending_gross_debt",
    "ending_cash",
    "ending_net_debt",
    "ending_liquidity",
    "liquidity_shortfall",
]


def build_operating_forecast(
    historical: pd.DataFrame,
    assumptions: dict[str, Any],
    scenario_assumptions: dict[str, Any],
    label: str,
) -> pd.DataFrame:
    forecast_years = assumptions["timeline"]["forecast_years"]
    previous_revenue = float(historical.sort_values("year").iloc[-1]["revenue"])
    rows = []

    for idx, year in enumerate(forecast_years):
        revenue_growth = float(scenario_assumptions["revenue_growth"][idx])
        revenue = previous_revenue * (1 + revenue_growth)
        gross_margin = float(scenario_assumptions["gross_margin"][idx])
        ebitda_margin = float(scenario_assumptions["ebitda_margin"][idx])
        capex_pct_revenue = float(scenario_assumptions["capex_pct_revenue"][idx])
        gross_profit = revenue * gross_margin
        ebitda = revenue * ebitda_margin
        capex = revenue * capex_pct_revenue
        delta_revenue = revenue - previous_revenue
        working_capital_movement = (
            delta_revenue * float(scenario_assumptions["working_capital_pct_revenue_change"])
            + revenue * float(scenario_assumptions["working_capital_drag_pct_revenue"])
        )
        cash_taxes = max(0.0, ebitda * float(scenario_assumptions["cash_tax_pct_ebitda"]))
        free_cash_flow_before_debt_service = ebitda - capex - working_capital_movement - cash_taxes

        rows.append(
            {
                "scenario": label,
                "year": year,
                "revenue": revenue,
                "revenue_growth": revenue_growth,
                "gross_profit": gross_profit,
                "gross_margin": gross_margin,
                "ebitda": ebitda,
                "ebitda_margin": ebitda_margin,
                "capex": capex,
                "working_capital_movement": working_capital_movement,
                "cash_taxes": cash_taxes,
                "free_cash_flow_before_debt_service": free_cash_flow_before_debt_service,
            }
        )
        previous_revenue = revenue

    return pd.DataFrame(rows)


def forecast_scenario(
    assumptions: dict[str, Any],
    historical: pd.DataFrame,
    scenario: str,
    scenario_assumptions_override: dict[str, Any] | None = None,
    label_override: str | None = None,
    apply_value_creation_savings: bool = False,
) -> pd.DataFrame:
    if scenario_assumptions_override is None:
        scenario_assumptions = get_scenario_assumptions(assumptions, scenario)
    else:
        scenario_assumptions = scenario_assumptions_override

    label = label_override or scenario_assumptions["label"]
    operating = build_operating_forecast(historical, assumptions, scenario_assumptions, label)
    if apply_value_creation_savings:
        operating = add_cost_savings_to_value_creation_case(operating, assumptions)

    debt_schedule = build_debt_schedule(operating, scenario_assumptions, assumptions, label)
    return operating.merge(debt_schedule, on=["scenario", "year"], how="left")


def run_model(save: bool = True) -> dict[str, pd.DataFrame]:
    ensure_directories()
    assumptions = load_assumptions()
    save_synthetic_historical_financials()
    historical = load_or_create_historical_financials()

    scenario_frames: dict[str, pd.DataFrame] = {}
    for label in SCENARIO_ORDER:
        key = scenario_key_from_label(label)
        scenario_frames[key] = forecast_scenario(assumptions, historical, key)

    combined_model_outputs = pd.concat(scenario_frames.values(), ignore_index=True)
    debt_schedule = combined_model_outputs[DEBT_COLUMNS].copy()
    credit_metrics = calculate_credit_metrics(combined_model_outputs, assumptions)
    covenant_analysis = calculate_covenant_analysis(credit_metrics, assumptions)
    recovery_analysis = calculate_recovery_analysis(combined_model_outputs, assumptions)
    restructuring_options = evaluate_restructuring_options(scenario_frames["stress"], assumptions)
    sources_and_uses = create_sources_and_uses(assumptions, historical)

    value_creation_assumptions = build_value_creation_scenario_assumptions(assumptions)
    value_creation_outputs = forecast_scenario(
        assumptions,
        historical,
        "base",
        scenario_assumptions_override=value_creation_assumptions,
        label_override=assumptions["value_creation"]["label"],
        apply_value_creation_savings=True,
    )
    lbo_returns_analysis = calculate_lbo_returns(
        combined_model_outputs,
        assumptions,
        sources_and_uses,
        value_creation_outputs,
    )
    value_creation_bridge = create_value_creation_bridge(
        assumptions,
        historical,
        scenario_frames["base"],
        value_creation_outputs,
        sources_and_uses,
    )
    exit_returns_sensitivity = calculate_exit_returns_sensitivity(
        scenario_frames["base"],
        assumptions,
        sources_and_uses,
    )

    outputs = {
        "historical_financials": historical,
        "model_outputs_base": scenario_frames["base"],
        "model_outputs_downside": scenario_frames["downside"],
        "model_outputs_stress": scenario_frames["stress"],
        "model_outputs_value_creation": value_creation_outputs,
        "combined_model_outputs": combined_model_outputs,
        "debt_schedule": debt_schedule,
        "credit_metrics": credit_metrics,
        "covenant_analysis": covenant_analysis,
        "recovery_analysis": recovery_analysis,
        "restructuring_options": restructuring_options,
        "sources_and_uses": sources_and_uses,
        "lbo_returns_analysis": lbo_returns_analysis,
        "value_creation_bridge": value_creation_bridge,
        "exit_returns_sensitivity": exit_returns_sensitivity,
    }

    if save:
        save_model_outputs(outputs)

    return outputs


def save_model_outputs(outputs: dict[str, pd.DataFrame]) -> None:
    ensure_directories()
    file_map = {
        "model_outputs_base": "model_outputs_base.csv",
        "model_outputs_downside": "model_outputs_downside.csv",
        "model_outputs_stress": "model_outputs_stress.csv",
        "combined_model_outputs": "combined_model_outputs.csv",
        "debt_schedule": "debt_schedule.csv",
        "credit_metrics": "credit_metrics.csv",
        "covenant_analysis": "covenant_analysis.csv",
        "recovery_analysis": "recovery_analysis.csv",
        "restructuring_options": "restructuring_options.csv",
        "sources_and_uses": "sources_and_uses.csv",
        "lbo_returns_analysis": "lbo_returns_analysis.csv",
        "value_creation_bridge": "value_creation_bridge.csv",
        "exit_returns_sensitivity": "exit_returns_sensitivity.csv",
    }
    for output_key, filename in file_map.items():
        outputs[output_key].to_csv(PROCESSED_DATA_DIR / filename, index=False)


def main() -> None:
    outputs = run_model(save=True)
    rows = len(outputs["combined_model_outputs"])
    scenarios = outputs["combined_model_outputs"]["scenario"].nunique()
    print(f"Generated model outputs for {scenarios} scenarios and {rows} forecast rows.")
    print(f"Processed files saved to {PROCESSED_DATA_DIR}.")


if __name__ == "__main__":
    main()
