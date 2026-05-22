from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.assumptions import load_assumptions
from src.covenants import calculate_covenant_analysis
from src.credit_metrics import calculate_credit_metrics
from src.lbo_model import create_sources_and_uses, get_sources_uses_value
from src.model import forecast_scenario, run_model
from src.scenarios import SCENARIO_ORDER, get_scenario_assumptions, scenario_key_from_label
from src.value_creation import build_value_creation_scenario_assumptions

st.set_page_config(
    page_title="Credit Cashflow, LBO Returns & Downside Case Model",
    layout="wide",
)

SCENARIO_COLORS = {
    "Base Case": "#1f4e79",
    "Downside Case": "#f4b183",
    "Stress Case": "#c00000",
    "Value Creation Case": "#70ad47",
}

SYNTHETIC_DISCLAIMER = (
    "This project uses synthetic illustrative financials for a fictional leveraged company. "
    "It demonstrates private credit, restructuring and PE investment analytics workflows; "
    "it is not investment advice and does not analyse a real borrower."
)

px.defaults.template = "plotly_white"


@st.cache_data(show_spinner=False)
def load_model_pack() -> tuple[dict[str, pd.DataFrame], dict]:
    return run_model(save=False), load_assumptions()


def apply_dashboard_restructuring(
    financials: pd.DataFrame,
    sponsor_equity_injection: float,
    debt_haircut_pct: float,
    pik_toggle: bool,
) -> pd.DataFrame:
    adjusted = financials.copy()
    if sponsor_equity_injection:
        retained_cash = sponsor_equity_injection * 0.35
        debt_paydown = sponsor_equity_injection * 0.65
        adjusted["ending_cash"] += retained_cash
        adjusted["ending_gross_debt"] = (adjusted["ending_gross_debt"] - debt_paydown).clip(lower=0)
    if debt_haircut_pct:
        adjusted["ending_gross_debt"] = adjusted["ending_gross_debt"] * (1 - debt_haircut_pct)
    if pik_toggle:
        deferred_interest = adjusted["cash_interest_expense"] * 0.35
        adjusted["cash_interest_expense"] -= deferred_interest
        adjusted["ending_cash"] += deferred_interest.cumsum()
        adjusted["ending_gross_debt"] += deferred_interest.cumsum()
    adjusted["ending_net_debt"] = adjusted["ending_gross_debt"] - adjusted["ending_cash"]
    adjusted["ending_liquidity"] = adjusted["ending_cash"] + (
        30.0 - adjusted.get("ending_rcf_drawn", pd.Series(0.0, index=adjusted.index))
    ).clip(lower=0)
    return adjusted


def calculate_dynamic_case(
    assumptions: dict,
    historical: pd.DataFrame,
    scenario: str,
    revenue_growth_shock_pct: float,
    ebitda_margin_shock_pct: float,
    interest_rate_shock_pct: float,
    value_creation_case: bool,
    sponsor_equity_injection: float,
    debt_haircut_pct: float,
    pik_toggle: bool,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if value_creation_case:
        scenario_assumptions = build_value_creation_scenario_assumptions(assumptions)
        scenario_assumptions["revenue_growth"] = [
            growth + revenue_growth_shock_pct for growth in scenario_assumptions["revenue_growth"]
        ]
        scenario_assumptions["ebitda_margin"] = [
            max(0.0, margin + ebitda_margin_shock_pct)
            for margin in scenario_assumptions["ebitda_margin"]
        ]
        scenario_assumptions["cash_interest_rate"] += interest_rate_shock_pct
        label = "Value Creation Case"
        financials = forecast_scenario(
            assumptions,
            historical,
            "base",
            scenario_assumptions_override=scenario_assumptions,
            label_override=label,
            apply_value_creation_savings=True,
        )
    else:
        scenario_key = scenario_key_from_label(scenario)
        scenario_assumptions = get_scenario_assumptions(
            assumptions,
            scenario_key,
            revenue_growth_shock=revenue_growth_shock_pct,
            ebitda_margin_shock=ebitda_margin_shock_pct,
            interest_rate_shock=interest_rate_shock_pct,
        )
        financials = forecast_scenario(
            assumptions,
            historical,
            scenario_key,
            scenario_assumptions_override=scenario_assumptions,
        )
    financials = apply_dashboard_restructuring(
        financials,
        sponsor_equity_injection=sponsor_equity_injection,
        debt_haircut_pct=debt_haircut_pct,
        pik_toggle=pik_toggle,
    )
    metrics = calculate_credit_metrics(financials, assumptions)
    covenants = calculate_covenant_analysis(metrics, assumptions)
    return financials, metrics, covenants


def sponsor_return_from_controls(
    assumptions: dict,
    historical: pd.DataFrame,
    financials: pd.DataFrame,
    entry_multiple: float,
    exit_multiple: float,
) -> dict[str, float]:
    latest_hist_ebitda = float(historical.sort_values("year").iloc[-1]["ebitda"])
    entry_ev = latest_hist_ebitda * entry_multiple
    senior_debt = float(assumptions["lbo"]["senior_debt"])
    fees = entry_ev * float(assumptions["lbo"]["transaction_fees_pct_ev"])
    financing_fees = senior_debt * float(assumptions["lbo"]["financing_fees_pct_debt"])
    minimum_cash = float(assumptions["lbo"]["minimum_cash_funded"])
    sponsor_equity = entry_ev + fees + financing_fees + minimum_cash - senior_debt
    exit_row = financials.sort_values("year").iloc[-1]
    exit_ev = float(exit_row["ebitda"]) * exit_multiple
    exit_equity = max(0.0, exit_ev - float(exit_row["ending_net_debt"]))
    moic = exit_equity / sponsor_equity if sponsor_equity else 0.0
    irr = moic ** (1 / float(assumptions["lbo"]["sponsor_hold_period_years"])) - 1 if moic > 0 else -1.0
    return {
        "entry_ev": entry_ev,
        "sponsor_equity": sponsor_equity,
        "exit_ev": exit_ev,
        "exit_equity": exit_equity,
        "moic": moic,
        "irr": irr,
    }


def fmt_gbp(value: float) -> str:
    return f"GBP {value:,.1f}m"


def fmt_gbp_number(value: float) -> str:
    return f"{value:,.1f}"


def fmt_multiple(value: float) -> str:
    return f"{value:.1f}x"


def fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def final_by_scenario(df: pd.DataFrame, column: str) -> pd.DataFrame:
    return (
        df.sort_values(["scenario", "year"])
        .groupby("scenario", as_index=False)
        .tail(1)[["scenario", column]]
    )


def minimum_covenant_headroom(covenants_df: pd.DataFrame) -> pd.DataFrame:
    return (
        covenants_df.groupby(["scenario", "year"], as_index=False)["headroom_pct"]
        .min()
        .assign(headroom_pct=lambda df: df["headroom_pct"] * 100)
    )


def status_badge(status: str) -> str:
    return "Covenant breach" if status == "BREACH" else "Covenant compliant"


outputs, assumptions = load_model_pack()
historical = outputs["historical_financials"]
combined_outputs = outputs["combined_model_outputs"]
combined_metrics = outputs["credit_metrics"]
combined_covenants = outputs["covenant_analysis"]

st.title("Credit Cashflow, LBO Returns & Downside Case Model")
st.caption(SYNTHETIC_DISCLAIMER)
st.markdown(
    "A Python/Excel-style private markets model covering credit forecast, covenants, "
    "liquidity, recovery, restructuring, LBO returns and value creation for a synthetic "
    "sponsor-backed borrower."
)

with st.sidebar:
    st.header("Selected Case Controls")
    scenario = st.selectbox("Scenario", SCENARIO_ORDER, index=0)
    revenue_growth_shock = st.slider("Revenue growth shock", -10.0, 10.0, 0.0, 0.5) / 100
    ebitda_margin_shock = st.slider("EBITDA margin shock", -5.0, 5.0, 0.0, 0.25) / 100
    interest_rate_shock = st.slider("Interest rate shock", -2.0, 4.0, 0.0, 0.25) / 100
    ev_ebitda_multiple = st.slider("Recovery EV/EBITDA multiple", 4.0, 10.0, 6.0, 0.5)
    entry_multiple = st.slider("Entry multiple", 7.0, 11.0, 9.0, 0.25)
    exit_multiple = st.slider("Exit multiple", 5.0, 11.0, 8.5, 0.25)
    restructuring_option = st.selectbox(
        "Restructuring option",
        outputs["restructuring_options"]["option"].tolist(),
    )
    sponsor_equity_injection = st.slider("Sponsor equity injection (GBP m)", 0.0, 40.0, 0.0, 2.5)
    debt_haircut_pct = st.slider("Debt haircut", 0.0, 30.0, 0.0, 1.0) / 100
    pik_toggle = st.toggle("PIK / defer cash interest")
    value_creation_case = st.toggle("Value creation case")

financials, metrics, covenants = calculate_dynamic_case(
    assumptions,
    historical,
    scenario,
    revenue_growth_shock,
    ebitda_margin_shock,
    interest_rate_shock,
    value_creation_case,
    sponsor_equity_injection,
    debt_haircut_pct,
    pik_toggle,
)

latest_financial = financials.sort_values("year").iloc[-1]
latest_metric = metrics.sort_values("year").iloc[-1]
trough_ebitda = float(financials["ebitda"].min())
peak_debt = float(financials["ending_gross_debt"].max())
lender_recovery = min(1.0, (trough_ebitda * ev_ebitda_multiple) / peak_debt) if peak_debt else 0.0
current_covenant_status = "BREACH" if covenants["status"].eq("BREACH").any() else "PASS"
minimum_liquidity = float(metrics["minimum_liquidity"].min())
peak_liquidity_shortfall = float(financials["liquidity_shortfall"].max())
minimum_headroom = float(covenants["headroom_pct"].min())
sponsor_return = sponsor_return_from_controls(
    assumptions,
    historical,
    financials,
    entry_multiple,
    exit_multiple,
)

kpi_cols = st.columns(4)
kpi_cols[0].metric("EBITDA (GBPm)", fmt_gbp_number(float(latest_financial["ebitda"])))
kpi_cols[1].metric("Cash (GBPm)", fmt_gbp_number(float(latest_financial["ending_cash"])))
kpi_cols[2].metric("Net Debt (GBPm)", fmt_gbp_number(float(latest_financial["ending_net_debt"])))
kpi_cols[3].metric("Net Leverage", fmt_multiple(float(latest_metric["net_leverage"])))

kpi_cols = st.columns(4)
kpi_cols[0].metric("Interest Cover", fmt_multiple(float(latest_metric["interest_coverage"])))
kpi_cols[1].metric("Covenant", current_covenant_status)
kpi_cols[2].metric("Min Liquidity (GBPm)", fmt_gbp_number(minimum_liquidity))
kpi_cols[3].metric("Peak Shortfall (GBPm)", fmt_gbp_number(peak_liquidity_shortfall))

kpi_cols = st.columns(4)
kpi_cols[0].metric("Lender Recovery", fmt_pct(lender_recovery))
kpi_cols[1].metric("Sponsor MOIC", fmt_multiple(sponsor_return["moic"]))
kpi_cols[2].metric("Sponsor IRR", fmt_pct(sponsor_return["irr"]))
kpi_cols[3].metric("Exit Equity (GBPm)", fmt_gbp_number(sponsor_return["exit_equity"]))

tabs = st.tabs(
    [
        "Credit Forecast",
        "Covenant & Liquidity",
        "Recovery Analysis",
        "Restructuring Options",
        "LBO Returns",
        "Value Creation Bridge",
        "Investment Memo Summary",
    ]
)

with tabs[0]:
    st.subheader("Credit Forecast")
    st.caption("All-scenario view from the generated model pack, followed by selected-case detail.")
    all_chart_df = combined_outputs.melt(
        id_vars=["scenario", "year"],
        value_vars=["revenue", "ebitda"],
        var_name="Metric",
        value_name="GBPm",
    )
    st.plotly_chart(
        px.line(
            all_chart_df,
            x="year",
            y="GBPm",
            color="scenario",
            line_dash="Metric",
            markers=True,
            color_discrete_map=SCENARIO_COLORS,
            title="Revenue and EBITDA by Scenario",
        ),
        width="stretch",
    )
    selected_chart_df = financials.melt(
        id_vars=["scenario", "year"],
        value_vars=["revenue", "ebitda"],
        var_name="Metric",
        value_name="GBPm",
    )
    st.plotly_chart(
        px.line(
            selected_chart_df,
            x="year",
            y="GBPm",
            color="Metric",
            markers=True,
            title=f"Selected Case Operating Forecast: {financials['scenario'].iloc[0]}",
        ),
        width="stretch",
    )
    st.dataframe(
        financials[
            [
                "year",
                "revenue",
                "gross_profit",
                "ebitda",
                "capex",
                "working_capital_movement",
                "cash_taxes",
                "free_cash_flow_before_debt_service",
                "cash_interest_expense",
                "mandatory_amortisation",
                "optional_cash_sweep",
                "ending_cash",
                "ending_liquidity",
                "liquidity_shortfall",
                "ending_net_debt",
            ]
        ],
        width="stretch",
        hide_index=True,
    )

with tabs[1]:
    st.subheader("Covenant & Liquidity")
    st.caption("Credit committee view of leverage, coverage, liquidity and covenant headroom.")
    st.plotly_chart(
        px.line(
            combined_metrics,
            x="year",
            y="net_leverage",
            color="scenario",
            markers=True,
            color_discrete_map=SCENARIO_COLORS,
            title="Net Leverage by Scenario",
        ),
        width="stretch",
    )
    st.plotly_chart(
        px.line(
            combined_metrics,
            x="year",
            y="interest_coverage",
            color="scenario",
            markers=True,
            color_discrete_map=SCENARIO_COLORS,
            title="Interest Coverage by Scenario",
        ),
        width="stretch",
    )
    st.plotly_chart(
        px.line(
            combined_metrics,
            x="year",
            y="minimum_liquidity",
            color="scenario",
            markers=True,
            color_discrete_map=SCENARIO_COLORS,
            title="Cash + Undrawn RCF by Scenario",
        ),
        width="stretch",
    )
    st.plotly_chart(
        px.line(
            minimum_covenant_headroom(combined_covenants),
            x="year",
            y="headroom_pct",
            color="scenario",
            markers=True,
            color_discrete_map=SCENARIO_COLORS,
            title="Minimum Covenant Headroom by Scenario",
        ),
        width="stretch",
    )
    st.markdown("**Selected-case covenant tests**")
    st.dataframe(covenants, width="stretch", hide_index=True)
    shortfalls = financials.loc[
        financials["liquidity_shortfall"].gt(0),
        ["year", "ending_cash", "ending_liquidity", "liquidity_shortfall", "ending_rcf_drawn"],
    ]
    if shortfalls.empty:
        st.success("Selected case has no liquidity shortfall.")
    else:
        st.warning("Selected case has liquidity shortfalls.")
        st.dataframe(shortfalls, width="stretch", hide_index=True)

with tabs[2]:
    st.subheader("Recovery Analysis")
    recovery = outputs["recovery_analysis"]
    trough = recovery[recovery["ebitda_case"].eq("trough")]
    st.plotly_chart(
        px.line(
            trough,
            x="ev_ebitda_multiple",
            y="lender_recovery_pct",
            color="scenario",
            markers=True,
            title="Lender Recovery by EV/EBITDA Multiple",
        ),
        width="stretch",
    )
    st.metric("Selected Case Recovery at Chosen Multiple", fmt_pct(lender_recovery))
    st.caption("Recovery uses trough EBITDA, selected EV/EBITDA multiple and peak debt claim.")
    st.dataframe(recovery, width="stretch", hide_index=True)

with tabs[3]:
    st.subheader("Restructuring Options")
    restructuring = outputs["restructuring_options"]
    selected_option = restructuring[restructuring["option"].eq(restructuring_option)]
    if not selected_option.empty:
        st.info(
            f"Selected option: {restructuring_option} | "
            f"Rank {int(selected_option.iloc[0]['recommendation_rank'])} | "
            f"{selected_option.iloc[0]['covenant_breach_status']}"
        )
    st.plotly_chart(
        px.bar(
            restructuring.sort_values("recommendation_rank"),
            x="option",
            y="ending_net_leverage",
            color="recommendation",
            title="Ending Net Leverage by Restructuring Option",
        ),
        width="stretch",
    )
    st.plotly_chart(
        px.bar(
            restructuring.sort_values("recommendation_rank"),
            x="option",
            y="lender_recovery_pct",
            color="recommendation",
            title="Lender Recovery by Restructuring Option",
        ),
        width="stretch",
    )
    st.caption(
        "The combined package ranks best because it combines liquidity support, debt reduction "
        "and operating improvement. PIK-only preserves cash but increases the debt claim."
    )
    st.dataframe(restructuring, width="stretch", hide_index=True)

with tabs[4]:
    st.subheader("LBO Returns")
    lbo_returns = outputs["lbo_returns_analysis"]
    sources = create_sources_and_uses(assumptions, historical)
    left_metric, right_metric = st.columns(2)
    left_metric.metric("Current Entry Enterprise Value", fmt_gbp(sponsor_return["entry_ev"]))
    right_metric.metric("Current Sponsor Equity Contribution", fmt_gbp(sponsor_return["sponsor_equity"]))
    lbo_plot = lbo_returns.assign(sponsor_irr_pct=lambda df: df["sponsor_irr"] * 100).melt(
        id_vars=["scenario"],
        value_vars=["sponsor_moic", "sponsor_irr_pct"],
        var_name="Return Metric",
        value_name="Value",
    )
    st.plotly_chart(
        px.bar(
            lbo_plot,
            x="scenario",
            y="Value",
            color="Return Metric",
            title="Sponsor MOIC and IRR by Scenario",
            barmode="group",
        ),
        width="stretch",
    )
    sensitivity = outputs["exit_returns_sensitivity"]
    base_sensitivity = sensitivity[
        sensitivity["exit_ebitda_factor"].eq(1.0)
        & sensitivity["entry_ev_ebitda_multiple"].eq(9.0)
        & sensitivity["interest_rate_shock"].eq(0.0)
    ].assign(sponsor_irr_pct=lambda df: df["sponsor_irr"] * 100)
    st.plotly_chart(
        px.line(
            base_sensitivity,
            x="exit_ev_ebitda_multiple",
            y=["sponsor_moic", "sponsor_irr_pct"],
            markers=True,
            title="MOIC / IRR by Exit Multiple",
        ),
        width="stretch",
    )
    left, right = st.columns(2)
    left.dataframe(sources, width="stretch", hide_index=True)
    right.dataframe(lbo_returns, width="stretch", hide_index=True)

with tabs[5]:
    st.subheader("Value Creation Bridge")
    bridge = outputs["value_creation_bridge"]
    bridge_plot = bridge.assign(
        driver_type=lambda df: df["bridge_item"].where(
            df["bridge_item"].isin(["Entry Equity Value", "Exit Equity Value"]),
            "Value Creation Driver",
        )
    )
    st.plotly_chart(
        px.bar(
            bridge_plot,
            x="bridge_item",
            y="amount_gbp_m",
            color="driver_type",
            title="Equity Value Creation Bridge",
        ),
        width="stretch",
    )
    st.dataframe(bridge, width="stretch", hide_index=True)

with tabs[6]:
    st.subheader("Investment Memo Summary")
    st.markdown(
        f"""
        **Lender view:** base case deleveraging and covenant compliance are supportable, while downside and stress cases require close liquidity monitoring, early amendment planning and recovery analysis.

        **Sponsor view:** base case returns depend on disciplined debt paydown and exit valuation. The value creation case improves EBITDA, cash conversion and exit equity value; the stress case shows equity impairment where enterprise value no longer covers net debt.

        **Current dashboard case:** {scenario} with FY2029 net leverage of {fmt_multiple(float(latest_metric['net_leverage']))}, minimum liquidity of {fmt_gbp(minimum_liquidity)}, lender recovery of {fmt_pct(lender_recovery)} and sponsor return of {fmt_multiple(sponsor_return['moic'])} / {fmt_pct(sponsor_return['irr'])}.
        """
    )
    st.dataframe(outputs["lbo_returns_analysis"], width="stretch", hide_index=True)
