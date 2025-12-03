import streamlit as st
import pandas as pd
import plotly.express as px

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="Women, Business and the Law – World Map",
    layout="wide",
)

st.title("🌍 Women, Business and the Law – World Map, Leaderboard & Table")
st.write(
    "This app visualizes the World Bank **Women, Business and the Law 2024** scores "
    "by economy, using the updated WBL2024 dataset. Choose an indicator and region to "
    "explore the data as a choropleth map, leaderboards (top & bottom), and a ranked table."
)


# ---------- DATA LOADING ----------

@st.cache_data
def load_wbl_scores(path: str) -> pd.DataFrame:
    """Main Legal2.0 scores sheet."""
    df = pd.read_excel(path, sheet_name="Legal2.0")

    # Rename to a consistent schema for the app
    df = df.rename(
        columns={
            "Economy": "Country",
            "EconomyCode": "ISO3",
        }
    )

    # Add a Year column (if you want to use it later)
    df["Year"] = 2024

    # Ensure key numeric columns are numeric
    score_cols = [
        "OVERALL",
        "SAFETY",
        "MOBILITY",
        "WORKPLACE",
        "PAY",
        "MARRIAGE",
        "PARENTHOOD",
        "CHILDCARE",
        "ASSETS",
        "PENSION",
        "FLFP",  # new indicator column you added
    ]
    for c in score_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    return df


@st.cache_data
def load_wbl_survey(path: str) -> pd.DataFrame:
    """SF2.0 sheet with underlying yes/no questions by indicator."""
    df = pd.read_excel(path, sheet_name="SF2.0")
    # Align country/code naming
    df = df.rename(
        columns={
            "Economy": "Country",
            "EconomyCode": "ISO3",
        }
    )
    return df


def build_indicator_questions(columns):
    """
    Map indicator name -> list of question columns for that indicator,
    based on the SF2.0 column order.
    """
    metrics_order = [
        "SAFETY",
        "MOBILITY",
        "WORKPLACE",
        "PAY",
        "MARRIAGE",
        "PARENTHOOD",
        "CHILDCARE",
        "ASSETS",
        "PENSION",
        # FLFP is not built from SF2.0 Qs in this sheet, so we leave it out here
    ]
    idx_map = {m: columns.index(m) for m in metrics_order if m in columns}
    questions_by_indicator = {m: [] for m in metrics_order}

    for m in metrics_order:
        if m not in idx_map:
            continue
        start = idx_map[m] + 1
        next_idxs = [
            idx_map[m2]
            for m2 in metrics_order
            if m2 in idx_map and idx_map[m2] > idx_map[m]
        ]
        end = min(next_idxs) if next_idxs else len(columns)
        for i in range(start, end):
            col = columns[i]
            # Anything with a "?" is treated as a question
            if "?" in str(col):
                questions_by_indicator[m].append(col)

    return questions_by_indicator


DATA_PATH = "WBL2024-UPD.xlsx"

try:
    df_scores = load_wbl_scores(DATA_PATH)
    df_survey = load_wbl_survey(DATA_PATH)
except FileNotFoundError:
    st.error(
        f"Could not find '{DATA_PATH}'. "
        "Make sure the Excel file is in the same folder as app.py."
    )
    st.stop()

indicator_questions = build_indicator_questions(list(df_survey.columns))


# ---------- SIDEBAR CONTROLS ----------

with st.sidebar:
    st.header("⚙️ Filters & Settings")

    # Indicators available
    metrics = [
        "OVERALL",
        "SAFETY",
        "MOBILITY",
        "WORKPLACE",
        "PAY",
        "MARRIAGE",
        "PARENTHOOD",
        "CHILDCARE",
        "ASSETS",
        "PENSION",
        "FLFP",  # include FLFP as indicator
    ]
    metrics = [m for m in metrics if m in df_scores.columns]

    metric_labels = {
        "OVERALL": "Overall score",
        "SAFETY": "Safety",
        "MOBILITY": "Mobility",
        "WORKPLACE": "Workplace",
        "PAY": "Pay",
        "MARRIAGE": "Marriage",
        "PARENTHOOD": "Parenthood",
        "CHILDCARE": "Childcare",
        "ASSETS": "Assets",
        "PENSION": "Pension",
        "FLFP": "Female labor force participation (FLFP)",
    }

    metric_key = st.selectbox(
        "Indicator",
        metrics,
        format_func=lambda x: metric_labels.get(x, x),
        help="Choose which WBL indicator to visualize.",
    )

    # Region focus
    focus_area = "World"
    if "Region" in df_scores.columns:
        regions = sorted(df_scores["Region"].dropna().unique().tolist())
        focus_area = st.selectbox(
            "Focus on region",
            ["World"] + regions,
            index=0,
            help="Zoom in on a specific region/continent.",
        )

    # Optional: filter by income group
    income_filter = "All income groups"
    if "IncomeGroup" in df_scores.columns:
        income_groups = sorted(df_scores["IncomeGroup"].dropna().unique().tolist())
        income_filter = st.selectbox(
            "Income group",
            ["All income groups"] + income_groups,
            index=0,
        )

    # Limit rows in full table
    max_rows = st.slider("Max rows in full table", 10, 300, 150, step=10)

    # Top/Bottom N size
    top_n = st.slider("Top & bottom N for leaderboards", 3, 20, 10, step=1)


# ---------- APPLY FILTERS TO SCORES ----------

df_filtered = df_scores.copy()

# Region filter
if focus_area != "World" and "Region" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["Region"] == focus_area]

# Income group filter
if income_filter != "All income groups" and "IncomeGroup" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["IncomeGroup"] == income_filter]

# Drop rows without the chosen metric
df_filtered = df_filtered.dropna(subset=[metric_key])

if df_filtered.empty:
    st.warning("No economies match the selected filters.")
    st.stop()


# ---------- LEADERBOARD RANKING ----------

# Rank within the current view (1 = highest score)
df_ranked = df_filtered.copy()
df_ranked["Rank"] = df_ranked[metric_key].rank(
    ascending=False, method="min"
).astype(int)

# Sort by rank (i.e., indicator descending)
df_ranked = df_ranked.sort_values(by="Rank", ascending=True)


# ---------- APPLY FILTERS TO SURVEY (FOR CONTEXT) ----------

df_survey_filtered = df_survey.copy()
if focus_area != "World" and "Region" in df_survey_filtered.columns:
    df_survey_filtered = df_survey_filtered[df_survey_filtered["Region"] == focus_area]
if income_filter != "All income groups" and "IncomeGroup" in df_survey_filtered.columns:
    df_survey_filtered = df_survey_filtered[
        df_survey_filtered["IncomeGroup"] == income_filter
    ]


# ---------- INDICATOR CONTEXT SECTION ----------

st.subheader("ℹ️ Indicator context")

if metric_key == "OVERALL":
    st.markdown(
        "The **overall score** is a composite index summarizing performance across "
        "all eight core areas (Safety, Mobility, Workplace, Pay, Marriage, Parenthood, "
        "Childcare, Assets, and Pension). Select one of these specific indicators "
        "to see the underlying policy and implementation questions."
    )
elif metric_key == "FLFP":
    st.markdown(
        "**Female labor force participation (FLFP)** is an additional indicator in "
        "this dataset capturing women's participation in the labor force. It is not "
        "directly built from the SF2.0 survey questions, so there is no question "
        "breakdown shown here."
    )
else:
    st.markdown(
        f"**{metric_labels.get(metric_key, metric_key)} ({metric_key})** – "
        "scores for this indicator reflect the answers to the following questions. "
        "The summary below is calculated **within your current view** "
        f"(Region: `{focus_area}`, Income group: `{income_filter}`)."
    )

    q_cols = indicator_questions.get(metric_key, [])

    if not q_cols:
        st.info("No detailed questions found for this indicator in the SF2.0 sheet.")
    else:
        for q in q_cols:
            if q not in df_survey_filtered.columns:
                continue
            series = df_survey_filtered[q].dropna().astype(str)
            if series.empty:
                continue
            vc = series.value_counts()
            total = int(vc.sum())
            parts = [
                f"{val}: {count} ({count/total:.0%})"
                for val, count in vc.items()
            ]
            summary = "; ".join(parts)
            st.markdown(f"- **{q}**  \n  {summary}")


# ---------- MAIN LAYOUT ----------

left_col, right_col = st.columns((2, 1.8), gap="large")

# ----- MAP -----
with left_col:
    st.subheader("🗺️ Map")

    if {"ISO3", metric_key}.issubset(df_ranked.columns):
        map_df = df_ranked.dropna(subset=["ISO3", metric_key])

        if map_df.empty:
            st.warning("No data available for this indicator and filter selection.")
        else:
            fig = px.choropleth(
                map_df,
                locations="ISO3",
                color=metric_key,
                hover_name="Country",
                hover_data={
                    "ISO3": False,
                    "Rank": True,
                    "Region": "Region" in map_df.columns,
                    "IncomeGroup": "IncomeGroup" in map_df.columns,
                    "OVERALL": "OVERALL" in map_df.columns,
                    "SAFETY": "SAFETY" in map_df.columns,
                    "MOBILITY": "MOBILITY" in map_df.columns,
                    "WORKPLACE": "WORKPLACE" in map_df.columns,
                    "PAY": "PAY" in map_df.columns,
                    "MARRIAGE": "MARRIAGE" in map_df.columns,
                    "PARENTHOOD": "PARENTHOOD" in map_df.columns,
                    "CHILDCARE": "CHILDCARE" in map_df.columns,
                    "ASSETS": "ASSETS" in map_df.columns,
                    "PENSION": "PENSION" in map_df.columns,
                    "FLFP": "FLFP" in map_df.columns,
                },
                projection="natural earth",
                color_continuous_scale="Viridis",
            )

            # Auto-zoom to current selection
            fig.update_geos(
                fitbounds="locations",
                visible=False,
            )

            fig.update_layout(
                margin=dict(l=0, r=0, t=0, b=0),
                coloraxis_colorbar=dict(
                    title=metric_labels.get(metric_key, metric_key),
                ),
            )

            st.plotly_chart(fig, use_container_width=True)
    else:
        st.error("Need ISO3 and the selected indicator to draw the map.")


# ----- RIGHT COLUMN: LEADERBOARD + TABLE -----
with right_col:
    st.subheader("🏆 Leaderboards – Top and Bottom (current view)")

    # --- TOP N ---
    top_df = df_ranked.head(top_n)

    st.markdown(
        f"**Top {top_n} economies by {metric_labels.get(metric_key, metric_key)}**"
    )

    fig_top = px.bar(
        top_df.sort_values(by=metric_key, ascending=True),
        x=metric_key,
        y="Country",
        orientation="h",
        text=metric_key,
        labels={
            metric_key: metric_labels.get(metric_key, metric_key),
            "Country": "Economy",
        },
    )
    fig_top.update_layout(
        margin=dict(l=0, r=0, t=30, b=0),
        height=350,
    )
    fig_top.update_traces(texttemplate="%{text:.1f}", textposition="inside")

    st.plotly_chart(fig_top, use_container_width=True)

    top_table_cols = [
        "Rank",
        "Country",
        "ISO3",
        metric_key,
        "Region" if "Region" in top_df.columns else None,
        "IncomeGroup" if "IncomeGroup" in top_df.columns else None,
    ]
    top_table_cols = [c for c in top_table_cols if c is not None]

    st.dataframe(
        top_df[top_table_cols],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("---")

    # --- BOTTOM N ---
    bottom_df = df_ranked.tail(top_n)

    st.markdown(
        f"**Bottom {top_n} economies by {metric_labels.get(metric_key, metric_key)}**"
    )

    fig_bottom = px.bar(
        bottom_df.sort_values(by=metric_key, ascending=True),
        x=metric_key,
        y="Country",
        orientation="h",
        text=metric_key,
        labels={
            metric_key: metric_labels.get(metric_key, metric_key),
            "Country": "Economy",
        },
    )
    fig_bottom.update_layout(
        margin=dict(l=0, r=0, t=30, b=0),
        height=350,
    )
    fig_bottom.update_traces(texttemplate="%{text:.1f}", textposition="inside")

    st.plotly_chart(fig_bottom, use_container_width=True)

    bottom_table_cols = [
        "Rank",
        "Country",
        "ISO3",
        metric_key,
        "Region" if "Region" in bottom_df.columns else None,
        "IncomeGroup" if "IncomeGroup" in bottom_df.columns else None,
    ]
    bottom_table_cols = [c for c in bottom_table_cols if c is not None]

    st.dataframe(
        bottom_df[bottom_table_cols],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("---")

    # --- FULL RANKED TABLE ---
    st.subheader("📊 Full ranked table (current view)")

    full_cols = [
        "Rank",
        "Country",
        "ISO3",
        "Region" if "Region" in df_ranked.columns else None,
        "IncomeGroup" if "IncomeGroup" in df_ranked.columns else None,
        "OVERALL" if "OVERALL" in df_ranked.columns else None,
        "SAFETY" if "SAFETY" in df_ranked.columns else None,
        "MOBILITY" if "MOBILITY" in df_ranked.columns else None,
        "WORKPLACE" if "WORKPLACE" in df_ranked.columns else None,
        "PAY" if "PAY" in df_ranked.columns else None,
        "MARRIAGE" if "MARRIAGE" in df_ranked.columns else None,
        "PARENTHOOD" if "PARENTHOOD" in df_ranked.columns else None,
        "CHILDCARE" if "CHILDCARE" in df_ranked.columns else None,
        "ASSETS" if "ASSETS" in df_ranked.columns else None,
        "PENSION" if "PENSION" in df_ranked.columns else None,
        "FLFP" if "FLFP" in df_ranked.columns else None,
    ]
    full_cols = [c for c in full_cols if c is not None]

    st.caption(
        f"Rank is calculated within the current filters (region/income group). "
        f"Sorted by **{metric_labels.get(metric_key, metric_key)}** descending."
    )

    st.dataframe(
        df_ranked[full_cols].head(max_rows),
        use_container_width=True,
        hide_index=True,
    )


# ---------- RAW DATA ----------
with st.expander("See raw filtered data"):
    st.write(df_ranked)
