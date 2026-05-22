from __future__ import annotations

import nbformat as nbf
import pandas as pd

from src.assumptions import flatten_assumptions, load_assumptions
from src.charts import generate_charts
from src.model import run_model
from src.recovery_analysis import recovery_range_by_scenario
from src.utils import (
    CHARTS_DIR,
    EXCEL_DIR,
    NOTEBOOKS_DIR,
    PROJECT_ROOT,
    REPORTS_DIR,
    ensure_directories,
    gbp,
    multiple,
    pct,
)

EXCEL_FILE = EXCEL_DIR / "credit_lbo_downside_model_outputs.xlsx"
MEMO_FILE = REPORTS_DIR / "investment_memo.md"
README_FILE = PROJECT_ROOT / "README.md"
NOTEBOOK_FILE = NOTEBOOKS_DIR / "model_walkthrough.ipynb"


def _scenario_metric(metrics: pd.DataFrame, scenario: str, column: str, position: str = "last") -> float:
    scenario_df = metrics[metrics["scenario"].eq(scenario)].sort_values("year")
    row = scenario_df.iloc[0] if position == "first" else scenario_df.iloc[-1]
    return float(row[column])


def _breach_years(covenants: pd.DataFrame, scenario: str) -> str:
    breaches = covenants[
        covenants["scenario"].eq(scenario) & covenants["status"].eq("BREACH")
    ]["year"].drop_duplicates()
    return ", ".join(breaches.tolist()) if len(breaches) else "None"


def _first_breach_year(covenants: pd.DataFrame, scenario: str) -> str:
    breaches = covenants[
        covenants["scenario"].eq(scenario) & covenants["status"].eq("BREACH")
    ]["year"].drop_duplicates()
    return breaches.iloc[0] if len(breaches) else "None"


def _recovery_range_text(recovery: pd.DataFrame, scenario: str) -> str:
    ranges = recovery_range_by_scenario(recovery)
    row = ranges[ranges["scenario"].eq(scenario)].iloc[0]
    return f"{row['min_lender_recovery_pct']:.0f}% to {row['max_lender_recovery_pct']:.0f}%"


def _lbo_row(lbo_returns: pd.DataFrame, scenario: str) -> pd.Series:
    return lbo_returns[lbo_returns["scenario"].eq(scenario)].iloc[0]


def _format_worksheet(writer: pd.ExcelWriter, sheet_name: str, df: pd.DataFrame) -> None:
    workbook = writer.book
    worksheet = writer.sheets[sheet_name]
    header_format = workbook.add_format(
        {"bold": True, "bg_color": "#1f4e79", "font_color": "white", "border": 1}
    )
    number_format = workbook.add_format({"num_format": "#,##0.0"})
    pct_format = workbook.add_format({"num_format": "0.0%"})

    for col_idx, column in enumerate(df.columns):
        worksheet.write(0, col_idx, column, header_format)
        width = max(12, min(32, len(str(column)) + 3))
        worksheet.set_column(col_idx, col_idx, width)
        if any(token in column for token in ["margin", "growth", "pct", "irr", "moic"]):
            worksheet.set_column(col_idx, col_idx, width, pct_format if "moic" not in column else number_format)
        elif pd.api.types.is_numeric_dtype(df[column]):
            worksheet.set_column(col_idx, col_idx, width, number_format)
    worksheet.freeze_panes(1, 0)


def create_excel_workbook(outputs: dict[str, pd.DataFrame], assumptions: dict) -> None:
    ensure_directories()
    sheet_map = {
        "Historical Financials": outputs["historical_financials"],
        "Assumptions": pd.DataFrame(flatten_assumptions(assumptions)),
        "Base Case": outputs["model_outputs_base"],
        "Downside Case": outputs["model_outputs_downside"],
        "Stress Case": outputs["model_outputs_stress"],
        "Debt Schedule": outputs["debt_schedule"],
        "Credit Metrics": outputs["credit_metrics"],
        "Covenant Analysis": outputs["covenant_analysis"],
        "Recovery Analysis": outputs["recovery_analysis"],
        "Restructuring Options": outputs["restructuring_options"],
        "Sources and Uses": outputs["sources_and_uses"],
        "LBO Returns": outputs["lbo_returns_analysis"],
        "Value Creation Bridge": outputs["value_creation_bridge"],
        "Exit Sensitivity": outputs["exit_returns_sensitivity"],
    }
    with pd.ExcelWriter(EXCEL_FILE, engine="xlsxwriter") as writer:
        for sheet_name, df in sheet_map.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            _format_worksheet(writer, sheet_name, df)


def build_headline_results(outputs: dict[str, pd.DataFrame]) -> dict[str, str]:
    metrics = outputs["credit_metrics"]
    covenants = outputs["covenant_analysis"]
    recovery = outputs["recovery_analysis"]
    restructuring = outputs["restructuring_options"]
    lbo = outputs["lbo_returns_analysis"]
    bridge = outputs["value_creation_bridge"]

    base_lbo = _lbo_row(lbo, "Base Case")
    downside_lbo = _lbo_row(lbo, "Downside Case")
    stress_lbo = _lbo_row(lbo, "Stress Case")
    vc_lbo = _lbo_row(lbo, "Value Creation Case")
    best_option = restructuring.sort_values("recommendation_rank").iloc[0]

    return {
        "base_leverage": f"{multiple(_scenario_metric(metrics, 'Base Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Base Case', 'net_leverage'))}",
        "downside_leverage": f"{multiple(_scenario_metric(metrics, 'Downside Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Downside Case', 'net_leverage'))}",
        "stress_leverage": f"{multiple(_scenario_metric(metrics, 'Stress Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Stress Case', 'net_leverage'))}",
        "base_breach_years": _breach_years(covenants, "Base Case"),
        "downside_breach_years": _breach_years(covenants, "Downside Case"),
        "stress_first_breach": _first_breach_year(covenants, "Stress Case"),
        "stress_breach_years": _breach_years(covenants, "Stress Case"),
        "base_recovery": _recovery_range_text(recovery, "Base Case"),
        "downside_recovery": _recovery_range_text(recovery, "Downside Case"),
        "stress_recovery": _recovery_range_text(recovery, "Stress Case"),
        "best_restructuring": f"{best_option['option']} ({multiple(best_option['ending_net_leverage'])} ending net leverage, {best_option['covenant_breach_status']})",
        "base_moic_irr": f"{multiple(base_lbo['sponsor_moic'])} / {pct(base_lbo['sponsor_irr'])}",
        "downside_moic_irr": f"{multiple(downside_lbo['sponsor_moic'])} / {pct(downside_lbo['sponsor_irr'])}",
        "stress_moic_irr": f"{multiple(stress_lbo['sponsor_moic'])} / {pct(stress_lbo['sponsor_irr'])}",
        "vc_moic_irr": f"{multiple(vc_lbo['sponsor_moic'])} / {pct(vc_lbo['sponsor_irr'])}",
        "vc_irr_uplift": pct(vc_lbo["sponsor_irr"] - base_lbo["sponsor_irr"]),
        "vc_moic_uplift": multiple(vc_lbo["sponsor_moic"] - base_lbo["sponsor_moic"]),
        "vc_driver": bridge.iloc[2]["bridge_item"],
    }


def write_investment_memo(outputs: dict[str, pd.DataFrame], assumptions: dict) -> None:
    metrics = outputs["credit_metrics"]
    covenants = outputs["covenant_analysis"]
    recovery = outputs["recovery_analysis"]
    lbo = outputs["lbo_returns_analysis"]
    sources = outputs["sources_and_uses"]
    restructuring = outputs["restructuring_options"]
    headlines = build_headline_results(outputs)

    base_lbo = _lbo_row(lbo, "Base Case")
    vc_lbo = _lbo_row(lbo, "Value Creation Case")
    sponsor_equity = float(
        sources.loc[sources["line_item"].eq("Sponsor Equity Contribution"), "amount_gbp_m"].iloc[0]
    )
    entry_ev = float(sources.loc[sources["line_item"].eq("Entry Enterprise Value"), "amount_gbp_m"].iloc[0])
    best_option = restructuring.sort_values("recommendation_rank").iloc[0]

    memo = f"""# Investment Memo: Credit Cashflow, LBO Returns & Downside Case Model

This memo is based on synthetic illustrative data for {assumptions['company']['name']}. It is not investment advice and does not represent a real borrower, lender facility or sponsor transaction.

## 1. Executive Summary
The model assesses a hypothetical leveraged acquisition of a synthetic software-enabled B2B services platform. The base case is cash generative and deleverages from {headlines['base_leverage']}, while the downside and stress cases test covenant pressure, liquidity strain, recovery outcomes and sponsor equity impairment.

## 2. Company Overview
{assumptions['company']['name']} is a fictional mid-market services platform with FY2024 revenue of {gbp(outputs['historical_financials'].iloc[-1]['revenue'])} and EBITDA of {gbp(outputs['historical_financials'].iloc[-1]['ebitda'])}. The model uses GBP millions and a five-year forecast period.

## 3. Historical Performance
Historical revenue increased from {gbp(outputs['historical_financials'].iloc[0]['revenue'])} to {gbp(outputs['historical_financials'].iloc[-1]['revenue'])}, with EBITDA margin improving to {pct(outputs['historical_financials'].iloc[-1]['ebitda_margin'])}. The historical profile supports a sponsor-backed credit story but still requires downside discipline due to opening leverage.

## 4. Base Case Forecast
The base case assumes modest revenue growth, stable to improving margins and cash sweep-led deleveraging. Net leverage declines from {headlines['base_leverage']}; no covenant breach is flagged. Base sponsor returns are {headlines['base_moic_irr']}.

## 5. Downside and Stress Case Risks
The downside case shows leverage moving from {headlines['downside_leverage']} and breach years of {headlines['downside_breach_years']}. The stress case moves from {headlines['stress_leverage']} and first breaches in {headlines['stress_first_breach']}, driven by EBITDA compression, higher interest cost and working capital drag.

## 6. Debt Capacity and Credit Metrics
Opening senior secured debt is {gbp(assumptions['opening_balance_sheet']['senior_secured_debt'])}, equal to {multiple(base_lbo['opening_gross_leverage'])} gross leverage on entry EBITDA. Base interest coverage remains acceptable, while stress coverage falls below minimum covenant levels in breach years.

## 7. Covenant Analysis
The model tests maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Base case breach years: {headlines['base_breach_years']}. Downside breach years: {headlines['downside_breach_years']}. Stress breach years: {headlines['stress_breach_years']}.

## 8. Liquidity and Debt-Service Capacity
Liquidity includes cash plus undrawn RCF availability. Minimum liquidity by scenario is {gbp(metrics[metrics['scenario'].eq('Base Case')]['minimum_liquidity'].min())} in base, {gbp(metrics[metrics['scenario'].eq('Downside Case')]['minimum_liquidity'].min())} in downside and {gbp(metrics[metrics['scenario'].eq('Stress Case')]['minimum_liquidity'].min())} in stress.

## 9. Recovery Analysis
Using trough EBITDA and 5.0x to 9.0x EV/EBITDA multiples, lender recovery ranges are {headlines['base_recovery']} in base, {headlines['downside_recovery']} in downside and {headlines['stress_recovery']} in stress. Stress case recoveries are impaired under low-multiple assumptions.

## 10. Restructuring Options
The restructuring module compares PIK interest, sponsor equity injection, debt haircut, asset sale, cost savings and a combined package. The top-ranked option is {headlines['best_restructuring']}. The package is assessed on liquidity, leverage, recovery and covenant status.

## 11. Lender Perspective
The lender focus is downside protection: covenant headroom, RCF utilisation, cash interest coverage, minimum liquidity and recovery under low valuation multiples. The model shows base case repayment capacity but clear stress-case need for amendments or balance sheet action.

## 12. Sponsor Perspective
The sponsor focus is exit optionality, deleveraging and equity value creation. Sponsor equity contribution is {gbp(sponsor_equity)} against entry enterprise value of {gbp(entry_ev)}. Base returns are {headlines['base_moic_irr']} and stress returns are {headlines['stress_moic_irr']}.

## 13. LBO Returns Analysis
The exit analysis calculates exit EBITDA, EV/EBITDA multiple, enterprise value, net debt, exit equity value, MOIC and IRR. Base exit enterprise value is {gbp(base_lbo['exit_enterprise_value'])}; base exit equity value is {gbp(base_lbo['exit_equity_value'])}.

## 14. Value Creation Plan
The value creation case layers in revenue growth improvement, EBITDA margin expansion, cost savings, working capital improvement and capex discipline. It improves sponsor returns to {headlines['vc_moic_irr']}, an uplift of {headlines['vc_moic_uplift']} MOIC and {headlines['vc_irr_uplift']} IRR versus base.

## 15. Sponsor Equity Returns
Downside returns fall to {headlines['downside_moic_irr']}; stress returns fall to {headlines['stress_moic_irr']}. The value creation case exit equity value is {gbp(vc_lbo['exit_equity_value'])}, supported by EBITDA growth, margin improvement and debt paydown.

## 16. Investment Committee Recommendation
Under base case assumptions, the credit is supportable with covenant monitoring and liquidity discipline. Under downside and stress cases, the lender should require early reporting triggers, amendment economics and credible restructuring levers. From the sponsor perspective, the investment case is most compelling where operating improvements convert into EBITDA growth and deleveraging.

## 17. Key Limitations
The dataset is synthetic and illustrative. The model is simplified versus a full lender or sponsor workbook and excludes detailed monthly cash flows, tax structuring, intercreditor waterfalls, accounting adjustments, diligence findings and legal documentation review.
"""
    MEMO_FILE.write_text(memo, encoding="utf-8")


def write_readme(outputs: dict[str, pd.DataFrame], assumptions: dict) -> None:
    headlines = build_headline_results(outputs)
    lbo = outputs["lbo_returns_analysis"]
    sources = outputs["sources_and_uses"]
    base_lbo = _lbo_row(lbo, "Base Case")
    vc_lbo = _lbo_row(lbo, "Value Creation Case")
    entry_ev = float(sources.loc[sources["line_item"].eq("Entry Enterprise Value"), "amount_gbp_m"].iloc[0])
    sponsor_equity = float(
        sources.loc[sources["line_item"].eq("Sponsor Equity Contribution"), "amount_gbp_m"].iloc[0]
    )

    readme = f"""# Credit Cashflow, LBO Returns & Downside Case Model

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
The model compares no restructuring, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined restructuring package. Best-ranked output: {headlines['best_restructuring']}.

## Recovery Analysis
Recovery is calculated using trough EBITDA and a 5.0x to 9.0x EV/EBITDA multiple range. Lender recovery ranges: base {headlines['base_recovery']}, downside {headlines['downside_recovery']}, stress {headlines['stress_recovery']}.

## LBO Returns Analysis
Entry enterprise value is {gbp(entry_ev)} at {multiple(base_lbo['entry_ev_ebitda_multiple'])} EBITDA. Sponsor equity contribution is {gbp(sponsor_equity)}. Base case sponsor return is {headlines['base_moic_irr']}; downside is {headlines['downside_moic_irr']}; stress is {headlines['stress_moic_irr']}.

## Value Creation Bridge
The value creation case adds growth uplift, EBITDA margin expansion, cost savings, working capital improvement and capex discipline. It improves sponsor returns to {headlines['vc_moic_irr']}, an uplift of {headlines['vc_moic_uplift']} MOIC and {headlines['vc_irr_uplift']} IRR versus base.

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
- Base case net leverage deleverages from {headlines['base_leverage']} by FY2029.
- Downside case net leverage moves from {headlines['downside_leverage']}; breach years: {headlines['downside_breach_years']}.
- Stress case net leverage moves from {headlines['stress_leverage']} and first breaches in {headlines['stress_first_breach']}.
- Lender recovery ranges from {headlines['stress_recovery']} in stress under trough EBITDA sensitivity, compared with {headlines['base_recovery']} in base.
- Base sponsor returns are {headlines['base_moic_irr']}; stress returns are {headlines['stress_moic_irr']}.
- Value creation improves sponsor returns to {headlines['vc_moic_irr']}.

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
- Base case deleveraged from {headlines['base_leverage']} over five years, while the stress case triggered a covenant breach in {headlines['stress_first_breach']} and lender recovery ranged from {headlines['stress_recovery']} under trough EBITDA multiple assumptions.
- Modelled sponsor returns across base, downside, stress and value creation cases, with base returns of {headlines['base_moic_irr']} and value creation returns of {headlines['vc_moic_irr']}.
"""
    README_FILE.write_text(readme, encoding="utf-8")


def write_notebook() -> None:
    notebook = nbf.v4.new_notebook()
    notebook["cells"] = [
        nbf.v4.new_markdown_cell(
            "# Credit Cashflow, LBO Returns & Downside Case Model\n\n"
            "This notebook provides a concise walkthrough of the synthetic model outputs."
        ),
        nbf.v4.new_code_cell(
            "from src.reporting import generate_reporting_pack\n\n"
            "outputs = generate_reporting_pack()\n"
            "outputs.keys()"
        ),
        nbf.v4.new_markdown_cell("## Scenario Forecast Outputs"),
        nbf.v4.new_code_cell(
            "outputs['combined_model_outputs'][['scenario','year','revenue','ebitda','free_cash_flow_before_debt_service','ending_cash','ending_net_debt']].head(10)"
        ),
        nbf.v4.new_markdown_cell("## Covenant Analysis"),
        nbf.v4.new_code_cell(
            "outputs['covenant_analysis'][['scenario','year','covenant','actual','threshold','headroom_pct','status']].head(20)"
        ),
        nbf.v4.new_markdown_cell("## Recovery Analysis"),
        nbf.v4.new_code_cell(
            "outputs['recovery_analysis'][outputs['recovery_analysis']['ebitda_case'].eq('trough')].head(15)"
        ),
        nbf.v4.new_markdown_cell("## Sources and Uses"),
        nbf.v4.new_code_cell("outputs['sources_and_uses']"),
        nbf.v4.new_markdown_cell("## LBO Returns"),
        nbf.v4.new_code_cell(
            "outputs['lbo_returns_analysis'][['scenario','exit_enterprise_value','exit_equity_value','sponsor_moic','sponsor_irr']]"
        ),
        nbf.v4.new_markdown_cell("## Value Creation Bridge"),
        nbf.v4.new_code_cell("outputs['value_creation_bridge']"),
        nbf.v4.new_markdown_cell("## Charts"),
        nbf.v4.new_code_cell(
            "from IPython.display import Image, display\n"
            "for chart in ['revenue_ebitda_by_scenario.png','leverage_by_scenario.png','moic_irr_by_exit_multiple.png']:\n"
            "    display(Image(filename=f'outputs/charts/{chart}'))"
        ),
    ]
    nbf.write(notebook, NOTEBOOK_FILE)


def generate_reporting_pack() -> dict[str, pd.DataFrame]:
    ensure_directories()
    assumptions = load_assumptions()
    outputs = run_model(save=True)
    generate_charts(outputs)
    create_excel_workbook(outputs, assumptions)
    write_investment_memo(outputs, assumptions)
    write_readme(outputs, assumptions)
    write_notebook()
    return outputs


def main() -> None:
    generate_reporting_pack()
    print(f"Generated Excel workbook: {EXCEL_FILE}")
    print(f"Generated investment memo: {MEMO_FILE}")
    print(f"Generated README: {README_FILE}")
    print(f"Generated notebook: {NOTEBOOK_FILE}")
    print(f"Generated charts in: {CHARTS_DIR}")


if __name__ == "__main__":
    main()
