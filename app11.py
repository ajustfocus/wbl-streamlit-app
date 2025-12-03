import streamlit as st
import pandas as pd
import plotly.express as px

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="Women, Business and the Law – World Map",
    layout="wide",
)

st.title("🌍 Women, Business and the Law – World Map, Leaderboards & Table")
st.write(
    "Explore the World Bank **Women, Business and the Law 2024** scores by economy. "
    "Choose an indicator and filters, then compare countries on the map and through "
    "higher/lower-score leaderboards."
)

# ---------- DATA LOADING ----------

@st.cache_data
def load_wbl_scores(path: str) -> pd.DataFrame:
    """Main Legal2.0 scores sheet."""
    df = pd.read_excel(path, sheet_name="Legal2.0")

    # Normalize names
    df = df.rename(
        columns={
            "Economy": "Country",
            "EconomyCode": "ISO3",
        }
    )

    df["Year"] = 2024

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
        "FLFP",
    ]
    for c in score_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    return df


@st.cache_data
def load_wbl_survey(path: str) -> pd.DataFrame:
    """SF2.0 sheet with underlying yes/no questions by indicator."""
    df = pd.read_excel(path, sheet_name="SF2.0")
    df = df.rename(
        columns={
            "Economy": "Country",
            "EconomyCode": "ISO3",
        }
    )
    return df


def build_indicator_questions(columns):
    """Map indicator name -> list of question columns for that indicator (from SF2.0)."""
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
        # FLFP not in SF2.0 logic, so omitted here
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
        "FLFP",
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
        help="Choose which indicator to visualize and rank.",
    )

    focus_area = "World"
    if "Region" in df_scores.columns:
        regions = sorted(df_scores["Region"].dropna().unique().tolist())
        focus_area = st.selectbox(
            "Focus on region",
            ["World"] + regions,
            index=0,
        )

    income_filter = "All income groups"
    if "IncomeGroup" in df_scores.columns:
        income_groups = sorted(df_scores["IncomeGroup"].dropna().unique().tolist())
        income_filter = st.selectbox(
            "Income group",
            ["All income groups"] + income_groups,
            index=0,
        )

    max_rows = st.slider("Max rows in full table", 10, 300, 150, step=10)
    top_n = st.slider("Top & bottom N", 3, 20, 10, step=1)

# ---------- FILTER SCORES ----------

df_filtered = df_scores.copy()

if focus_area != "World" and "Region" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["Region"] == focus_area]

if income_filter != "All income groups" and "IncomeGroup" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["IncomeGroup"] == income_filter]

df_filtered = df_filtered.dropna(subset=[metric_key])

if df_filtered.empty:
    st.warning("No economies match the selected filters.")
    st.stop()

# Rank within current view
df_ranked = df_filtered.copy()
df_ranked["Rank"] = df_ranked[metric_key].rank(
    ascending=False, method="min"
).astype(int)
df_ranked = df_ranked.sort_values(by="Rank", ascending=True)

# ---------- FILTER SURVEY FOR CONTEXT ----------

df_survey_filtered = df_survey.copy()
if focus_area != "World" and "Region" in df_survey_filtered.columns:
    df_survey_filtered = df_survey_filtered[df_survey_filtered["Region"] == focus_area]
if income_filter != "All income groups" and "IncomeGroup" in df_survey_filtered.columns:
    df_survey_filtered = df_survey_filtered[
        df_survey_filtered["IncomeGroup"] == income_filter
    ]

# ============================================================
# [1] CONTEXT – FULL WIDTH
# ============================================================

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
        "**Female labor force participation (FLFP)** captures women's participation "
        "in the labor force. This field is not directly constructed from the SF2.0 "
        "survey questions, so there is no question breakdown below."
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

st.markdown("---")

# ============================================================
# [2] MAP – FULL WIDTH
# ============================================================

st.subheader("🗺️ Map – current view")

if {"ISO3", metric_key}.issubset(df_ranked.columns):
    map_df = df_ranked.dropna(subset=["ISO3", metric_key])

    if map_df.empty:
        st.warning("No data available for this indicator and filter selection.")
    else:
        fig_map = px.choropleth(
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

        fig_map.update_geos(
            fitbounds="locations",
            visible=False,
        )

        fig_map.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            coloraxis_colorbar=dict(
                title=metric_labels.get(metric_key, metric_key),
            ),
        )

        st.plotly_chart(fig_map, use_container_width=True)
else:
    st.error("Need ISO3 and the selected indicator to draw the map.")

st.markdown("---")

# ============================================================
# [3] GOOD vs BAD LEADERBOARDS – TWO COLUMNS
# ============================================================

st.subheader("🏆 Leaderboards – higher vs lower scores (current view)")

# Ensure top_n doesn't exceed count
n = min(top_n, len(df_ranked))

good_col, bad_col = st.columns(2, gap="large")

# ----- Good (Top N) -----
with good_col:
    st.markdown(
        f"### Higher scores – Top {n} by {metric_labels.get(metric_key, metric_key)}"
    )
    top_df = df_ranked.head(n)
    top_sorted = top_df.sort_values(by=metric_key, ascending=True)

    fig_top = px.bar(
        top_sorted,
        x=metric_key,
        y="Country",
        orientation="h",
        text=metric_key,
        labels={
            metric_key: metric_labels.get(metric_key, metric_key),
            "Country": "Economy",
        },
    )

    # Green bars with white text inside
    fig_top.update_traces(
        marker_color="#2e7d32",      # green
        marker_line_color="#1b5e20", # darker green border
        marker_line_width=1.2,
        texttemplate="%{text:.1f}",
        textposition="inside",
        insidetextanchor="middle",
        textfont_color="white",
    )

    fig_top.update_layout(
        margin=dict(l=0, r=0, t=30, b=0),
        height=350,
        xaxis_title=metric_labels.get(metric_key, metric_key),
        yaxis_title="",
    )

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

# ----- Bad (Bottom N) -----
with bad_col:
    st.markdown(
        f"### Lower scores – Bottom {n} by {metric_labels.get(metric_key, metric_key)}"
    )
    bottom_df = df_ranked.tail(n)
    bottom_sorted = bottom_df.sort_values(by=metric_key, ascending=True)

    fig_bottom = px.bar(
        bottom_sorted,
        x=metric_key,
        y="Country",
        orientation="h",
        text=metric_key,
        labels={
            metric_key: metric_labels.get(metric_key, metric_key),
            "Country": "Economy",
        },
    )

    # Red bars with white text inside
    fig_bottom.update_traces(
        marker_color="#c62828",      # red
        marker_line_color="#8e0000", # darker red border
        marker_line_width=1.2,
        texttemplate="%{text:.1f}",
        textposition="inside",
        insidetextanchor="middle",
        textfont_color="white",
    )

    fig_bottom.update_layout(
        margin=dict(l=0, r=0, t=30, b=0),
        height=350,
        xaxis_title=metric_labels.get(metric_key, metric_key),
        yaxis_title="",
    )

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

# ============================================================
# [4] FULL-WIDTH TABLE + NOTES
# ============================================================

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
    f"Rank is calculated within the current filters (region/income group), "
    f"sorted by **{metric_labels.get(metric_key, metric_key)}** in descending order."
)

st.dataframe(
    df_ranked[full_cols].head(max_rows),
    use_container_width=True,
    hide_index=True,
)

st.markdown("---")

st.subheader("📄 Additional notes & methodology")
st.write(
    "Use this section to document how indicators are constructed, data sources, or "
    "any caveats users should keep in mind when interpreting the scores."
)

with st.expander("See raw filtered data (debug)"):
    st.write(df_ranked)
