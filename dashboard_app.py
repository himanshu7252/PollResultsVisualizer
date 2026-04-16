from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.analysis import (
    calculate_daily_option_trend,
    calculate_group_option_share,
    calculate_leading_option_by_group,
    calculate_overall_option_share,
    calculate_question_option_share,
)
from src.config import (
    DEFAULT_CLEAN_DATA_FILE,
    DEFAULT_INSIGHTS_FILE,
    DEFAULT_RAW_DATA_FILE,
    OUTPUT_CHARTS_DIR,
    OUTPUT_TABLES_DIR,
)
from src.data_loader import load_poll_data
from src.preprocess import clean_poll_data


st.set_page_config(page_title="Poll Results Visualizer", layout="wide")


@st.cache_data(show_spinner=False)
def _load_dashboard_data() -> pd.DataFrame:
    if DEFAULT_CLEAN_DATA_FILE.exists():
        df = pd.read_csv(DEFAULT_CLEAN_DATA_FILE)
        df["response_date"] = pd.to_datetime(df["response_date"], errors="coerce")
        return df

    if DEFAULT_RAW_DATA_FILE.exists():
        raw_df = load_poll_data(DEFAULT_RAW_DATA_FILE)
        cleaned_df, _ = clean_poll_data(raw_df)
        return cleaned_df

    return pd.DataFrame()


@st.cache_data(show_spinner=False)
def _load_table_if_exists(table_path: Path) -> pd.DataFrame:
    if table_path.exists():
        return pd.read_csv(table_path)
    return pd.DataFrame()


@st.cache_data(show_spinner=False)
def _load_cleaning_report() -> dict[str, int] | None:
    report_path = OUTPUT_TABLES_DIR / "cleaning_report.json"
    if not report_path.exists():
        return None
    with report_path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)
    return loaded if isinstance(loaded, dict) else None


@st.cache_data(show_spinner=False)
def _load_insights_text() -> str:
    if DEFAULT_INSIGHTS_FILE.exists():
        return DEFAULT_INSIGHTS_FILE.read_text(encoding="utf-8").strip()
    return ""


def _safe_dates(dataframe: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    valid_dates = dataframe["response_date"].dropna()
    if valid_dates.empty:
        today = pd.Timestamp.today().normalize()
        return today, today
    return valid_dates.min(), valid_dates.max()


def _show_kpi_row(filtered_df: pd.DataFrame, overall_share: pd.DataFrame) -> None:
    leader = overall_share.iloc[0]
    start_date, end_date = _safe_dates(filtered_df)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Responses", int(len(filtered_df)))
    col2.metric("Questions", int(filtered_df["question"].nunique()))
    col3.metric("Regions", int(filtered_df["region"].nunique()))
    col4.metric("Leading Option", f"{leader['option_selected']} ({leader['percentage']:.2f}%)")

    st.caption(f"Date window: {start_date.date()} to {end_date.date()}")


st.title("Poll Results Visualizer")
st.caption("Frontend dashboard for pipeline outputs, trends, and segment insights")

df = _load_dashboard_data()

if df.empty:
    st.error("No poll data found. Run python main.py to generate processed files, then reload this page.")
    st.stop()

df["response_date"] = pd.to_datetime(df["response_date"], errors="coerce")

region_options = sorted(df["region"].dropna().unique().tolist())
age_options = sorted(df["age_group"].dropna().unique().tolist())
question_options = sorted(df["question"].dropna().unique().tolist())

min_date, max_date = _safe_dates(df)

st.sidebar.header("Filters")
selected_regions = st.sidebar.multiselect("Region", options=region_options, default=region_options)
selected_ages = st.sidebar.multiselect("Age Group", options=age_options, default=age_options)
selected_questions = st.sidebar.multiselect("Question", options=question_options, default=question_options)
date_range = st.sidebar.date_input(
    "Response Date Range",
    value=(min_date.date(), max_date.date()),
    min_value=min_date.date(),
    max_value=max_date.date(),
)

if isinstance(date_range, tuple):
    if len(date_range) == 2:
        start_raw, end_raw = date_range
    elif len(date_range) == 1:
        start_raw = date_range[0]
        end_raw = date_range[0]
    else:
        start_raw = min_date.date()
        end_raw = max_date.date()
else:
    start_raw = date_range
    end_raw = date_range

selected_start = pd.Timestamp(start_raw)
selected_end = pd.Timestamp(end_raw)

filtered_df = df[
    df["region"].isin(selected_regions)
    & df["age_group"].isin(selected_ages)
    & df["question"].isin(selected_questions)
    & df["response_date"].between(selected_start, selected_end)
].copy()

if filtered_df.empty:
    st.warning("No records match the selected filters. Expand the filter selections in the sidebar.")
    st.stop()

overall_share = calculate_overall_option_share(filtered_df)
_show_kpi_row(filtered_df, overall_share)

tab_overview, tab_segments, tab_trends, tab_outputs = st.tabs(
    ["Overview", "Segment Analysis", "Trend Analysis", "Output Explorer"]
)

with tab_overview:
    left_col, right_col = st.columns(2)

    with left_col:
        bar_fig = px.bar(
            overall_share,
            x="option_selected",
            y="percentage",
            text="percentage",
            title="Overall Option Share",
            color="option_selected",
        )
        bar_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        bar_fig.update_layout(showlegend=False, yaxis_title="Vote Share (%)", xaxis_title="Option")
        st.plotly_chart(bar_fig, use_container_width=True)

    with right_col:
        pie_fig = px.pie(
            overall_share,
            names="option_selected",
            values="votes",
            title="Distribution of Responses",
            hole=0.4,
        )
        st.plotly_chart(pie_fig, use_container_width=True)

    st.subheader("Overall Share Table")
    st.dataframe(overall_share, use_container_width=True)

    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered Data (CSV)",
        data=csv_bytes,
        file_name="filtered_poll_data.csv",
        mime="text/csv",
    )

with tab_segments:
    region_share = calculate_group_option_share(filtered_df, group_col="region")
    age_share = calculate_group_option_share(filtered_df, group_col="age_group")
    question_share = calculate_question_option_share(filtered_df)

    seg_left, seg_right = st.columns(2)
    with seg_left:
        region_fig = px.bar(
            region_share,
            x="region",
            y="group_percentage",
            color="option_selected",
            barmode="stack",
            title="Region-wise Option Share",
        )
        region_fig.update_layout(yaxis_title="Vote Share (%)", xaxis_title="Region")
        st.plotly_chart(region_fig, use_container_width=True)

    with seg_right:
        age_fig = px.bar(
            age_share,
            x="age_group",
            y="group_percentage",
            color="option_selected",
            barmode="group",
            title="Age-group Comparison",
        )
        age_fig.update_layout(yaxis_title="Vote Share (%)", xaxis_title="Age Group")
        st.plotly_chart(age_fig, use_container_width=True)

    leading_by_region = calculate_leading_option_by_group(filtered_df, group_col="region")
    st.subheader("Leading Option by Region")
    st.dataframe(leading_by_region, use_container_width=True)

    st.subheader("Question-wise Share")
    st.dataframe(question_share, use_container_width=True)

with tab_trends:
    trend_df = calculate_daily_option_trend(filtered_df)

    trend_fig = px.line(
        trend_df,
        x="response_date",
        y="daily_percentage",
        color="option_selected",
        markers=True,
        title="Daily Trend by Option",
    )
    trend_fig.update_layout(yaxis_title="Daily Vote Share (%)", xaxis_title="Response Date")
    st.plotly_chart(trend_fig, use_container_width=True)

    st.subheader("Daily Trend Table")
    st.dataframe(trend_df, use_container_width=True)

with tab_outputs:
    st.subheader("Pipeline Artifacts")

    report = _load_cleaning_report()
    if report:
        rep1, rep2, rep3 = st.columns(3)
        rep1.metric("Initial Rows", int(report.get("initial_rows", 0)))
        rep2.metric("Final Rows", int(report.get("final_rows", 0)))
        rep3.metric("Rows Removed", int(report.get("rows_removed", 0)))
    else:
        st.info("Cleaning report not found. Run pipeline to generate outputs/tables/cleaning_report.json.")

    insights_text = _load_insights_text()
    st.subheader("Summary Insights")
    if insights_text:
        st.text(insights_text)
    else:
        st.info("Insights file not found. Run pipeline to generate outputs/tables/summary_insights.txt.")

    table_files = sorted(OUTPUT_TABLES_DIR.glob("*.csv"))
    st.subheader("Output Tables")
    if table_files:
        selected_table = st.selectbox(
            "Select a table",
            options=table_files,
            format_func=lambda p: p.name,
        )
        table_df = _load_table_if_exists(selected_table)
        if table_df.empty:
            st.warning("Selected table is empty.")
        else:
            st.dataframe(table_df, use_container_width=True)
    else:
        st.info("No output CSV tables found in outputs/tables.")

    chart_files = sorted(OUTPUT_CHARTS_DIR.glob("*.png"))
    st.subheader("Saved Charts")
    if chart_files:
        chart_columns = st.columns(2)
        for index, chart_path in enumerate(chart_files):
            with chart_columns[index % 2]:
                st.image(str(chart_path), caption=chart_path.name, use_container_width=True)
    else:
        st.info("No chart images found in outputs/charts.")

st.subheader("Filtered Data Preview")
st.dataframe(filtered_df.head(50), use_container_width=True)
