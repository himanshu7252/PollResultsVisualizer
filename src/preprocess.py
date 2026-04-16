from __future__ import annotations

from typing import Any

import pandas as pd


REQUIRED_COLUMNS = [
    "respondent_id",
    "response_date",
    "question",
    "option_selected",
    "region",
    "age_group",
    "gender",
    "channel",
]


def clean_poll_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean poll data and return cleaned DataFrame with a cleaning report."""
    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    cleaned = df.copy()
    report: dict[str, Any] = {"initial_rows": int(len(cleaned))}

    cleaned["response_date"] = pd.to_datetime(cleaned["response_date"], errors="coerce")
    invalid_dates = int(cleaned["response_date"].isna().sum())
    report["invalid_dates"] = invalid_dates

    if invalid_dates > 0:
        fallback_date = pd.Timestamp.today().normalize()
        cleaned["response_date"] = cleaned["response_date"].fillna(fallback_date)

    # Normalize text fields and clean whitespace.
    text_columns = ["respondent_id", "question", "option_selected", "region", "age_group", "gender", "channel"]
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})

    cleaned["region"] = cleaned["region"].fillna("Unknown")
    cleaned["age_group"] = cleaned["age_group"].fillna("Unknown")
    cleaned["gender"] = cleaned["gender"].fillna("Unknown")
    cleaned["channel"] = cleaned["channel"].fillna("Unknown")
    cleaned["option_selected"] = cleaned["option_selected"].fillna("No Response")
    cleaned["question"] = cleaned["question"].fillna("Unknown Question")

    duplicate_rows = int(cleaned.duplicated(subset=["respondent_id"], keep="last").sum())
    report["duplicates_removed"] = duplicate_rows

    cleaned = cleaned.drop_duplicates(subset=["respondent_id"], keep="last")

    cleaned = cleaned.sort_values(["response_date", "respondent_id"]).reset_index(drop=True)

    report["final_rows"] = int(len(cleaned))
    report["rows_removed"] = int(report["initial_rows"] - report["final_rows"])

    return cleaned, report
