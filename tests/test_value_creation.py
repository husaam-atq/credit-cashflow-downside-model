from __future__ import annotations

import pytest


def test_value_creation_bridge_reconciles_entry_to_exit(model_outputs):
    bridge = model_outputs["value_creation_bridge"]
    exit_row = bridge[bridge["bridge_item"].eq("Exit Equity Value")].iloc[0]
    cumulative = bridge.iloc[-1]["cumulative_equity_value_gbp_m"]
    assert exit_row["amount_gbp_m"] == pytest.approx(cumulative)


def test_value_creation_case_improves_returns_vs_base(model_outputs):
    lbo = model_outputs["lbo_returns_analysis"].set_index("scenario")
    assert lbo.loc["Value Creation Case", "sponsor_moic"] > lbo.loc["Base Case", "sponsor_moic"]
    assert lbo.loc["Value Creation Case", "sponsor_irr"] > lbo.loc["Base Case", "sponsor_irr"]

