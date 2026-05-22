from __future__ import annotations


def test_exit_sensitivity_outputs_are_generated(model_outputs):
    sensitivity = model_outputs["exit_returns_sensitivity"]
    assert not sensitivity.empty
    assert {"sponsor_moic", "sponsor_irr", "exit_equity_value", "net_leverage_at_exit"}.issubset(
        sensitivity.columns
    )


def test_stress_case_produces_weaker_sponsor_returns_than_base(model_outputs):
    lbo = model_outputs["lbo_returns_analysis"].set_index("scenario")
    assert lbo.loc["Stress Case", "sponsor_moic"] < lbo.loc["Base Case", "sponsor_moic"]
    assert lbo.loc["Stress Case", "sponsor_irr"] < lbo.loc["Base Case", "sponsor_irr"]
