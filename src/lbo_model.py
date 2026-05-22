from __future__ import annotations

import pandas as pd


def create_sources_and_uses(assumptions: dict, historical: pd.DataFrame) -> pd.DataFrame:
    lbo = assumptions["lbo"]
    latest_ebitda = float(historical.sort_values("year").iloc[-1]["ebitda"])
    entry_multiple = float(lbo["entry_ev_ebitda_multiple"])
    enterprise_value = latest_ebitda * entry_multiple
    existing_debt_refinanced = float(lbo["existing_debt_refinanced"])
    seller_equity_purchase = enterprise_value - existing_debt_refinanced
    transaction_fees = enterprise_value * float(lbo["transaction_fees_pct_ev"])
    senior_debt = float(lbo["senior_debt"])
    second_lien_debt = float(lbo.get("second_lien_debt", 0.0))
    financing_fees = (senior_debt + second_lien_debt) * float(lbo["financing_fees_pct_debt"])
    minimum_cash = float(lbo["minimum_cash_funded"])
    total_uses = (
        seller_equity_purchase
        + existing_debt_refinanced
        + transaction_fees
        + financing_fees
        + minimum_cash
    )
    sponsor_equity = total_uses - senior_debt - second_lien_debt

    rows = [
        ("Entry Enterprise Value", "Use", enterprise_value),
        ("Seller Equity Purchase", "Use", seller_equity_purchase),
        ("Existing Debt Refinancing", "Use", existing_debt_refinanced),
        ("Transaction Fees", "Use", transaction_fees),
        ("Financing Fees", "Use", financing_fees),
        ("Minimum Cash Funded", "Use", minimum_cash),
        ("Total Uses", "Use", total_uses),
        ("Senior Secured Debt", "Source", senior_debt),
        ("Second Lien / Shareholder Loan", "Source", second_lien_debt),
        ("Sponsor Equity Contribution", "Source", sponsor_equity),
        ("Total Sources", "Source", senior_debt + second_lien_debt + sponsor_equity),
    ]
    return pd.DataFrame(rows, columns=["line_item", "type", "amount_gbp_m"])


def get_sources_uses_value(sources_and_uses: pd.DataFrame, line_item: str) -> float:
    return float(sources_and_uses.loc[sources_and_uses["line_item"].eq(line_item), "amount_gbp_m"].iloc[0])


def calculate_lbo_returns(
    financials: pd.DataFrame,
    assumptions: dict,
    sources_and_uses: pd.DataFrame,
    value_creation_financials: pd.DataFrame | None = None,
) -> pd.DataFrame:
    sponsor_equity = get_sources_uses_value(sources_and_uses, "Sponsor Equity Contribution")
    enterprise_value = get_sources_uses_value(sources_and_uses, "Entry Enterprise Value")
    entry_ebitda = enterprise_value / float(assumptions["lbo"]["entry_ev_ebitda_multiple"])
    hold_period = float(assumptions["lbo"]["sponsor_hold_period_years"])

    frames = [financials]
    if value_creation_financials is not None:
        frames.append(value_creation_financials)
    combined = pd.concat(frames, ignore_index=True)

    rows = []
    for scenario, scenario_df in combined.groupby("scenario"):
        exit_row = scenario_df.sort_values("year").iloc[-1]
        if scenario == assumptions["value_creation"]["label"]:
            exit_multiple = float(assumptions["value_creation"]["exit_ev_ebitda_multiple"])
        else:
            scenario_key = scenario.lower().replace(" case", "")
            exit_multiple = float(assumptions["scenarios"][scenario_key]["exit_ev_ebitda_multiple"])
        exit_ebitda = float(exit_row["ebitda"])
        exit_enterprise_value = exit_ebitda * exit_multiple
        exit_equity_value = max(0.0, exit_enterprise_value - float(exit_row["ending_net_debt"]))
        moic = exit_equity_value / sponsor_equity if sponsor_equity else 0.0
        irr = (moic ** (1 / hold_period) - 1) if moic > 0 else -1.0
        rows.append(
            {
                "scenario": scenario,
                "entry_enterprise_value": enterprise_value,
                "entry_ev_ebitda_multiple": float(assumptions["lbo"]["entry_ev_ebitda_multiple"]),
                "entry_ebitda": entry_ebitda,
                "sponsor_equity_contribution": sponsor_equity,
                "opening_gross_leverage": float(assumptions["opening_balance_sheet"]["senior_secured_debt"])
                / entry_ebitda,
                "exit_year": exit_row["year"],
                "exit_ebitda": exit_ebitda,
                "exit_ev_ebitda_multiple": exit_multiple,
                "exit_enterprise_value": exit_enterprise_value,
                "exit_net_debt": float(exit_row["ending_net_debt"]),
                "exit_equity_value": exit_equity_value,
                "sponsor_moic": moic,
                "sponsor_irr": irr,
                "minimum_liquidity": float(scenario_df["ending_liquidity"].min()),
                "exit_net_leverage": float(exit_row["ending_net_debt"]) / exit_ebitda if exit_ebitda else 0.0,
            }
        )
    return pd.DataFrame(rows)

