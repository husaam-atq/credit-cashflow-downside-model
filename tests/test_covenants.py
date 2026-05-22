from __future__ import annotations


def test_covenant_breach_flags_work(model_outputs):
    covenants = model_outputs["covenant_analysis"]
    stress = covenants[covenants["scenario"].eq("Stress Case")]
    base = covenants[covenants["scenario"].eq("Base Case")]
    assert stress["status"].eq("BREACH").any()
    assert not base["status"].eq("BREACH").any()


def test_warning_or_breach_exists_in_downside(model_outputs):
    downside = model_outputs["covenant_analysis"][
        model_outputs["covenant_analysis"]["scenario"].eq("Downside Case")
    ]
    assert downside["status"].isin(["WARNING", "BREACH"]).any()

