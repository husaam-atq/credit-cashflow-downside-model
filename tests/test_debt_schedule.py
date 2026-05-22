from __future__ import annotations

import pytest


def test_debt_cannot_go_negative(model_outputs):
    debt_schedule = model_outputs["debt_schedule"]
    assert (debt_schedule["ending_senior_debt"] >= -1e-6).all()
    assert (debt_schedule["ending_gross_debt"] >= -1e-6).all()


def test_ending_cash_is_calculated_consistently(model_outputs):
    financials = model_outputs["combined_model_outputs"]
    for _, row in financials.iterrows():
        expected_cash = (
            row["opening_cash"]
            + row["free_cash_flow_before_debt_service"]
            - row["cash_interest_expense"]
            - row["mandatory_amortisation"]
            - row["rcf_repayment"]
            - row["optional_cash_sweep"]
            + row["rcf_draw"]
        )
        assert row["ending_cash"] == pytest.approx(max(0.0, expected_cash), abs=1e-6)


def test_interest_expense_links_to_debt_schedule(model_outputs):
    financials = model_outputs["combined_model_outputs"]
    debt = model_outputs["debt_schedule"]
    merged = financials.merge(
        debt[["scenario", "year", "cash_interest_expense"]],
        on=["scenario", "year"],
        suffixes=("_financials", "_debt"),
    )
    assert (
        merged["cash_interest_expense_financials"] - merged["cash_interest_expense_debt"]
    ).abs().max() < 1e-9

