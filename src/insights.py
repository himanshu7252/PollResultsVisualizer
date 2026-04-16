from __future__ import annotations

from pathlib import Path

import pandas as pd


def generate_summary_insights(
    overall_share: pd.DataFrame,
    region_share: pd.DataFrame,
    age_share: pd.DataFrame,
    trend_df: pd.DataFrame,
) -> list[str]:
    insights: list[str] = []

    leader = overall_share.iloc[0]
    leader_option = str(leader["option_selected"])
    leader_pct = float(leader["percentage"])
    insights.append(f"Overall leader: {leader_option} with {leader_pct:.2f}% vote share.")

    region_for_leader = region_share[region_share["option_selected"] == leader_option].copy()
    if not region_for_leader.empty:
        top_region = region_for_leader.sort_values("group_percentage", ascending=False).iloc[0]
        insights.append(
            f"Strongest region for {leader_option}: {top_region['region']} ({top_region['group_percentage']:.2f}%)."
        )

    age_for_leader = age_share[age_share["option_selected"] == leader_option].copy()
    if not age_for_leader.empty:
        top_age = age_for_leader.sort_values("group_percentage", ascending=False).iloc[0]
        insights.append(
            f"Strongest age group for {leader_option}: {top_age['age_group']} ({top_age['group_percentage']:.2f}%)."
        )

    leader_trend = trend_df[trend_df["option_selected"] == leader_option].sort_values("response_date")
    if len(leader_trend) >= 2:
        start_val = float(leader_trend.iloc[0]["daily_percentage"])
        end_val = float(leader_trend.iloc[-1]["daily_percentage"])
        delta = end_val - start_val
        direction = "increased" if delta >= 0 else "decreased"
        insights.append(
            f"Trend: {leader_option} {direction} by {abs(delta):.2f} percentage points from first to last day."
        )

    second = overall_share.iloc[1] if len(overall_share) > 1 else None
    if second is not None:
        lead_margin = float(leader["percentage"] - second["percentage"])
        insights.append(
            f"Lead margin over second option ({second['option_selected']}): {lead_margin:.2f} percentage points."
        )

    insights.append("Recommendation: track undecided voters and run targeted campaigns in weaker regions.")

    return insights


def save_insights(insights: list[str], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        for idx, insight in enumerate(insights, start=1):
            file.write(f"{idx}. {insight}\n")
