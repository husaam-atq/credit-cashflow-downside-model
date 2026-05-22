from __future__ import annotations


def test_credit_metrics_include_required_ratios(model_outputs):
    metrics = model_outputs["credit_metrics"]
    required = {
        "net_leverage",
        "gross_leverage",
        "interest_coverage",
        "fixed_charge_coverage",
        "debt_service_coverage_ratio",
        "liquidity_runway_months",
    }
    assert required.issubset(metrics.columns)


def test_base_deleverages_over_forecast(model_outputs):
    base = model_outputs["credit_metrics"][model_outputs["credit_metrics"]["scenario"].eq("Base Case")]
    assert base.iloc[-1]["net_leverage"] < base.iloc[0]["net_leverage"]

