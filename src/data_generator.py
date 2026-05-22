from __future__ import annotations

import pandas as pd

from src.assumptions import load_assumptions
from src.utils import RAW_DATA_DIR, ensure_directories

HISTORICAL_FILE = RAW_DATA_DIR / "synthetic_historical_financials.csv"


def build_synthetic_historical_financials(assumptions: dict | None = None) -> pd.DataFrame:
    assumptions = assumptions or load_assumptions()
    years = assumptions["timeline"]["historical_years"]
    historical = assumptions["historical_financials"]

    rows = []
    previous_revenue = None
    for idx, year in enumerate(years):
        revenue = float(historical["revenue"][idx])
        gross_margin = float(historical["gross_margin"][idx])
        ebitda_margin = float(historical["ebitda_margin"][idx])
        capex = revenue * float(historical["capex_pct_revenue"][idx])
        working_capital_movement = float(historical["working_capital_movement"][idx])
        cash_taxes = float(historical["cash_taxes"][idx])
        ebitda = revenue * ebitda_margin
        free_cash_flow = ebitda - capex - working_capital_movement - cash_taxes

        rows.append(
            {
                "year": year,
                "revenue": revenue,
                "revenue_growth": None if previous_revenue is None else revenue / previous_revenue - 1,
                "gross_profit": revenue * gross_margin,
                "gross_margin": gross_margin,
                "ebitda": ebitda,
                "ebitda_margin": ebitda_margin,
                "capex": capex,
                "working_capital_movement": working_capital_movement,
                "cash_taxes": cash_taxes,
                "free_cash_flow": free_cash_flow,
                "cash_balance": float(historical["cash_balance"][idx]),
                "debt_balance": float(historical["debt_balance"][idx]),
            }
        )
        previous_revenue = revenue

    return pd.DataFrame(rows)


def save_synthetic_historical_financials(path=HISTORICAL_FILE) -> pd.DataFrame:
    ensure_directories()
    df = build_synthetic_historical_financials()
    df.to_csv(path, index=False)
    return df


def load_or_create_historical_financials() -> pd.DataFrame:
    ensure_directories()
    if HISTORICAL_FILE.exists():
        return pd.read_csv(HISTORICAL_FILE)
    return save_synthetic_historical_financials()


def main() -> None:
    df = save_synthetic_historical_financials()
    print(f"Generated {HISTORICAL_FILE} with {len(df)} historical periods.")


if __name__ == "__main__":
    main()

