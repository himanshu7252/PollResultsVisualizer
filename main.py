from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src.analysis import (
    calculate_daily_option_trend,
    calculate_group_option_share,
    calculate_leading_option_by_group,
    calculate_overall_option_share,
    calculate_question_option_share,
)
from src.config import (
    DATA_PROCESSED_DIR,
    DATA_RAW_DIR,
    DEFAULT_CLEAN_DATA_FILE,
    DEFAULT_INSIGHTS_FILE,
    DEFAULT_NUM_DAYS,
    DEFAULT_NUM_RESPONSES,
    DEFAULT_RAW_DATA_FILE,
    OUTPUT_CHARTS_DIR,
    OUTPUT_TABLES_DIR,
    RANDOM_SEED,
)
from src.data_generator import generate_synthetic_poll_data, save_dataset
from src.data_loader import load_poll_data
from src.insights import generate_summary_insights, save_insights
from src.preprocess import clean_poll_data
from src.visualize import (
    plot_group_stacked,
    plot_option_trend,
    plot_overall_bar,
    plot_overall_pie,
)


def _ensure_directories() -> None:
    for directory in [DATA_RAW_DIR, DATA_PROCESSED_DIR, OUTPUT_CHARTS_DIR, OUTPUT_TABLES_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def _save_table(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def _load_or_generate_data(
    input_file: Path | None,
    responses: int,
    num_days: int,
    seed: int,
    no_generate: bool,
) -> tuple[pd.DataFrame, Path, bool]:
    if input_file is not None:
        if not input_file.exists():
            raise FileNotFoundError(f"Input file not found: {input_file}")
        return load_poll_data(input_file), input_file, False

    if DEFAULT_RAW_DATA_FILE.exists():
        return load_poll_data(DEFAULT_RAW_DATA_FILE), DEFAULT_RAW_DATA_FILE, False

    if no_generate:
        raise FileNotFoundError(
            "No input file provided and synthetic data generation disabled. "
            "Pass --input <csv_path> or remove --no-generate."
        )

    synthetic_df = generate_synthetic_poll_data(
        num_responses=responses,
        start_date="2026-01-01",
        num_days=num_days,
        seed=seed,
    )
    save_dataset(synthetic_df, DEFAULT_RAW_DATA_FILE)
    loaded_df = load_poll_data(DEFAULT_RAW_DATA_FILE)
    return loaded_df, DEFAULT_RAW_DATA_FILE, True


def run_pipeline(
    input_file: Path | None = None,
    responses: int = DEFAULT_NUM_RESPONSES,
    num_days: int = DEFAULT_NUM_DAYS,
    seed: int = RANDOM_SEED,
    no_generate: bool = False,
) -> None:
    _ensure_directories()

    raw_df, source_file, generated = _load_or_generate_data(
        input_file=input_file,
        responses=responses,
        num_days=num_days,
        seed=seed,
        no_generate=no_generate,
    )

    cleaned_df, cleaning_report = clean_poll_data(raw_df)
    cleaned_df.to_csv(DEFAULT_CLEAN_DATA_FILE, index=False)

    overall_share = calculate_overall_option_share(cleaned_df)
    question_share = calculate_question_option_share(cleaned_df)
    region_share = calculate_group_option_share(cleaned_df, group_col="region")
    age_share = calculate_group_option_share(cleaned_df, group_col="age_group")
    daily_trend = calculate_daily_option_trend(cleaned_df)
    leading_by_region = calculate_leading_option_by_group(cleaned_df, group_col="region")

    _save_table(overall_share, OUTPUT_TABLES_DIR / "overall_option_share.csv")
    _save_table(question_share, OUTPUT_TABLES_DIR / "question_option_share.csv")
    _save_table(region_share, OUTPUT_TABLES_DIR / "region_option_share.csv")
    _save_table(age_share, OUTPUT_TABLES_DIR / "age_group_option_share.csv")
    _save_table(daily_trend, OUTPUT_TABLES_DIR / "daily_option_trend.csv")
    _save_table(leading_by_region, OUTPUT_TABLES_DIR / "leading_option_by_region.csv")

    with (OUTPUT_TABLES_DIR / "cleaning_report.json").open("w", encoding="utf-8") as report_file:
        json.dump(cleaning_report, report_file, indent=2)

    plot_overall_bar(overall_share, OUTPUT_CHARTS_DIR / "overall_share_bar.png")
    plot_overall_pie(overall_share, OUTPUT_CHARTS_DIR / "overall_share_pie.png")
    plot_group_stacked(region_share, group_col="region", output_path=OUTPUT_CHARTS_DIR / "region_stacked_share.png")
    plot_group_stacked(age_share, group_col="age_group", output_path=OUTPUT_CHARTS_DIR / "age_group_stacked_share.png")

    leader_option = str(overall_share.iloc[0]["option_selected"])
    plot_option_trend(daily_trend, option_name=leader_option, output_path=OUTPUT_CHARTS_DIR / "leader_trend_line.png")

    insights = generate_summary_insights(
        overall_share=overall_share,
        region_share=region_share,
        age_share=age_share,
        trend_df=daily_trend,
    )
    save_insights(insights, DEFAULT_INSIGHTS_FILE)

    print("=== Poll Results Visualizer: Pipeline Complete ===")
    print(f"Data source: {source_file}")
    print(f"Synthetic data generated: {'Yes' if generated else 'No'}")
    print(f"Raw rows: {cleaning_report['initial_rows']}")
    print(f"Final cleaned rows: {cleaning_report['final_rows']}")
    print(f"Rows removed: {cleaning_report['rows_removed']}")
    print(f"Leading option: {leader_option} ({overall_share.iloc[0]['percentage']:.2f}%)")
    print(f"Cleaned dataset: {DEFAULT_CLEAN_DATA_FILE}")
    print(f"Tables folder: {OUTPUT_TABLES_DIR}")
    print(f"Charts folder: {OUTPUT_CHARTS_DIR}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Poll Results Visualizer pipeline.")
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Optional path to input CSV file. If omitted, synthetic data is used.",
    )
    parser.add_argument(
        "--responses",
        type=int,
        default=DEFAULT_NUM_RESPONSES,
        help="Number of synthetic responses to generate when no input is provided.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=DEFAULT_NUM_DAYS,
        help="Number of days for synthetic data trend generation.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=RANDOM_SEED,
        help="Random seed for synthetic data reproducibility.",
    )
    parser.add_argument(
        "--no-generate",
        action="store_true",
        help="Disable synthetic data creation when no --input file is provided.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    input_path = Path(args.input) if args.input else None
    run_pipeline(
        input_file=input_path,
        responses=args.responses,
        num_days=args.days,
        seed=args.seed,
        no_generate=args.no_generate,
    )
