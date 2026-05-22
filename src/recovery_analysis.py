from __future__ import annotations

import pandas as pd


def calculate_recovery_analysis(financials: pd.DataFrame, assumptions: dict) -> pd.DataFrame:
    recovery_assumptions = assumptions["recovery"]
    rows = []

    for scenario, scenario_df in financials.groupby("scenario"):
        trough_ebitda = scenario_df["ebitda"].min()
        exit_row = scenario_df.sort_values("year").iloc[-1]
        peak_gross_debt = scenario_df["ending_gross_debt"].max()
        exit_net_debt = exit_row["ending_net_debt"]

        for ebitda_case, factor in recovery_assumptions["ebitda_cases"].items():
            reference_ebitda = trough_ebitda * float(factor)
            for multiple in recovery_assumptions["ev_ebitda_multiples"]:
                enterprise_value = reference_ebitda * float(multiple)
                implied_equity_value = max(0.0, enterprise_value - exit_net_debt)
                lender_recovery_pct = min(1.0, enterprise_value / peak_gross_debt) * 100.0
                rows.append(
                    {
                        "scenario": scenario,
                        "ebitda_case": ebitda_case,
                        "reference_ebitda": reference_ebitda,
                        "ev_ebitda_multiple": float(multiple),
                        "enterprise_value": enterprise_value,
                        "debt_claim": peak_gross_debt,
                        "exit_net_debt": exit_net_debt,
                        "implied_equity_value": implied_equity_value,
                        "lender_recovery_pct": lender_recovery_pct,
                        "lenders_impaired": lender_recovery_pct < 100.0,
                        "equity_wiped_out": implied_equity_value <= 0.01,
                        "equity_materially_impaired": implied_equity_value < peak_gross_debt * 0.25,
                    }
                )

    return pd.DataFrame(rows)


def recovery_range_by_scenario(recovery: pd.DataFrame, ebitda_case: str = "trough") -> pd.DataFrame:
    filtered = recovery[recovery["ebitda_case"].eq(ebitda_case)]
    return (
        filtered.groupby("scenario", as_index=False)
        .agg(
            min_lender_recovery_pct=("lender_recovery_pct", "min"),
            max_lender_recovery_pct=("lender_recovery_pct", "max"),
        )
        .sort_values("scenario")
    )

