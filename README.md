# Credit Cashflow, LBO Returns & Downside Case Model

## Overview
Python-based private credit, restructuring and PE investment analytics model for a synthetic leveraged mid-market company. The project is designed to feel like a Python version of an Excel-style credit and LBO workbook.

All borrower, facility and transaction data is synthetic and illustrative. This project is not investment advice and should not be interpreted as real investment analysis.

## Why I Built This
The project demonstrates cashflow forecasting, covenant analysis, liquidity monitoring, lender recovery analysis, restructuring option assessment, sponsor return analysis and PE-style value creation analytics in one joined-up case study.

## Use Case
- Direct lending and private credit underwriting.
- Restructuring and lender downside analysis.
- PE portfolio monitoring and value creation analytics.
- Private markets valuation and investment analytics.

## Model Features
- Three years of synthetic historical financials.
- Five-year forecast across base, downside and stress cases.
- Debt schedule with cash interest, amortisation, optional cash sweep and RCF draw mechanics.
- Credit metrics, covenant headroom, liquidity runway and debt-service coverage.
- Recovery analysis by EV/EBITDA multiple and trough EBITDA.
- Restructuring option comparison.
- LBO sources and uses, exit valuation, MOIC and IRR analysis.
- Value creation bridge from entry equity value to exit equity value.
- Streamlit dashboard and Excel-style output workbook.

## Scenario Design
- Base case: modest growth, stable margins, cash generation and deleveraging.
- Downside case: weaker trading, margin compression, working capital drag and covenant pressure.
- Stress case: material EBITDA decline, higher interest cost, liquidity strain and impaired recoveries.

## Credit Metrics
The model calculates revenue growth, EBITDA margin, free cash flow conversion, gross debt, net debt, gross leverage, net leverage, interest coverage, fixed charge coverage, DSCR, liquidity runway and debt paydown.

## Covenant Analysis
Covenants include maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Warning flags trigger when headroom is below the configured buffer.

## Restructuring Analysis
The model compares no restructuring, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined restructuring package. Best-ranked output: Combined Restructuring Package (2.8x ending net leverage, PASS).

## Recovery Analysis
Recovery is calculated using trough EBITDA and a 5.0x to 9.0x EV/EBITDA multiple range. Lender recovery ranges: base 100% to 100%, downside 89% to 100%, stress 54% to 98%.

## LBO Returns Analysis
Entry enterprise value is GBP 306.3m at 9.0x EBITDA. Sponsor equity contribution is GBP 162.2m. Base case sponsor return is 1.9x / 14.0%; downside is 0.7x / -6.0%; stress is 0.0x / -100.0%.

## Value Creation Bridge
The value creation case adds growth uplift, EBITDA margin expansion, cost savings, working capital improvement and capex discipline. It improves sponsor returns to 3.1x / 25.1%, an uplift of 1.1x MOIC and 11.1% IRR versus base.

## Sponsor Equity Case
The sponsor case is sensitive to exit multiple, exit EBITDA and debt paydown. The exit sensitivity table shows MOIC, IRR, exit equity value and net leverage at exit across multiple operating and valuation assumptions.

## Credit vs Equity Perspective
The lender view focuses on downside protection, liquidity, covenant headroom and recovery. The sponsor view focuses on equity upside, exit optionality, deleveraging and operational value creation.

## Dashboard Preview
Run the dashboard with:

```bash
streamlit run dashboard/app.py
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

## Headline Results
- Base case net leverage deleverages from 4.0x to 1.7x by FY2029.
- Downside case net leverage moves from 4.9x to 3.9x; breach years: FY2026, FY2027.
- Stress case net leverage moves from 6.8x to 6.8x and first breaches in FY2025.
- Lender recovery ranges from 54% to 98% in stress under trough EBITDA sensitivity, compared with 100% to 100% in base.
- Base sponsor returns are 1.9x / 14.0%; stress returns are 0.0x / -100.0%.
- Value creation improves sponsor returns to 3.1x / 25.1%.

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

## Tests
The test suite covers model output structure, debt schedule constraints, interest linkage, covenant breach flags, recovery bounds, restructuring impacts, sources and uses balancing, MOIC/IRR calculations, value creation bridge reconciliation and downside return behaviour.

## Limitations
This is a synthetic, illustrative model. It excludes monthly liquidity modelling, detailed tax structuring, full debt documentation, intercreditor waterfalls, legal diligence, management adjustments and third-party valuation evidence.

## Future Enhancements
- Monthly cashflow and covenant testing.
- Multi-tranche debt waterfall and intercreditor analysis.
- Management case upload template.
- Sensitivity heatmaps for leverage, EBITDA and exit multiples.
- Documentation tracker for lender diligence.

## CV Bullet
Credit Cashflow, LBO Returns & Downside Case Model | Python, pandas, Streamlit
- Built a Python/Excel-style private credit and PE investment analytics model for a synthetic leveraged company, forecasting revenue, EBITDA, working capital, free cash flow, liquidity runway and debt-service capacity across base, downside and stress cases. Analysed net leverage, interest coverage, covenant headroom, lender recovery, restructuring options, LBO returns, MOIC/IRR sensitivity and value creation drivers including margin expansion, debt paydown and exit multiple assumptions.
- Base case deleveraged from 4.0x to 1.7x over five years, while the stress case triggered a covenant breach in FY2025 and lender recovery ranged from 54% to 98% under trough EBITDA multiple assumptions.
- Modelled sponsor returns across base, downside, stress and value creation cases, with base returns of 1.9x / 14.0% and value creation returns of 3.1x / 25.1%.
