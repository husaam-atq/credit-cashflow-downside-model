# Credit Cashflow, LBO Returns & Downside Case Model

## Overview
Python-based private credit, restructuring and PE investment analytics model for a synthetic leveraged mid-market company. The project is designed to feel like a Python version of an Excel private markets model: it links operating forecasts, debt service, covenants, liquidity, recovery, restructuring levers and sponsor returns into one case study.

**Synthetic-data disclaimer:** This project uses synthetic illustrative financials for a fictional leveraged company. It is designed to demonstrate private credit, restructuring and PE investment analytics workflows, not to provide investment advice or analyse a real borrower. Private credit facility, covenant and portfolio company data is often confidential, so synthetic data is used to demonstrate modelling logic and credit judgement.

## Why I Built This
Private credit and PE portfolio data is rarely public at facility and covenant level. This project uses a fictional borrower and transparent assumptions to demonstrate the modelling logic, credit judgement and sponsor-return thinking expected in direct lending, restructuring, PE portfolio monitoring, value creation analytics and private markets valuation roles.

## Use Case
- Direct lending and private credit underwriting.
- Restructuring and lender downside analysis.
- PE portfolio monitoring and value creation planning.
- LBO-style investment analytics and sponsor return sensitivity.
- Private markets valuation and portfolio analytics.

## Borrower, Sponsor and Lender Setup
The case study assumes a sponsor acquisition of Northstar Services Group Ltd, a fictional software-enabled B2B services platform. The borrower starts with FY2024 revenue of GBP 205.0m, EBITDA of GBP 34.0m, senior secured debt and an RCF. The lender focuses on downside protection, covenant headroom, liquidity and recovery. The sponsor focuses on entry valuation, exit value, deleveraging, MOIC, IRR and operating value creation.

## Model Features
- Three years of synthetic historical financials and a five-year forecast.
- Base, downside, stress and value creation cases.
- Debt schedule with cash interest, mandatory amortisation, optional cash sweep and RCF draw mechanics.
- Credit metrics including net leverage, gross leverage, interest coverage, fixed charge coverage, DSCR, liquidity runway and debt paydown.
- Covenant package covering maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage.
- Recovery sensitivity using trough EBITDA and EV/EBITDA multiple assumptions.
- Restructuring option comparison across PIK deferral, sponsor equity injection, debt haircut, asset sale, cost savings and a combined package.
- LBO sources and uses, exit valuation, sponsor MOIC/IRR and exit sensitivity.
- Value creation bridge from entry equity value to exit equity value.
- Streamlit dashboard, Excel-style workbook, charts and investment memo.

## Scenario Design
- **Base case:** modest revenue growth, stable margins, cash generation, covenant compliance and deleveraging.
- **Downside case:** weaker trading, margin compression and working capital drag; covenant breaches occur in FY2026, FY2027 but liquidity remains positive.
- **Stress case:** revenue contraction, EBITDA pressure, higher interest cost and liquidity exhaustion; covenant breaches occur in FY2025, FY2026, FY2027, FY2028, FY2029 and sponsor equity is wiped out.
- **Value creation case:** revenue growth improvement, margin expansion, cost savings, working capital improvement, capex discipline and debt paydown improve sponsor returns.

## Headline Results
- Base case net leverage deleverages from 4.0x -> 3.4x -> 2.8x -> 2.2x -> 1.7x by FY2029, with no covenant breach.
- Downside net leverage moves from 4.9x -> 5.1x -> 4.8x -> 4.4x -> 3.9x; minimum covenant headroom falls to -4.3% and breach years are FY2026, FY2027.
- Stress net leverage moves from 6.8x -> 8.5x -> 8.5x -> 7.6x -> 6.8x; interest coverage troughs at 1.0x and liquidity shortfall peaks at GBP 18.6m.
- Minimum liquidity is GBP 42.1m in base, GBP 38.3m in downside and GBP 0.0m in stress.
- Lender recovery ranges are base 100% to 100%, downside 89% to 100% and stress 54% to 98%.
- Entry enterprise value is GBP 306.3m at 9.0x EBITDA, with sponsor equity contribution of GBP 162.2m and opening gross leverage of 4.8x.
- Sponsor returns are base 1.9x / 14.0%, downside 0.7x / -6.0%, stress 0.0x / -100.0% and value creation 3.1x / 25.1%.

## Lender Perspective
The lender view focuses on whether the borrower can service debt, maintain covenant headroom and preserve recovery value through a downturn. The base case is credit-supportive because cash generation reduces net leverage from 4.0x to 1.7x and liquidity remains above the minimum threshold. The downside case is a credible monitoring case because headroom is tight and covenants breach in FY2026, FY2027. The stress case creates a genuine restructuring problem: liquidity falls to GBP 0.0m, lender recovery falls to 54% to 98% and covenant breaches persist through the forecast.

## Sponsor Perspective
The sponsor view focuses on entry valuation, EBITDA growth, deleveraging and exit value. The base case generates exit enterprise value of GBP 389.0m, exit equity value of GBP 312.4m and returns of 1.9x / 14.0%. The downside case reduces sponsor returns to 0.7x / -6.0%. The stress case wipes out sponsor equity in the model because exit enterprise value is insufficient after debt. The value creation case improves exit equity value to GBP 497.0m and returns to 3.1x / 25.1%.

## Covenant Analysis
Covenants include maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Warning flags are triggered when headroom is below the configured buffer. Base minimum headroom is 13.9%; downside minimum headroom is -4.3%; stress minimum headroom is -100.0%.

## Liquidity and Debt-Service Capacity
The debt schedule links free cash flow before debt service to interest, amortisation, cash sweep, RCF draw / repayment and ending cash. Stress case RCF usage and liquidity shortfalls demonstrate why liquidity analysis matters alongside covenant testing.

## Recovery Analysis
Recovery is calculated using trough EBITDA and a 5.0x to 9.0x EV/EBITDA multiple range. Lender recovery is fully covered in base, partly impaired in downside under low-multiple assumptions and meaningfully impaired in stress.

## Restructuring Analysis
The model compares no restructuring, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined restructuring package. Best-ranked output: Combined Restructuring Package (GBP 69.5m ending liquidity, 2.8x net leverage, PASS). The combined package is strongest because it combines new liquidity, lower debt burden and operating improvement. PIK-only is weaker: PIK Interest / Deferral (6.8x net leverage, 80.5% lender recovery, BREACH).

## LBO Returns Analysis
The LBO module builds a sources and uses schedule, entry valuation, exit enterprise value, exit equity value, MOIC and IRR by scenario. It also includes exit sensitivity by multiple, EBITDA factor, entry multiple and interest-rate shock.

## Value Creation Bridge
The value creation bridge explains the movement from entry equity value to exit equity value. Main drivers are EBITDA growth of GBP 105.6m, operational / margin improvement of GBP 112.2m, debt paydown of GBP 102.9m and cash accumulation of GBP 25.0m.

## Dashboard Preview
Run the dashboard with:

```bash
streamlit run dashboard/app.py
```

On Windows, if command aliases are not on PATH:

```bash
py -m streamlit run dashboard/app.py
```

Dashboard tabs cover credit forecast, covenant and liquidity, recovery analysis, restructuring options, LBO returns, value creation bridge and investment memo summary.

## Example Outputs
- Excel workbook: `outputs/excel/credit_lbo_downside_model_outputs.xlsx`
- Investment memo: `outputs/reports/investment_memo.md`
- Charts: `outputs/charts/`
- Processed CSV outputs: `data/processed/`

![Revenue and EBITDA by scenario](outputs/charts/revenue_ebitda_by_scenario.png)
![Net leverage by scenario](outputs/charts/leverage_by_scenario.png)
![Sponsor returns sensitivity](outputs/charts/moic_irr_by_exit_multiple.png)

## Project Structure
```text
data/assumptions/         YAML assumptions
data/raw/                 synthetic historical financials
data/processed/           model output CSVs
outputs/charts/           PNG charts
outputs/excel/            Excel-style workbook
outputs/reports/          investment memo
src/                      model engine and analytics modules
dashboard/                Streamlit dashboard
tests/                    pytest coverage
notebooks/                model walkthrough notebook
```

## How to Run
```bash
pip install -r requirements.txt
python -m src.data_generator
python -m src.model
python -m src.reporting
pytest
streamlit run dashboard/app.py
```

Windows fallback:

```bash
py -m src.data_generator
py -m src.model
py -m src.reporting
py -m pytest
py -m streamlit run dashboard/app.py
```

## Tests
The test suite covers model output structure, debt schedule constraints, cash and debt reconciliation, interest linkage, covenant breach flags, recovery bounds, restructuring impacts, sources and uses balancing, MOIC/IRR calculations, value creation bridge reconciliation and downside return behaviour.

## Limitations
This is a synthetic, illustrative model. It excludes monthly liquidity modelling, detailed tax structuring, full debt documentation, intercreditor waterfalls, legal diligence, process costs, management adjustments and third-party valuation evidence. Results are assumption-driven and should not be interpreted as real investment analysis.

## Future Enhancements
- Monthly cashflow and borrowing base analysis.
- Multi-tranche debt waterfall and intercreditor analysis.
- Management case upload template.
- Two-dimensional heatmaps for EBITDA, leverage, recovery and exit multiple sensitivity.
- Covenant amendment fee and restructuring economics module.

## CV Bullet
Credit Cashflow, LBO Returns & Downside Case Model | Python, pandas, Streamlit
- Built a Python/Excel-style private credit and PE investment analytics model for a synthetic leveraged company, forecasting revenue, EBITDA, free cash flow, liquidity and debt-service capacity across base, downside and stress cases. Modelled base-case deleveraging from 4.0x to 1.7x net debt/EBITDA, downside covenant breaches in FY2026, FY2027, stress-case lender recovery of 54% to 98%, and sponsor returns from 1.9x / 14.0% in the base case to 3.1x / 25.1% under a value creation case.

Short version:
- Built a Python/Excel-style credit and LBO model for a synthetic leveraged company, analysing cashflow, leverage, covenant headroom, lender recovery, restructuring options and sponsor MOIC/IRR across base, downside, stress and value creation cases.
