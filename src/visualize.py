from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


sns.set_theme(style="whitegrid")


def _prepare_output_path(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)


def plot_overall_bar(overall_share: pd.DataFrame, output_path: Path) -> None:
    _prepare_output_path(output_path)

    plt.figure(figsize=(10, 6))
    ax = sns.barplot(
        data=overall_share,
        x="option_selected",
        y="percentage",
        hue="option_selected",
        palette="Blues_d",
        legend=False,
    )
    ax.set_title("Overall Option Share (%)")
    ax.set_xlabel("Option")
    ax.set_ylabel("Vote Share (%)")
    ax.bar_label(ax.containers[0], fmt="%.1f%%")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()


def plot_overall_pie(overall_share: pd.DataFrame, output_path: Path) -> None:
    _prepare_output_path(output_path)

    plt.figure(figsize=(8, 8))
    plt.pie(
        overall_share["votes"],
        labels=overall_share["option_selected"],
        autopct="%1.1f%%",
        startangle=120,
        wedgeprops={"linewidth": 1, "edgecolor": "white"},
    )
    plt.title("Overall Poll Distribution")
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()


def plot_group_stacked(group_share: pd.DataFrame, group_col: str, output_path: Path) -> None:
    _prepare_output_path(output_path)

    pivot = (
        group_share.pivot(index=group_col, columns="option_selected", values="group_percentage")
        .fillna(0)
        .sort_index()
    )

    ax = pivot.plot(kind="bar", stacked=True, figsize=(12, 7), colormap="tab20")
    ax.set_title(f"{group_col.replace('_', ' ').title()}-wise Option Share (%)")
    ax.set_xlabel(group_col.replace("_", " ").title())
    ax.set_ylabel("Vote Share (%)")
    ax.legend(title="Option", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()


def plot_option_trend(trend_df: pd.DataFrame, option_name: str, output_path: Path) -> None:
    _prepare_output_path(output_path)

    option_trend = trend_df[trend_df["option_selected"] == option_name].copy()
    option_trend = option_trend.sort_values("response_date")

    plt.figure(figsize=(11, 6))
    sns.lineplot(data=option_trend, x="response_date", y="daily_percentage", marker="o", linewidth=2.0)
    plt.title(f"Trend of {option_name} Vote Share Over Time")
    plt.xlabel("Response Date")
    plt.ylabel("Daily Vote Share (%)")
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
