from __future__ import annotations

import pandas as pd


def evaluate_restructuring_options(
    stress_financials: pd.DataFrame,
    assumptions: dict,
) -> pd.DataFrame:
    options = assumptions["restructuring"]["options"]
    final_row = stress_financials.sort_values("year").iloc[-1]
    minimum_liquidity_observed = float(stress_financials["ending_liquidity"].min())
    base_ebitda = float(final_row["ebitda"])
    base_cash = float(final_row["ending_cash"])
    base_debt = float(final_row["ending_gross_debt"])
    min_cash = float(assumptions["opening_balance_sheet"]["minimum_cash"])
    rcf_capacity = float(assumptions["opening_balance_sheet"]["rcf_capacity"])
    covenant_threshold = float(assumptions["covenants"]["max_net_leverage"][final_row["year"]])
    recovery_multiple = 6.0

    rows = []
    for option_key, option in options.items():
        debt = base_debt
        cash = base_cash
        ebitda = base_ebitda
        cash_benefit = 0.0
        debt_reduction = 0.0

        if option["pik_toggle"]:
            deferred_interest = base_debt * 0.115 * float(option["pik_cash_interest_deferral_pct"]) * 2
            cash += deferred_interest
            debt += deferred_interest
            cash_benefit += deferred_interest

        sponsor_injection = float(option["sponsor_equity_injection"])
        if sponsor_injection:
            injection_debt_paydown = sponsor_injection * float(option["asset_sale_debt_paydown_pct"])
            retained_cash = sponsor_injection - injection_debt_paydown
            debt -= injection_debt_paydown
            cash += retained_cash
            cash_benefit += retained_cash
            debt_reduction += injection_debt_paydown

        haircut = debt * float(option["debt_haircut_pct"])
        debt -= haircut
        debt_reduction += haircut

        asset_sale = float(option["asset_sale_proceeds"])
        if asset_sale:
            sale_debt_paydown = asset_sale * float(option["asset_sale_debt_paydown_pct"])
            retained_cash = asset_sale - sale_debt_paydown
            debt -= sale_debt_paydown
            cash += retained_cash
            ebitda -= asset_sale * 0.02
            cash_benefit += retained_cash
            debt_reduction += sale_debt_paydown

        annual_cost_savings = float(option["annual_cost_savings"])
        capex_reduction = float(option["capex_reduction"])
        if annual_cost_savings or capex_reduction:
            ebitda += annual_cost_savings
            cash += annual_cost_savings * 3 + capex_reduction
            debt -= min(debt, (annual_cost_savings * 1.5) + capex_reduction)
            cash_benefit += annual_cost_savings * 3 + capex_reduction
            debt_reduction += (annual_cost_savings * 1.5) + capex_reduction

        debt = max(0.0, debt)
        net_debt = max(0.0, debt - cash)
        ending_liquidity = max(0.0, minimum_liquidity_observed + cash_benefit + min(debt_reduction, rcf_capacity))
        net_leverage = net_debt / ebitda if ebitda else 99.0
        enterprise_value = ebitda * recovery_multiple
        implied_equity_value = max(0.0, enterprise_value - net_debt)
        lender_recovery_pct = min(1.0, enterprise_value / max(debt, 1.0)) * 100.0
        breach_status = "BREACH" if net_leverage > covenant_threshold or ending_liquidity < min_cash else "PASS"
        stabilises = breach_status == "PASS" and lender_recovery_pct >= 85.0

        rows.append(
            {
                "option_key": option_key,
                "option": option["label"],
                "ending_liquidity": ending_liquidity,
                "ending_net_leverage": net_leverage,
                "covenant_breach_status": breach_status,
                "lender_recovery_pct": lender_recovery_pct,
                "implied_equity_value": implied_equity_value,
                "stabilises_company": stabilises,
                "ranking_score": (
                    ending_liquidity * 0.15
                    + max(0.0, 6.0 - net_leverage) * 10.0
                    + lender_recovery_pct * 0.45
                    + (20.0 if stabilises else 0.0)
                ),
            }
        )

    output = pd.DataFrame(rows)
    output["recommendation_rank"] = output["ranking_score"].rank(ascending=False, method="first").astype(int)
    output["recommendation"] = output["recommendation_rank"].map(
        lambda rank: "Preferred" if rank == 1 else ("Viable" if rank <= 3 else "Limited")
    )
    return output.sort_values("recommendation_rank").reset_index(drop=True)
