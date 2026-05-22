from __future__ import annotations

import pytest


def test_sources_and_uses_balance(model_outputs):
    sources = model_outputs["sources_and_uses"]
    total_sources = sources.loc[sources["line_item"].eq("Total Sources"), "amount_gbp_m"].iloc[0]
    total_uses = sources.loc[sources["line_item"].eq("Total Uses"), "amount_gbp_m"].iloc[0]
    assert total_sources == pytest.approx(total_uses, abs=1e-6)


def test_sponsor_equity_contribution_is_positive_and_reasonable(model_outputs):
    sources = model_outputs["sources_and_uses"]
    sponsor_equity = sources.loc[
        sources["line_item"].eq("Sponsor Equity Contribution"), "amount_gbp_m"
    ].iloc[0]
    total_sources = sources.loc[sources["line_item"].eq("Total Sources"), "amount_gbp_m"].iloc[0]
    assert sponsor_equity > 0
    assert 0.30 < sponsor_equity / total_sources < 0.70


def test_moic_and_irr_are_calculated_correctly(model_outputs):
    lbo = model_outputs["lbo_returns_analysis"]
    base = lbo[lbo["scenario"].eq("Base Case")].iloc[0]
    expected_moic = base["exit_equity_value"] / base["sponsor_equity_contribution"]
    expected_irr = expected_moic ** (1 / 5) - 1
    assert base["sponsor_moic"] == pytest.approx(expected_moic)
    assert base["sponsor_irr"] == pytest.approx(expected_irr)

