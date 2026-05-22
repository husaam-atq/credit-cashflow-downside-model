from __future__ import annotations


def test_recovery_percentage_is_bounded(model_outputs):
    recovery = model_outputs["recovery_analysis"]
    assert (recovery["lender_recovery_pct"] >= 0).all()
    assert (recovery["lender_recovery_pct"] <= 100).all()


def test_stress_recovery_is_weaker_than_base_at_low_multiple(model_outputs):
    recovery = model_outputs["recovery_analysis"]
    low = recovery[
        recovery["ebitda_case"].eq("trough") & recovery["ev_ebitda_multiple"].eq(5.0)
    ]
    base = low[low["scenario"].eq("Base Case")]["lender_recovery_pct"].iloc[0]
    stress = low[low["scenario"].eq("Stress Case")]["lender_recovery_pct"].iloc[0]
    assert stress < base

