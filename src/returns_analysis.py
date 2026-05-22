from __future__ import annotations

import pandas as pd

from src.lbo_model import get_sources_uses_value


def calculate_exit_returns_sensitivity(
    base_financials: pd.DataFrame,
    assumptions: dict,
    sources_and_uses: pd.DataFrame,
) -> pd.DataFrame:
    sponsor_equity = get_sources_uses_value(sources_and_uses, "Sponsor Equity Contribution")
    hold_period = float(assumptions["lbo"]["sponsor_hold_period_years"])
    exit_row = base_financials.sort_values("year").iloc[-1]
    base_exit_ebitda = float(exit_row["ebitda"])
    base_net_debt = float(exit_row["ending_net_debt"])

    rows = []
    for exit_multiple in assumptions["lbo"]["exit_multiple_range"]:
        for ebitda_factor in assumptions["lbo"]["ebitda_sensitivity_cases"]:
            for entry_multiple in assumptions["lbo"]["entry_multiple_sensitivity"]:
                for interest_rate_shock in assumptions["lbo"]["interest_rate_sensitivity"]:
                    adjusted_ebitda = base_exit_ebitda * float(ebitda_factor)
                    adjusted_net_debt = base_net_debt + (interest_rate_shock * 100.0)
                    exit_enterprise_value = adjusted_ebitda * float(exit_multiple)
                    exit_equity_value = max(0.0, exit_enterprise_value - adjusted_net_debt)
                    moic = exit_equity_value / sponsor_equity if sponsor_equity else 0.0
                    irr = (moic ** (1 / hold_period) - 1) if moic > 0 else -1.0
                    rows.append(
                        {
                            "exit_ev_ebitda_multiple": float(exit_multiple),
                            "exit_ebitda_factor": float(ebitda_factor),
                            "entry_ev_ebitda_multiple": float(entry_multiple),
                            "interest_rate_shock": float(interest_rate_shock),
                            "exit_ebitda": adjusted_ebitda,
                            "exit_enterprise_value": exit_enterprise_value,
                            "exit_equity_value": exit_equity_value,
                            "sponsor_moic": moic,
                            "sponsor_irr": irr,
                            "net_leverage_at_exit": adjusted_net_debt / adjusted_ebitda if adjusted_ebitda else 0.0,
                        }
                    )
    return pd.DataFrame(rows)

