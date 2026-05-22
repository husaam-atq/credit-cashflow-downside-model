from __future__ import annotations

import pandas as pd


def build_debt_schedule(
    operating_forecast: pd.DataFrame,
    scenario_assumptions: dict,
    assumptions: dict,
    scenario_label: str,
) -> pd.DataFrame:
    opening = assumptions["opening_balance_sheet"]
    debt_assumptions = assumptions["debt"]

    senior_debt = float(opening["senior_secured_debt"])
    rcf_drawn = float(opening["opening_rcf_draw"])
    cash = float(opening["opening_cash"])
    opening_senior_debt = senior_debt
    minimum_cash = float(opening["minimum_cash"])
    rcf_capacity = float(opening["rcf_capacity"])

    rows = []
    for _, row in operating_forecast.iterrows():
        opening_senior = senior_debt
        opening_rcf = rcf_drawn
        opening_gross_debt = opening_senior + opening_rcf
        opening_cash = cash

        cash_interest_rate = float(scenario_assumptions["cash_interest_rate"])
        rcf_interest_rate = cash_interest_rate + float(debt_assumptions["rcf_cash_interest_spread"])
        pik_interest_rate = float(debt_assumptions.get("pik_interest_rate", 0.0))
        cash_interest_expense = opening_senior * cash_interest_rate + opening_rcf * rcf_interest_rate
        pik_interest_added = opening_senior * pik_interest_rate
        senior_debt += pik_interest_added

        mandatory_repayment = min(
            senior_debt,
            opening_senior_debt * float(debt_assumptions["mandatory_amortisation_pct_opening_debt"]),
        )
        cash_after_interest = opening_cash + float(row["free_cash_flow_before_debt_service"]) - cash_interest_expense
        cash_after_mandatory = cash_after_interest - mandatory_repayment
        senior_debt -= mandatory_repayment

        available_for_rcf_repayment = max(0.0, cash_after_mandatory - minimum_cash)
        rcf_repayment = min(rcf_drawn, available_for_rcf_repayment)
        rcf_drawn -= rcf_repayment
        cash_after_rcf_repayment = cash_after_mandatory - rcf_repayment

        excess_cash = max(0.0, cash_after_rcf_repayment - minimum_cash)
        optional_cash_sweep = min(
            senior_debt,
            excess_cash * float(debt_assumptions["cash_sweep_pct"]),
        )
        senior_debt -= optional_cash_sweep
        cash_before_draw = cash_after_rcf_repayment - optional_cash_sweep

        required_draw = max(0.0, minimum_cash - cash_before_draw)
        rcf_availability = max(0.0, rcf_capacity - rcf_drawn)
        rcf_draw = min(required_draw, rcf_availability)
        rcf_drawn += rcf_draw
        ending_cash = cash_before_draw + rcf_draw
        liquidity_shortfall = max(0.0, minimum_cash - ending_cash)
        if not debt_assumptions.get("allow_negative_cash", False):
            ending_cash = max(0.0, ending_cash)

        ending_gross_debt = senior_debt + rcf_drawn
        ending_liquidity = ending_cash + max(0.0, rcf_capacity - rcf_drawn)

        rows.append(
            {
                "scenario": scenario_label,
                "year": row["year"],
                "opening_senior_debt": opening_senior,
                "opening_rcf_drawn": opening_rcf,
                "opening_gross_debt": opening_gross_debt,
                "opening_cash": opening_cash,
                "cash_interest_rate": cash_interest_rate,
                "rcf_interest_rate": rcf_interest_rate,
                "cash_interest_expense": cash_interest_expense,
                "pik_interest_added": pik_interest_added,
                "mandatory_amortisation": mandatory_repayment,
                "optional_cash_sweep": optional_cash_sweep,
                "asset_sale_proceeds": 0.0,
                "debt_haircut": 0.0,
                "rcf_draw": rcf_draw,
                "rcf_repayment": rcf_repayment,
                "ending_senior_debt": senior_debt,
                "ending_rcf_drawn": rcf_drawn,
                "ending_gross_debt": ending_gross_debt,
                "ending_cash": ending_cash,
                "ending_net_debt": ending_gross_debt - ending_cash,
                "ending_liquidity": ending_liquidity,
                "liquidity_shortfall": liquidity_shortfall,
            }
        )
        cash = ending_cash

    return pd.DataFrame(rows)
