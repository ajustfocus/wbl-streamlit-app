import streamlit as st
import pandas as pd
import plotly.express as px

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="Women, Business and the Law – World Map",
    layout="wide",
)

st.title("🌍 Women, Business and the Law – World Map & Table")
st.write(
    "This app visualizes the World Bank **Women, Business and the Law 2024** scores "
    "by economy. Choose an indicator and region to explore the data on a map and in a sortable table."
)

# ---------- DATA LOADING ----------

@st.cache_data
def load_wbl_data(path: str) -> pd.DataFrame:
    # Read the Legal2.0 sheet from your Excel file
    df = pd.read_excel(path, sheet_name="Legal2.0")

    # Rename to a consistent schema for the app
    df = df.rename(
        columns={
            "Economy": "Country",
            "EconomyCode": "ISO3",
        }
    )

    # Add a Year column (since these are 2024 scores)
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
    ]
    for c in score_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    return df


DATA_PATH = "WBL2024-2-0.xlsx"

try:
    df = load_wbl_data(DATA_PATH)
except FileNotFoundError:
    st.error(
        f"Could not find '{DATA_PATH}'. "
        "Make sure the Excel file is in the same folder as app.py."
    )
    st.stop()

# ---------- SIDEBAR CONTROLS ----------

with st.sidebar:
    st.header("⚙️ Filters & Settings")

    # Choose which indicator to map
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
    ]

    # Keep only metrics that actually exist in the file
    metrics = [m for m in metrics if m in df.columns]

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
    }

    metric_key = st.selectbox(
        "Indicator",
        metrics,
        format_func=lambda x: metric_labels.get(x, x),
        help="Choose which WBL indicator to visualize.",
    )

    # Region focus
    focus_area = "World"
    if "Region" in df.columns:
        regions = sorted(df["Region"].dropna().unique().tolist())
        focus_area = st.selectbox(
            "Focus on region",
            ["World"] + regions,
            index=0,
            help="Zoom in on a specific region/continent.",
        )

    # Optional: filter by income group
    income_filter = "All income groups"
    if "IncomeGroup" in df.columns:
        income_groups = sorted(df["IncomeGroup"].dropna().unique().tolist())
        income_filter = st.selectbox(
            "Income group",
            ["All income groups"] + income_groups,
            index=0,
        )

    # Limit rows in table
    max_rows = st.slider("Max rows in table", 10, 300, 150, step=10)

# ---------- APPLY FILTERS ----------

df_filtered = df.copy()

# Region filter
if focus_area != "World" and "Region" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["Region"] == focus_area]

# Income group filter
if income_filter != "All income groups" and "IncomeGroup" in df_filtered.columns:
    df_filtered = df_filtered[df_filtered["IncomeGroup"] == income_filter]

if df_filtered.empty:
    st.warning("No economies match the selected filters.")
    st.stop()

# ---------- MAIN LAYOUT ----------

left_col, right_col = st.columns((2, 1), gap="large")

# ----- MAP -----
with left_col:
    st.subheader("🗺️ Map")

    if {"ISO3", metric_key}.issubset(df_filtered.columns):
        map_df = df_filtered.dropna(subset=["ISO3", metric_key])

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
                    "Region": True if "Region" in map_df.columns else False,
                    "IncomeGroup": True if "IncomeGroup" in map_df.columns else False,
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

# ----- TABLE -----
with right_col:
    st.subheader("📊 Table")

    # Columns to display
    display_cols = [
        c
        for c in [
            "Country",
            "ISO3",
            "Region" if "Region" in df_filtered.columns else None,
            "IncomeGroup" if "IncomeGroup" in df_filtered.columns else None,
            "OVERALL" if "OVERALL" in df_filtered.columns else None,
            "SAFETY" if "SAFETY" in df_filtered.columns else None,
            "MOBILITY" if "MOBILITY" in df_filtered.columns else None,
            "WORKPLACE" if "WORKPLACE" in df_filtered.columns else None,
            "PAY" if "PAY" in df_filtered.columns else None,
            "MARRIAGE" if "MARRIAGE" in df_filtered.columns else None,
            "PARENTHOOD" if "PARENTHOOD" in df_filtered.columns else None,
            "CHILDCARE" if "CHILDCARE" in df_filtered.columns else None,
            "ASSETS" if "ASSETS" in df_filtered.columns else None,
            "PENSION" if "PENSION" in df_filtered.columns else None,
        ]
        if c is not None
    ]

    table_df = df_filtered[display_cols].sort_values(
        by=metric_key, ascending=False, na_position="last"
    )

    st.caption(
        f"Sorted by **{metric_labels.get(metric_key, metric_key)}** (descending). "
        "You can sort other columns directly in the table."
    )

    st.dataframe(table_df.head(max_rows), use_container_width=True)

# ---------- RAW DATA ----------
with st.expander("See raw filtered data"):
    st.write(df_filtered)
