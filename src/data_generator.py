from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


def _normalize_probabilities(values: Iterable[float]) -> np.ndarray:
    probabilities = np.array(list(values), dtype=float)
    probabilities = np.clip(probabilities, 0, None)
    total = probabilities.sum()
    if total == 0:
        return np.ones_like(probabilities) / len(probabilities)
    return probabilities / total


def _option_probabilities(region: str, age_group: str, day_index: int, total_days: int) -> np.ndarray:
    # Base preference pattern for options:
    # [Brand A, Brand B, Brand C, Brand D, Undecided]
    base = np.array([0.30, 0.24, 0.20, 0.16, 0.10], dtype=float)

    region_bias = {
        "North": np.array([0.04, 0.01, -0.02, -0.01, -0.02]),
        "South": np.array([-0.01, 0.04, 0.00, -0.01, -0.02]),
        "East": np.array([-0.02, 0.00, 0.04, 0.00, -0.02]),
        "West": np.array([0.00, -0.01, -0.01, 0.04, -0.02]),
        "Central": np.array([0.01, 0.01, -0.01, -0.01, 0.00]),
    }

    age_bias = {
        "18-24": np.array([0.00, 0.03, 0.02, -0.02, -0.03]),
        "25-34": np.array([0.02, 0.02, 0.00, -0.01, -0.03]),
        "35-44": np.array([0.02, 0.00, 0.00, 0.00, -0.02]),
        "45-54": np.array([0.01, -0.01, -0.01, 0.02, -0.01]),
        "55+": np.array([0.03, -0.02, -0.02, 0.02, -0.01]),
    }

    probabilities = base + region_bias.get(region, 0) + age_bias.get(age_group, 0)

    # Mild trend: Brand B gains over time; undecided gradually decreases.
    if total_days > 1:
        trend_strength = (day_index / (total_days - 1)) * 0.08
    else:
        trend_strength = 0.0

    probabilities[1] += trend_strength
    probabilities[4] -= trend_strength * 0.8

    return _normalize_probabilities(probabilities)


def generate_synthetic_poll_data(
    num_responses: int = 1500,
    start_date: str = "2026-01-01",
    num_days: int = 30,
    seed: int = 42,
) -> pd.DataFrame:
    """Create realistic synthetic poll responses with region and age-driven patterns."""
    rng = np.random.default_rng(seed)

    regions = ["North", "South", "East", "West", "Central"]
    region_weights = [0.23, 0.21, 0.18, 0.20, 0.18]

    age_groups = ["18-24", "25-34", "35-44", "45-54", "55+"]
    age_weights = [0.28, 0.30, 0.20, 0.13, 0.09]

    genders = ["Female", "Male", "Non-binary", "Prefer not to say"]
    gender_weights = [0.48, 0.47, 0.03, 0.02]

    channels = ["Google Form", "Campus Event", "Website Poll", "CSV Upload"]
    channel_weights = [0.46, 0.18, 0.26, 0.10]

    options = ["Brand A", "Brand B", "Brand C", "Brand D", "Undecided"]
    question_text = "Which smartphone brand are you most likely to buy next?"

    date_range = pd.date_range(start=start_date, periods=num_days, freq="D")

    records = []
    for idx in range(num_responses):
        region = rng.choice(regions, p=region_weights)
        age_group = rng.choice(age_groups, p=age_weights)
        gender = rng.choice(genders, p=gender_weights)
        channel = rng.choice(channels, p=channel_weights)

        day_index = int(rng.integers(0, num_days))
        response_date = date_range[day_index]

        probabilities = _option_probabilities(region, age_group, day_index, num_days)
        selected_option = rng.choice(options, p=probabilities)

        records.append(
            {
                "respondent_id": f"R{idx + 1:05d}",
                "response_date": response_date.strftime("%Y-%m-%d"),
                "question": question_text,
                "option_selected": selected_option,
                "region": region,
                "age_group": age_group,
                "gender": gender,
                "channel": channel,
            }
        )

    df = pd.DataFrame(records)

    # Add missing values to simulate realistic data quality issues.
    missing_region_rows = rng.choice(df.index, size=max(1, int(0.02 * len(df))), replace=False)
    missing_age_rows = rng.choice(df.index, size=max(1, int(0.015 * len(df))), replace=False)
    missing_option_rows = rng.choice(df.index, size=max(1, int(0.01 * len(df))), replace=False)

    df.loc[missing_region_rows, "region"] = pd.NA
    df.loc[missing_age_rows, "age_group"] = pd.NA
    df.loc[missing_option_rows, "option_selected"] = pd.NA

    # Duplicate a small sample to emulate accidental duplicate submissions.
    duplicate_count = max(1, int(0.01 * len(df)))
    duplicates = df.sample(n=duplicate_count, random_state=seed).copy()
    duplicates["response_date"] = pd.to_datetime(duplicates["response_date"]) + pd.to_timedelta(
        rng.integers(0, 2, size=duplicate_count), unit="D"
    )
    duplicates["response_date"] = duplicates["response_date"].dt.strftime("%Y-%m-%d")

    final_df = pd.concat([df, duplicates], ignore_index=True)
    final_df = final_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    return final_df


def save_dataset(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
