from __future__ import annotations

from pathlib import Path

from src.utils import EXCEL_DIR, PROCESSED_DATA_DIR, REPORTS_DIR


def test_model_outputs_contain_expected_line_items(model_outputs):
    required_columns = {
        "scenario",
        "year",
        "revenue",
        "gross_profit",
        "ebitda",
        "capex",
        "working_capital_movement",
        "cash_taxes",
        "free_cash_flow_before_debt_service",
        "cash_interest_expense",
        "mandatory_amortisation",
        "optional_cash_sweep",
        "ending_gross_debt",
        "ending_cash",
        "ending_net_debt",
    }
    for key in ["model_outputs_base", "model_outputs_downside", "model_outputs_stress"]:
        assert required_columns.issubset(model_outputs[key].columns)
        assert len(model_outputs[key]) == 5


def test_base_downside_and_stress_outputs_are_generated(model_outputs):
    scenarios = set(model_outputs["combined_model_outputs"]["scenario"])
    assert {"Base Case", "Downside Case", "Stress Case"}.issubset(scenarios)


def test_csv_excel_and_report_outputs_are_created(model_outputs):
    expected_csvs = [
        "model_outputs_base.csv",
        "model_outputs_downside.csv",
        "model_outputs_stress.csv",
        "combined_model_outputs.csv",
        "debt_schedule.csv",
        "credit_metrics.csv",
        "covenant_analysis.csv",
        "recovery_analysis.csv",
        "restructuring_options.csv",
        "sources_and_uses.csv",
        "lbo_returns_analysis.csv",
        "value_creation_bridge.csv",
        "exit_returns_sensitivity.csv",
    ]
    for filename in expected_csvs:
        assert (PROCESSED_DATA_DIR / filename).exists()
    assert (EXCEL_DIR / "credit_lbo_downside_model_outputs.xlsx").exists()
    assert (REPORTS_DIR / "investment_memo.md").exists()
    assert Path("README.md").exists()

