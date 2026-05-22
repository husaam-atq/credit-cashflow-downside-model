from __future__ import annotations

import pandas as pd

from src.utils import safe_divide


def calculate_credit_metrics(financials: pd.DataFrame, assumptions: dict) -> pd.DataFrame:
    rows = []
    for _, row in financials.iterrows():
        cash_operating_cost = max(row["revenue"] - row["ebitda"], 1.0)
        monthly_cash_cost = cash_operating_cost / 12.0
        debt_service = row["cash_interest_expense"] + row["mandatory_amortisation"]
        fixed_charges = debt_service + row["capex"] + row["cash_taxes"]
        rows.append(
            {
                "scenario": row["scenario"],
                "year": row["year"],
                "revenue_growth": row["revenue_growth"],
                "gross_margin": row["gross_margin"],
                "ebitda_margin": row["ebitda_margin"],
                "free_cash_flow_conversion": safe_divide(
                    row["free_cash_flow_before_debt_service"], row["ebitda"]
                ),
                "gross_debt": row["ending_gross_debt"],
                "net_debt": row["ending_net_debt"],
                "gross_leverage": safe_divide(row["ending_gross_debt"], row["ebitda"]),
                "net_leverage": safe_divide(row["ending_net_debt"], row["ebitda"]),
                "interest_coverage": safe_divide(row["ebitda"], row["cash_interest_expense"]),
                "fixed_charge_coverage": safe_divide(row["ebitda"] - row["cash_taxes"], fixed_charges),
                "debt_service_coverage_ratio": safe_divide(
                    row["free_cash_flow_before_debt_service"], debt_service
                ),
                "liquidity_runway_months": safe_divide(row["ending_liquidity"], monthly_cash_cost),
                "minimum_liquidity": row["ending_liquidity"],
                "ending_cash": row["ending_cash"],
                "debt_paydown": row["opening_gross_debt"] - row["ending_gross_debt"],
                "deleveraging_since_open": safe_divide(
                    assumptions["opening_balance_sheet"]["senior_secured_debt"]
                    + assumptions["opening_balance_sheet"]["opening_rcf_draw"]
                    - row["ending_gross_debt"],
                    row["ebitda"],
                ),
            }
        )
    return pd.DataFrame(rows)


def latest_metrics_by_scenario(metrics: pd.DataFrame) -> pd.DataFrame:
    return metrics.sort_values(["scenario", "year"]).groupby("scenario", as_index=False).tail(1)

