from __future__ import annotations

from pathlib import Path

import pandas as pd


_COLUMN_ALIASES = {
    "respondentid": "respondent_id",
    "respondent_id": "respondent_id",
    "id": "respondent_id",
    "date": "response_date",
    "response_date": "response_date",
    "timestamp": "response_date",
    "question": "question",
    "poll_question": "question",
    "option": "option_selected",
    "option_selected": "option_selected",
    "answer": "option_selected",
    "region": "region",
    "location": "region",
    "age": "age_group",
    "age_group": "age_group",
    "gender": "gender",
    "channel": "channel",
}


_REQUIRED_COLUMNS = [
    "respondent_id",
    "response_date",
    "question",
    "option_selected",
    "region",
    "age_group",
    "gender",
    "channel",
]


def _normalize_column_name(column_name: str) -> str:
    return (
        column_name.strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
        .replace("/", "_")
    )


def load_poll_data(file_path: Path) -> pd.DataFrame:
    """Load poll data from CSV and map common column aliases to standard schema."""
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    df = pd.read_csv(file_path)

    normalized_columns = {_normalize_column_name(col): col for col in df.columns}
    rename_map: dict[str, str] = {}

    for normalized, original in normalized_columns.items():
        standard_name = _COLUMN_ALIASES.get(normalized)
        if standard_name:
            rename_map[original] = standard_name

    df = df.rename(columns=rename_map)

    if "respondent_id" not in df.columns:
        df["respondent_id"] = [f"R{idx + 1:05d}" for idx in range(len(df))]

    for required in _REQUIRED_COLUMNS:
        if required not in df.columns:
            df[required] = pd.NA

    return df[_REQUIRED_COLUMNS]
