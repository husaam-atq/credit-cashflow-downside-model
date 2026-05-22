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
SYNTHETIC_DISCLAIMER = (
    "This project uses synthetic illustrative financials for a fictional leveraged company. "
    "It is designed to demonstrate private credit, restructuring and PE investment analytics "
    "workflows, not to provide investment advice or analyse a real borrower. Private credit "
    "facility, covenant and portfolio company data is often confidential, so synthetic data is "
    "used to demonstrate modelling logic and credit judgement."
)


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


def _metric_trajectory(
    df: pd.DataFrame,
    scenario: str,
    column: str,
    formatter,
) -> str:
    values = df[df["scenario"].eq(scenario)].sort_values("year")[column]
    return " -> ".join(formatter(float(value)) for value in values)


def _min_headroom(covenants: pd.DataFrame, scenario: str) -> str:
    value = float(covenants[covenants["scenario"].eq(scenario)]["headroom_pct"].min())
    return pct(value)


def _source_value(sources: pd.DataFrame, line_item: str) -> float:
    return float(sources.loc[sources["line_item"].eq(line_item), "amount_gbp_m"].iloc[0])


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
    headlines = build_headline_results(outputs)
    executive_summary = pd.DataFrame(
        [
            ("Synthetic Data Disclaimer", SYNTHETIC_DISCLAIMER),
            ("Base Net Leverage", headlines["base_leverage_trajectory"]),
            ("Downside Breach Years", headlines["downside_breach_years"]),
            ("Stress Breach Years", headlines["stress_breach_years"]),
            ("Minimum Liquidity - Base", headlines["base_min_liquidity"]),
            ("Minimum Liquidity - Downside", headlines["downside_min_liquidity"]),
            ("Minimum Liquidity - Stress", headlines["stress_min_liquidity"]),
            ("Stress Lender Recovery", headlines["stress_recovery"]),
            ("Best Restructuring Option", headlines["best_restructuring"]),
            ("Base Sponsor Return", headlines["base_moic_irr"]),
            ("Value Creation Sponsor Return", headlines["vc_moic_irr"]),
        ],
        columns=["line_item", "value"],
    )
    sheet_map = {
        "Executive Summary": executive_summary,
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
    financials = outputs["combined_model_outputs"]
    metrics = outputs["credit_metrics"]
    covenants = outputs["covenant_analysis"]
    recovery = outputs["recovery_analysis"]
    restructuring = outputs["restructuring_options"]
    lbo = outputs["lbo_returns_analysis"]
    bridge = outputs["value_creation_bridge"]
    sources = outputs["sources_and_uses"]

    base_lbo = _lbo_row(lbo, "Base Case")
    downside_lbo = _lbo_row(lbo, "Downside Case")
    stress_lbo = _lbo_row(lbo, "Stress Case")
    vc_lbo = _lbo_row(lbo, "Value Creation Case")
    best_option = restructuring.sort_values("recommendation_rank").iloc[0]
    weakest_option = restructuring.sort_values("ranking_score").iloc[0]

    return {
        "base_leverage": f"{multiple(_scenario_metric(metrics, 'Base Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Base Case', 'net_leverage'))}",
        "downside_leverage": f"{multiple(_scenario_metric(metrics, 'Downside Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Downside Case', 'net_leverage'))}",
        "stress_leverage": f"{multiple(_scenario_metric(metrics, 'Stress Case', 'net_leverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Stress Case', 'net_leverage'))}",
        "base_leverage_trajectory": _metric_trajectory(metrics, "Base Case", "net_leverage", multiple),
        "downside_leverage_trajectory": _metric_trajectory(metrics, "Downside Case", "net_leverage", multiple),
        "stress_leverage_trajectory": _metric_trajectory(metrics, "Stress Case", "net_leverage", multiple),
        "base_interest_coverage": f"{multiple(_scenario_metric(metrics, 'Base Case', 'interest_coverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Base Case', 'interest_coverage'))}",
        "downside_interest_coverage": f"{multiple(_scenario_metric(metrics, 'Downside Case', 'interest_coverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Downside Case', 'interest_coverage'))}",
        "stress_interest_coverage": f"{multiple(_scenario_metric(metrics, 'Stress Case', 'interest_coverage', 'first'))} to {multiple(_scenario_metric(metrics, 'Stress Case', 'interest_coverage'))}",
        "stress_interest_trough": multiple(float(metrics[metrics["scenario"].eq("Stress Case")]["interest_coverage"].min())),
        "base_min_liquidity": gbp(float(metrics[metrics["scenario"].eq("Base Case")]["minimum_liquidity"].min())),
        "downside_min_liquidity": gbp(float(metrics[metrics["scenario"].eq("Downside Case")]["minimum_liquidity"].min())),
        "stress_min_liquidity": gbp(float(metrics[metrics["scenario"].eq("Stress Case")]["minimum_liquidity"].min())),
        "stress_peak_liquidity_shortfall": gbp(float(financials[financials["scenario"].eq("Stress Case")]["liquidity_shortfall"].max())),
        "base_min_headroom": _min_headroom(covenants, "Base Case"),
        "downside_min_headroom": _min_headroom(covenants, "Downside Case"),
        "stress_min_headroom": _min_headroom(covenants, "Stress Case"),
        "base_breach_years": _breach_years(covenants, "Base Case"),
        "downside_breach_years": _breach_years(covenants, "Downside Case"),
        "stress_first_breach": _first_breach_year(covenants, "Stress Case"),
        "stress_breach_years": _breach_years(covenants, "Stress Case"),
        "base_recovery": _recovery_range_text(recovery, "Base Case"),
        "downside_recovery": _recovery_range_text(recovery, "Downside Case"),
        "stress_recovery": _recovery_range_text(recovery, "Stress Case"),
        "best_restructuring": f"{best_option['option']} ({gbp(best_option['ending_liquidity'])} ending liquidity, {multiple(best_option['ending_net_leverage'])} net leverage, {best_option['covenant_breach_status']})",
        "weakest_restructuring": f"{weakest_option['option']} ({multiple(weakest_option['ending_net_leverage'])} net leverage, {weakest_option['lender_recovery_pct']:.1f}% lender recovery, {weakest_option['covenant_breach_status']})",
        "entry_ev": gbp(_source_value(sources, "Entry Enterprise Value")),
        "entry_multiple": multiple(base_lbo["entry_ev_ebitda_multiple"]),
        "sponsor_equity": gbp(_source_value(sources, "Sponsor Equity Contribution")),
        "opening_leverage": multiple(base_lbo["opening_gross_leverage"]),
        "base_exit_ev": gbp(base_lbo["exit_enterprise_value"]),
        "base_exit_equity": gbp(base_lbo["exit_equity_value"]),
        "vc_exit_ev": gbp(vc_lbo["exit_enterprise_value"]),
        "vc_exit_equity": gbp(vc_lbo["exit_equity_value"]),
        "base_moic_irr": f"{multiple(base_lbo['sponsor_moic'])} / {pct(base_lbo['sponsor_irr'])}",
        "downside_moic_irr": f"{multiple(downside_lbo['sponsor_moic'])} / {pct(downside_lbo['sponsor_irr'])}",
        "stress_moic_irr": f"{multiple(stress_lbo['sponsor_moic'])} / {pct(stress_lbo['sponsor_irr'])}",
        "vc_moic_irr": f"{multiple(vc_lbo['sponsor_moic'])} / {pct(vc_lbo['sponsor_irr'])}",
        "vc_irr_uplift": pct(vc_lbo["sponsor_irr"] - base_lbo["sponsor_irr"]),
        "vc_moic_uplift": multiple(vc_lbo["sponsor_moic"] - base_lbo["sponsor_moic"]),
        "ebitda_growth_driver": gbp(float(bridge[bridge["bridge_item"].eq("EBITDA Growth")]["amount_gbp_m"].iloc[0])),
        "margin_driver": gbp(float(bridge[bridge["bridge_item"].eq("Operational Improvement / Margin Expansion")]["amount_gbp_m"].iloc[0])),
        "debt_paydown_driver": gbp(float(bridge[bridge["bridge_item"].eq("Debt Paydown / Deleveraging")]["amount_gbp_m"].iloc[0])),
        "cash_driver": gbp(float(bridge[bridge["bridge_item"].eq("Cash Accumulation")]["amount_gbp_m"].iloc[0])),
    }


def write_investment_memo(outputs: dict[str, pd.DataFrame], assumptions: dict) -> None:
    metrics = outputs["credit_metrics"]
    covenants = outputs["covenant_analysis"]
    lbo = outputs["lbo_returns_analysis"]
    sources = outputs["sources_and_uses"]
    headlines = build_headline_results(outputs)

    base_lbo = _lbo_row(lbo, "Base Case")
    vc_lbo = _lbo_row(lbo, "Value Creation Case")
    sponsor_equity = float(
        sources.loc[sources["line_item"].eq("Sponsor Equity Contribution"), "amount_gbp_m"].iloc[0]
    )
    entry_ev = float(sources.loc[sources["line_item"].eq("Entry Enterprise Value"), "amount_gbp_m"].iloc[0])

    memo = f"""# Investment Memo: Credit Cashflow, LBO Returns & Downside Case Model

**Synthetic-data disclaimer:** {SYNTHETIC_DISCLAIMER}

## 1. Executive Summary
The model assesses a hypothetical sponsor acquisition of {assumptions['company']['name']}, a fictional software-enabled B2B services platform. The base case is credit-supportive: net leverage deleverages from {headlines['base_leverage']}, interest coverage improves from {headlines['base_interest_coverage']} and no covenant breach is flagged. The downside case creates a realistic lender monitoring issue, with net leverage moving from {headlines['downside_leverage']}, minimum covenant headroom of {headlines['downside_min_headroom']} and breaches in {headlines['downside_breach_years']}. The stress case causes liquidity exhaustion, covenant breaches in {headlines['stress_breach_years']}, impaired lender recovery of {headlines['stress_recovery']} and sponsor equity impairment.

## 2. Company Overview
{assumptions['company']['name']} is a fictional mid-market services business with FY2024 revenue of {gbp(outputs['historical_financials'].iloc[-1]['revenue'])} and EBITDA of {gbp(outputs['historical_financials'].iloc[-1]['ebitda'])}. The case study assumes a sponsor-backed acquisition funded with senior secured debt, minimum cash and an undrawn revolving credit facility. The lender underwrites downside protection; the sponsor assesses exit value, deleveraging and operating value creation.

## 3. Historical Performance
Historical revenue increased from {gbp(outputs['historical_financials'].iloc[0]['revenue'])} to {gbp(outputs['historical_financials'].iloc[-1]['revenue'])}, with EBITDA margin improving to {pct(outputs['historical_financials'].iloc[-1]['ebitda_margin'])}. The historical profile supports a cash-generative credit story, but opening leverage of {headlines['opening_leverage']} means covenant headroom and liquidity remain important lender controls.

## 4. Base Case Forecast
The base case assumes modest revenue growth, stable to improving margins and cash sweep-led debt reduction. Net leverage trajectory is {headlines['base_leverage_trajectory']}; minimum covenant headroom remains positive at {headlines['base_min_headroom']}; minimum liquidity is {headlines['base_min_liquidity']}. This supports a lendable base case with improving debt capacity rather than a static high-leverage capital structure.

## 5. Downside and Stress Case Risks
The downside case is a pressure case rather than a collapse case. Net leverage trajectory is {headlines['downside_leverage_trajectory']}; interest coverage moves from {headlines['downside_interest_coverage']}; covenant breaches occur in {headlines['downside_breach_years']} before recovery in later years. The stress case assumes a commercially plausible operating shock: lower revenue, EBITDA margin compression, working capital pressure and higher debt cost. Net leverage trajectory is {headlines['stress_leverage_trajectory']}; stress interest coverage troughs at {headlines['stress_interest_trough']}; liquidity shortfall peaks at {headlines['stress_peak_liquidity_shortfall']}.

## 6. Debt Capacity and Credit Metrics
Opening senior secured debt is {gbp(assumptions['opening_balance_sheet']['senior_secured_debt'])}, equal to {multiple(base_lbo['opening_gross_leverage'])} gross leverage on entry EBITDA. In the base case, free cash flow supports amortisation and optional cash sweep. In the downside case, thinner EBITDA and working capital drag reduce debt-service capacity. In stress, the RCF is drawn and the company cannot maintain minimum liquidity without stakeholder action.

## 7. Covenant Analysis
The covenant package tests maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Base case breach years: {headlines['base_breach_years']}. Downside breach years: {headlines['downside_breach_years']}. Stress breach years: {headlines['stress_breach_years']}. The downside case is useful for lender monitoring because it shows near-term covenant pressure without immediately destroying enterprise value.

## 8. Liquidity and Debt-Service Capacity
Liquidity includes cash plus undrawn RCF availability. Minimum liquidity by scenario is {gbp(metrics[metrics['scenario'].eq('Base Case')]['minimum_liquidity'].min())} in base, {gbp(metrics[metrics['scenario'].eq('Downside Case')]['minimum_liquidity'].min())} in downside and {gbp(metrics[metrics['scenario'].eq('Stress Case')]['minimum_liquidity'].min())} in stress. Stress liquidity falls to zero, making the case a restructuring trigger rather than a simple covenant waiver.

## 9. Recovery Analysis
Using trough EBITDA and 5.0x to 9.0x EV/EBITDA multiples, lender recovery ranges are {headlines['base_recovery']} in base, {headlines['downside_recovery']} in downside and {headlines['stress_recovery']} in stress. The stress case shows why lender downside analysis cannot stop at covenant compliance: valuation multiple compression and lower trough EBITDA can impair recovery even before considering process costs.

## 10. Restructuring Options
The restructuring module compares no action, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined package. The top-ranked option is {headlines['best_restructuring']}. The package works because it shares the burden across liquidity support, balance sheet repair and operational improvement. PIK-only is weaker at {headlines['weakest_restructuring']} because it preserves cash short term but increases debt claims and does not fix leverage.

## 11. Lender Perspective
The lender focus is downside protection: leverage, cash interest coverage, fixed charge coverage, minimum liquidity, RCF availability and recovery under low valuation multiples. The base case supports repayment capacity. The downside case would likely require heightened reporting, amendment economics or a covenant reset. The stress case would require a funded solution, asset sale, sponsor support or liability management plan.

## 12. Sponsor Perspective
The sponsor focus is entry valuation, exit optionality, EBITDA growth, margin improvement and deleveraging. Sponsor equity contribution is {gbp(sponsor_equity)} against entry enterprise value of {gbp(entry_ev)}. Base returns are {headlines['base_moic_irr']}. Downside returns fall to {headlines['downside_moic_irr']}. Stress returns fall to {headlines['stress_moic_irr']}, which is mathematically consistent with exit enterprise value being insufficient to cover net debt.

## 13. LBO Returns Analysis
The entry valuation is {headlines['entry_ev']} at {headlines['entry_multiple']} EBITDA, funded with sponsor equity of {headlines['sponsor_equity']} and senior secured debt. The base exit case generates enterprise value of {gbp(base_lbo['exit_enterprise_value'])}, exit equity value of {gbp(base_lbo['exit_equity_value'])} and sponsor returns of {headlines['base_moic_irr']}.

## 14. Value Creation Plan
The value creation case layers in revenue growth improvement, EBITDA margin expansion, cost savings, working capital improvement and capex discipline. It improves sponsor returns to {headlines['vc_moic_irr']}, an uplift of {headlines['vc_moic_uplift']} MOIC and {headlines['vc_irr_uplift']} IRR versus base. Main value drivers are operational / margin improvement of {headlines['margin_driver']}, EBITDA growth of {headlines['ebitda_growth_driver']}, debt paydown of {headlines['debt_paydown_driver']} and cash accumulation of {headlines['cash_driver']}.

## 15. Sponsor Equity Returns
Downside returns fall materially because lower EBITDA and exit multiple assumptions leave less equity value after debt repayment. Stress wipes out sponsor equity in the model because exit enterprise value is below net debt. The value creation case exit enterprise value is {gbp(vc_lbo['exit_enterprise_value'])}, and exit equity value is {gbp(vc_lbo['exit_equity_value'])}.

## 16. Investment Committee Recommendation
Under base case assumptions, the credit is supportable with covenant monitoring, liquidity discipline and cash sweep protection. Under downside and stress cases, the lender should require early reporting triggers, amendment economics and a credible contingency plan. From the sponsor perspective, the investment case is investable only if operational improvements convert into EBITDA growth, cash generation and deleveraging. The committee recommendation would be to underwrite the base case, size debt to the downside case and pre-negotiate restructuring levers for stress.

## 17. Key Limitations
The dataset is synthetic and illustrative. The model is simplified versus a full lender or sponsor workbook and excludes monthly cash flows, tax structuring, intercreditor waterfalls, legal documentation review, process costs, management adjustments, diligence findings and third-party valuation evidence.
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
Python-based private credit, restructuring and PE investment analytics model for a synthetic leveraged mid-market company. The project is designed to feel like a Python version of an Excel private markets model: it links operating forecasts, debt service, covenants, liquidity, recovery, restructuring levers and sponsor returns into one case study.

**Synthetic-data disclaimer:** {SYNTHETIC_DISCLAIMER}

## Why I Built This
Private credit and PE portfolio data is rarely public at facility and covenant level. This project uses a fictional borrower and transparent assumptions to demonstrate the modelling logic, credit judgement and sponsor-return thinking expected in direct lending, restructuring, PE portfolio monitoring, value creation analytics and private markets valuation roles.

## Use Case
- Direct lending and private credit underwriting.
- Restructuring and lender downside analysis.
- PE portfolio monitoring and value creation planning.
- LBO-style investment analytics and sponsor return sensitivity.
- Private markets valuation and portfolio analytics.

## Borrower, Sponsor and Lender Setup
The case study assumes a sponsor acquisition of Northstar Services Group Ltd, a fictional software-enabled B2B services platform. The borrower starts with FY2024 revenue of {gbp(outputs['historical_financials'].iloc[-1]['revenue'])}, EBITDA of {gbp(outputs['historical_financials'].iloc[-1]['ebitda'])}, senior secured debt and an RCF. The lender focuses on downside protection, covenant headroom, liquidity and recovery. The sponsor focuses on entry valuation, exit value, deleveraging, MOIC, IRR and operating value creation.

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
- **Downside case:** weaker trading, margin compression and working capital drag; covenant breaches occur in {headlines['downside_breach_years']} but liquidity remains positive.
- **Stress case:** revenue contraction, EBITDA pressure, higher interest cost and liquidity exhaustion; covenant breaches occur in {headlines['stress_breach_years']} and sponsor equity is wiped out.
- **Value creation case:** revenue growth improvement, margin expansion, cost savings, working capital improvement, capex discipline and debt paydown improve sponsor returns.

## Headline Results
- Base case net leverage deleverages from {headlines['base_leverage_trajectory']} by FY2029, with no covenant breach.
- Downside net leverage moves from {headlines['downside_leverage_trajectory']}; minimum covenant headroom falls to {headlines['downside_min_headroom']} and breach years are {headlines['downside_breach_years']}.
- Stress net leverage moves from {headlines['stress_leverage_trajectory']}; interest coverage troughs at {headlines['stress_interest_trough']} and liquidity shortfall peaks at {headlines['stress_peak_liquidity_shortfall']}.
- Minimum liquidity is {headlines['base_min_liquidity']} in base, {headlines['downside_min_liquidity']} in downside and {headlines['stress_min_liquidity']} in stress.
- Lender recovery ranges are base {headlines['base_recovery']}, downside {headlines['downside_recovery']} and stress {headlines['stress_recovery']}.
- Entry enterprise value is {headlines['entry_ev']} at {headlines['entry_multiple']} EBITDA, with sponsor equity contribution of {headlines['sponsor_equity']} and opening gross leverage of {headlines['opening_leverage']}.
- Sponsor returns are base {headlines['base_moic_irr']}, downside {headlines['downside_moic_irr']}, stress {headlines['stress_moic_irr']} and value creation {headlines['vc_moic_irr']}.

## Lender Perspective
The lender view focuses on whether the borrower can service debt, maintain covenant headroom and preserve recovery value through a downturn. The base case is credit-supportive because cash generation reduces net leverage from {headlines['base_leverage']} and liquidity remains above the minimum threshold. The downside case is a credible monitoring case because headroom is tight and covenants breach in {headlines['downside_breach_years']}. The stress case creates a genuine restructuring problem: liquidity falls to {headlines['stress_min_liquidity']}, lender recovery falls to {headlines['stress_recovery']} and covenant breaches persist through the forecast.

## Sponsor Perspective
The sponsor view focuses on entry valuation, EBITDA growth, deleveraging and exit value. The base case generates exit enterprise value of {headlines['base_exit_ev']}, exit equity value of {headlines['base_exit_equity']} and returns of {headlines['base_moic_irr']}. The downside case reduces sponsor returns to {headlines['downside_moic_irr']}. The stress case wipes out sponsor equity in the model because exit enterprise value is insufficient after debt. The value creation case improves exit equity value to {headlines['vc_exit_equity']} and returns to {headlines['vc_moic_irr']}.

## Covenant Analysis
Covenants include maximum net leverage, minimum interest coverage, minimum liquidity and fixed charge coverage. Warning flags are triggered when headroom is below the configured buffer. Base minimum headroom is {headlines['base_min_headroom']}; downside minimum headroom is {headlines['downside_min_headroom']}; stress minimum headroom is {headlines['stress_min_headroom']}.

## Liquidity and Debt-Service Capacity
The debt schedule links free cash flow before debt service to interest, amortisation, cash sweep, RCF draw / repayment and ending cash. Stress case RCF usage and liquidity shortfalls demonstrate why liquidity analysis matters alongside covenant testing.

## Recovery Analysis
Recovery is calculated using trough EBITDA and a 5.0x to 9.0x EV/EBITDA multiple range. Lender recovery is fully covered in base, partly impaired in downside under low-multiple assumptions and meaningfully impaired in stress.

## Restructuring Analysis
The model compares no restructuring, PIK interest deferral, sponsor equity injection, debt haircut, asset sale, cost savings / capex reduction and a combined restructuring package. Best-ranked output: {headlines['best_restructuring']}. The combined package is strongest because it combines new liquidity, lower debt burden and operating improvement. PIK-only is weaker: {headlines['weakest_restructuring']}.

## LBO Returns Analysis
The LBO module builds a sources and uses schedule, entry valuation, exit enterprise value, exit equity value, MOIC and IRR by scenario. It also includes exit sensitivity by multiple, EBITDA factor, entry multiple and interest-rate shock.

## Value Creation Bridge
The value creation bridge explains the movement from entry equity value to exit equity value. Main drivers are EBITDA growth of {headlines['ebitda_growth_driver']}, operational / margin improvement of {headlines['margin_driver']}, debt paydown of {headlines['debt_paydown_driver']} and cash accumulation of {headlines['cash_driver']}.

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
- Built a Python/Excel-style private credit and PE investment analytics model for a synthetic leveraged company, forecasting revenue, EBITDA, free cash flow, liquidity and debt-service capacity across base, downside and stress cases. Modelled base-case deleveraging from {headlines['base_leverage']} net debt/EBITDA, downside covenant breaches in {headlines['downside_breach_years']}, stress-case lender recovery of {headlines['stress_recovery']}, and sponsor returns from {headlines['base_moic_irr']} in the base case to {headlines['vc_moic_irr']} under a value creation case.

Short version:
- Built a Python/Excel-style credit and LBO model for a synthetic leveraged company, analysing cashflow, leverage, covenant headroom, lender recovery, restructuring options and sponsor MOIC/IRR across base, downside, stress and value creation cases.
"""
    README_FILE.write_text(readme, encoding="utf-8")


def write_notebook() -> None:
    notebook = nbf.v4.new_notebook()
    notebook["cells"] = [
        nbf.v4.new_markdown_cell(
            "# Credit Cashflow, LBO Returns & Downside Case Model\n\n"
            "This notebook provides a concise walkthrough of the synthetic model outputs.\n\n"
            f"**Synthetic-data disclaimer:** {SYNTHETIC_DISCLAIMER}"
        ),
        nbf.v4.new_markdown_cell(
            "## Workflow\n\n"
            "The notebook loads assumptions, runs the model, reviews forecast outputs, "
            "checks covenants and recovery, then displays sponsor returns and value creation."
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
