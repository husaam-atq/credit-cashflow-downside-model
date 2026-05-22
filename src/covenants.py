from __future__ import annotations

import pandas as pd


def _status(headroom_pct: float, warning_buffer_pct: float) -> str:
    if headroom_pct < 0:
        return "BREACH"
    if headroom_pct < warning_buffer_pct:
        return "WARNING"
    return "PASS"


def calculate_covenant_analysis(metrics: pd.DataFrame, assumptions: dict) -> pd.DataFrame:
    covenants = assumptions["covenants"]
    warning_buffer_pct = float(covenants["warning_buffer_pct"])
    rows = []

    for _, row in metrics.iterrows():
        year = row["year"]
        scenario = row["scenario"]

        max_net_leverage = float(covenants["max_net_leverage"][year])
        leverage_headroom = max_net_leverage - row["net_leverage"]
        leverage_headroom_pct = leverage_headroom / max_net_leverage
        rows.append(
            {
                "scenario": scenario,
                "year": year,
                "covenant": "Maximum Net Leverage",
                "metric": "Net Debt / EBITDA",
                "actual": row["net_leverage"],
                "threshold": max_net_leverage,
                "headroom": leverage_headroom,
                "headroom_pct": leverage_headroom_pct,
                "status": _status(leverage_headroom_pct, warning_buffer_pct),
            }
        )

        min_interest_coverage = float(covenants["min_interest_coverage"][year])
        interest_headroom = row["interest_coverage"] - min_interest_coverage
        interest_headroom_pct = interest_headroom / min_interest_coverage
        rows.append(
            {
                "scenario": scenario,
                "year": year,
                "covenant": "Minimum Interest Coverage",
                "metric": "EBITDA / Cash Interest",
                "actual": row["interest_coverage"],
                "threshold": min_interest_coverage,
                "headroom": interest_headroom,
                "headroom_pct": interest_headroom_pct,
                "status": _status(interest_headroom_pct, warning_buffer_pct),
            }
        )

        min_liquidity = float(covenants["min_liquidity"][year])
        liquidity_headroom = row["minimum_liquidity"] - min_liquidity
        liquidity_headroom_pct = liquidity_headroom / min_liquidity
        rows.append(
            {
                "scenario": scenario,
                "year": year,
                "covenant": "Minimum Liquidity",
                "metric": "Cash + Undrawn RCF",
                "actual": row["minimum_liquidity"],
                "threshold": min_liquidity,
                "headroom": liquidity_headroom,
                "headroom_pct": liquidity_headroom_pct,
                "status": _status(liquidity_headroom_pct, warning_buffer_pct),
            }
        )

        min_fccr = float(covenants["min_fixed_charge_coverage"][year])
        fccr_headroom = row["fixed_charge_coverage"] - min_fccr
        fccr_headroom_pct = fccr_headroom / min_fccr
        rows.append(
            {
                "scenario": scenario,
                "year": year,
                "covenant": "Minimum Fixed Charge Coverage",
                "metric": "EBITDA less Taxes / Fixed Charges",
                "actual": row["fixed_charge_coverage"],
                "threshold": min_fccr,
                "headroom": fccr_headroom,
                "headroom_pct": fccr_headroom_pct,
                "status": _status(fccr_headroom_pct, warning_buffer_pct),
            }
        )

    return pd.DataFrame(rows)


def covenant_summary(covenants: pd.DataFrame) -> pd.DataFrame:
    summary = (
        covenants.assign(is_breach=lambda df: df["status"].eq("BREACH"))
        .groupby("scenario", as_index=False)
        .agg(
            breach_count=("is_breach", "sum"),
            worst_headroom_pct=("headroom_pct", "min"),
        )
    )
    summary["overall_status"] = summary["breach_count"].apply(lambda count: "BREACH" if count else "PASS")
    return summary

