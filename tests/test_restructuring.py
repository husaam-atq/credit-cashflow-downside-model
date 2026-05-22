from __future__ import annotations


def test_restructuring_levers_change_outputs_in_expected_directions(model_outputs):
    restructuring = model_outputs["restructuring_options"].set_index("option_key")
    no_case = restructuring.loc["no_restructuring"]
    combined = restructuring.loc["combined_package"]
    haircut = restructuring.loc["debt_haircut"]
    assert combined["ending_net_leverage"] < no_case["ending_net_leverage"]
    assert combined["ending_liquidity"] > no_case["ending_liquidity"]
    assert haircut["lender_recovery_pct"] >= no_case["lender_recovery_pct"]


def test_restructuring_outputs_include_recommendation(model_outputs):
    restructuring = model_outputs["restructuring_options"]
    assert restructuring["recommendation_rank"].min() == 1
    assert "Preferred" in restructuring["recommendation"].values

