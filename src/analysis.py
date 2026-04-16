from __future__ import annotations

import pandas as pd


def calculate_overall_option_share(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("option_selected", dropna=False)
        .size()
        .reset_index(name="votes")
        .sort_values("votes", ascending=False)
        .reset_index(drop=True)
    )
    total_votes = summary["votes"].sum()
    summary["percentage"] = ((summary["votes"] / total_votes) * 100).round(2)
    return summary


def calculate_question_option_share(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby(["question", "option_selected"], dropna=False)
        .size()
        .reset_index(name="votes")
        .sort_values(["question", "votes"], ascending=[True, False])
        .reset_index(drop=True)
    )
    summary["question_total"] = summary.groupby("question")["votes"].transform("sum")
    summary["question_percentage"] = ((summary["votes"] / summary["question_total"]) * 100).round(2)
    return summary


def calculate_group_option_share(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    summary = (
        df.groupby([group_col, "option_selected"], dropna=False)
        .size()
        .reset_index(name="votes")
        .sort_values([group_col, "votes"], ascending=[True, False])
        .reset_index(drop=True)
    )
    group_totals = summary.groupby(group_col)["votes"].transform("sum")
    summary["group_percentage"] = ((summary["votes"] / group_totals) * 100).round(2)
    return summary


def calculate_daily_option_trend(df: pd.DataFrame) -> pd.DataFrame:
    trend = (
        df.groupby(["response_date", "option_selected"], dropna=False)
        .size()
        .reset_index(name="votes")
        .sort_values(["response_date", "votes"], ascending=[True, False])
        .reset_index(drop=True)
    )
    day_totals = trend.groupby("response_date")["votes"].transform("sum")
    trend["daily_percentage"] = ((trend["votes"] / day_totals) * 100).round(2)
    return trend


def calculate_leading_option_by_group(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    group_share = calculate_group_option_share(df, group_col)
    leading = group_share.loc[group_share.groupby(group_col)["votes"].idxmax()].copy()
    leading = leading.sort_values(group_col).reset_index(drop=True)
    leading = leading.rename(columns={"option_selected": "leading_option"})
    return leading
