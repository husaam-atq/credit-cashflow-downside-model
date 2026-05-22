from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from src.utils import CHARTS_DIR, ensure_directories

SCENARIO_COLOURS = {
    "Base Case": "#1f4e79",
    "Downside Case": "#f4b183",
    "Stress Case": "#c00000",
    "Value Creation Case": "#70ad47",
}


def _setup() -> None:
    ensure_directories()
    plt.style.use("default")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#d9d9d9",
            "axes.grid": True,
            "grid.color": "#eeeeee",
            "font.size": 10,
        }
    )


def _save(fig: plt.Figure, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def chart_revenue_ebitda(financials: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    for scenario, df in financials.groupby("scenario"):
        colour = SCENARIO_COLOURS.get(scenario, "#666666")
        ax.plot(df["year"], df["revenue"], marker="o", label=f"{scenario} Revenue", color=colour)
        ax.plot(df["year"], df["ebitda"], marker="s", linestyle="--", label=f"{scenario} EBITDA", color=colour)
    ax.set_title("Revenue and EBITDA by Scenario")
    ax.set_ylabel("GBPm")
    ax.legend(ncol=2, fontsize=8)
    _save(fig, "revenue_ebitda_by_scenario.png")


def chart_leverage(metrics: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for scenario, df in metrics.groupby("scenario"):
        ax.plot(
            df["year"],
            df["net_leverage"],
            marker="o",
            label=scenario,
            color=SCENARIO_COLOURS.get(scenario, "#666666"),
        )
    ax.set_title("Net Leverage by Scenario")
    ax.set_ylabel("Net Debt / EBITDA")
    ax.legend()
    _save(fig, "leverage_by_scenario.png")


def chart_liquidity(metrics: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for scenario, df in metrics.groupby("scenario"):
        ax.plot(
            df["year"],
            df["minimum_liquidity"],
            marker="o",
            label=scenario,
            color=SCENARIO_COLOURS.get(scenario, "#666666"),
        )
    ax.axhline(8.0, color="#7f7f7f", linestyle="--", linewidth=1, label="Minimum Liquidity")
    ax.set_title("Ending Liquidity by Scenario")
    ax.set_ylabel("Cash + Undrawn RCF (GBPm)")
    ax.legend()
    _save(fig, "liquidity_by_scenario.png")


def chart_covenant_headroom(covenants: pd.DataFrame) -> None:
    min_headroom = (
        covenants.groupby(["scenario", "year"], as_index=False)["headroom_pct"]
        .min()
        .sort_values(["scenario", "year"])
    )
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for scenario, df in min_headroom.groupby("scenario"):
        ax.plot(
            df["year"],
            df["headroom_pct"] * 100,
            marker="o",
            label=scenario,
            color=SCENARIO_COLOURS.get(scenario, "#666666"),
        )
    ax.axhline(0, color="#c00000", linewidth=1)
    ax.axhline(10, color="#f4b183", linestyle="--", linewidth=1)
    ax.set_title("Minimum Covenant Headroom by Scenario")
    ax.set_ylabel("Headroom (%)")
    ax.legend()
    _save(fig, "covenant_headroom.png")


def chart_recovery_sensitivity(recovery: pd.DataFrame) -> None:
    trough = recovery[recovery["ebitda_case"].eq("trough")]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for scenario, df in trough.groupby("scenario"):
        ax.plot(
            df["ev_ebitda_multiple"],
            df["lender_recovery_pct"],
            marker="o",
            label=scenario,
            color=SCENARIO_COLOURS.get(scenario, "#666666"),
        )
    ax.axhline(100, color="#7f7f7f", linestyle="--", linewidth=1)
    ax.set_title("Lender Recovery Sensitivity")
    ax.set_xlabel("EV / EBITDA Multiple")
    ax.set_ylabel("Lender Recovery (%)")
    ax.legend()
    _save(fig, "recovery_sensitivity.png")


def chart_restructuring_comparison(restructuring: pd.DataFrame) -> None:
    ordered = restructuring.sort_values("recommendation_rank", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(ordered["option"], ordered["ending_net_leverage"], color="#1f4e79")
    ax.set_title("Restructuring Option Comparison")
    ax.set_xlabel("Ending Net Leverage")
    for idx, value in enumerate(ordered["ending_net_leverage"]):
        ax.text(value + 0.05, idx, f"{value:.1f}x", va="center", fontsize=8)
    _save(fig, "restructuring_comparison.png")


def chart_lbo_returns_sensitivity(exit_sensitivity: pd.DataFrame) -> None:
    filtered = exit_sensitivity[
        exit_sensitivity["exit_ebitda_factor"].eq(1.0)
        & exit_sensitivity["entry_ev_ebitda_multiple"].eq(9.0)
        & exit_sensitivity["interest_rate_shock"].eq(0.0)
    ]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.plot(
        filtered["exit_ev_ebitda_multiple"],
        filtered["sponsor_moic"],
        marker="o",
        color="#1f4e79",
    )
    ax.set_title("Sponsor MOIC Sensitivity by Exit Multiple")
    ax.set_xlabel("Exit EV / EBITDA Multiple")
    ax.set_ylabel("Sponsor MOIC")
    _save(fig, "lbo_returns_sensitivity.png")


def chart_value_creation_bridge(bridge: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    rows = bridge.copy()
    colours = ["#1f4e79"] + [
        "#70ad47" if value >= 0 else "#c00000" for value in rows["amount_gbp_m"].iloc[1:-1]
    ] + ["#1f4e79"]
    ax.bar(rows["bridge_item"], rows["amount_gbp_m"], color=colours)
    ax.set_title("Value Creation Bridge")
    ax.set_ylabel("Equity Value Impact (GBPm)")
    ax.tick_params(axis="x", rotation=35)
    _save(fig, "value_creation_bridge.png")


def chart_moic_irr_by_exit_multiple(exit_sensitivity: pd.DataFrame) -> None:
    filtered = exit_sensitivity[
        exit_sensitivity["exit_ebitda_factor"].eq(1.0)
        & exit_sensitivity["entry_ev_ebitda_multiple"].eq(9.0)
        & exit_sensitivity["interest_rate_shock"].eq(0.0)
    ].sort_values("exit_ev_ebitda_multiple")
    fig, ax1 = plt.subplots(figsize=(8, 4.8))
    ax1.plot(
        filtered["exit_ev_ebitda_multiple"],
        filtered["sponsor_moic"],
        marker="o",
        color="#1f4e79",
        label="MOIC",
    )
    ax1.set_xlabel("Exit EV / EBITDA Multiple")
    ax1.set_ylabel("MOIC", color="#1f4e79")
    ax2 = ax1.twinx()
    ax2.plot(
        filtered["exit_ev_ebitda_multiple"],
        filtered["sponsor_irr"] * 100,
        marker="s",
        color="#70ad47",
        label="IRR",
    )
    ax2.set_ylabel("IRR (%)", color="#70ad47")
    ax1.set_title("MOIC and IRR by Exit Multiple")
    _save(fig, "moic_irr_by_exit_multiple.png")


def generate_charts(outputs: dict[str, pd.DataFrame]) -> None:
    _setup()
    chart_revenue_ebitda(outputs["combined_model_outputs"])
    chart_leverage(outputs["credit_metrics"])
    chart_liquidity(outputs["credit_metrics"])
    chart_covenant_headroom(outputs["covenant_analysis"])
    chart_recovery_sensitivity(outputs["recovery_analysis"])
    chart_restructuring_comparison(outputs["restructuring_options"])
    chart_lbo_returns_sensitivity(outputs["exit_returns_sensitivity"])
    chart_value_creation_bridge(outputs["value_creation_bridge"])
    chart_moic_irr_by_exit_multiple(outputs["exit_returns_sensitivity"])
