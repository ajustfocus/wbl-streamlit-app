import streamlit as st
import pandas as pd
import plotly.express as px

# ---------- PAGE CONFIG ----------
st.set_page_config(
    page_title="World Data Map",
    layout="wide",
)

st.title("🌍 World Data Map & Table")
st.write(
    "Upload your own country-level dataset, or use the demo data to explore "
    "population and GDP on a world map with a sortable table. "
    "You can also focus on a specific region/continent."
)

# ---------- DATA LOADING ----------

@st.cache_data
def load_demo_data() -> pd.DataFrame:
    """Load a sample world dataset (gapminder-based) with Population & GDP."""
    gm = px.data.gapminder()

    # Compute total GDP = gdpPercap * pop
    gm["gdp"] = gm["gdpPercap"] * gm["pop"]

    # Normalize columns to a simple schema
    df = gm.rename(
        columns={
            "country": "Country",
            "iso_alpha": "ISO3",
            "year": "Year",
            "pop": "Population",
            "gdp": "GDP",
            "gdpPercap": "GDP_per_Capita",
            "continent": "Region",
        }
    )

    # Make sure column order is nice
    df = df[
        [
            "Country",
            "ISO3",
            "Region",
            "Year",
            "Population",
            "GDP",
            "GDP_per_Capita",
        ]
    ]
    return df


@st.cache_data
def load_user_data(file) -> pd.DataFrame:
    """Load user-uploaded CSV and try to align columns."""
    df = pd.read_csv(file)

    # Try to be forgiving with column names
    rename_map = {}
    cols_lower = {c.lower(): c for c in df.columns}

    def find_col(*candidates):
        for cand in candidates:
            if cand.lower() in cols_lower:
                return cols_lower[cand.lower()]
        return None

    country_col = find_col("Country", "country", "name")
    iso_col = find_col("ISO3", "iso3", "iso_a3", "alpha3")
    year_col = find_col("Year", "year")
    pop_col = find_col("Population", "population", "pop")
    gdp_col = find_col("GDP", "gdp")
    gdp_pc_col = find_col("GDP_per_Capita", "gdp_per_capita", "gdpPercap")
    region_col = find_col("Region", "region", "continent")

    # Build rename map for whatever we found
    if country_col:
        rename_map[country_col] = "Country"
    if iso_col:
        rename_map[iso_col] = "ISO3"
    if year_col:
        rename_map[year_col] = "Year"
    if pop_col:
        rename_map[pop_col] = "Population"
    if gdp_col:
        rename_map[gdp_col] = "GDP"
    if gdp_pc_col:
        rename_map[gdp_pc_col] = "GDP_per_Capita"
    if region_col:
        rename_map[region_col] = "Region"

    df = df.rename(columns=rename_map)

    # Add any missing core columns if possible
    if "GDP_per_Capita" not in df.columns and {"GDP", "Population"}.issubset(df.columns):
        df["GDP_per_Capita"] = df["GDP"] / df["Population"]

    # Basic sanity checks
    required = {"Country", "ISO3", "Year", "Population", "GDP"}
    missing = required - set(df.columns)
    if missing:
        st.warning(
            f"Your file is missing required columns: {', '.join(sorted(missing))}. "
            "The app may not work correctly until those are added."
        )

    return df


# ---------- SIDEBAR CONTROLS ----------

with st.sidebar:
    st.header("⚙️ Settings")

    uploaded_file = st.file_uploader(
        "Upload CSV (optional)",
        type=["csv"],
        help="Must have columns like Country, ISO3, Year, Population, GDP.",
    )

    if uploaded_file is None:
        st.info("Using demo dataset (Gapminder) – upload a CSV to use your own data.")
        df = load_demo_data()
    else:
        df = load_user_data(uploaded_file)

    # Ensure numeric types where possible
    if "Year" in df.columns:
        df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    if "Population" in df.columns:
        df["Population"] = pd.to_numeric(df["Population"], errors="coerce")
    if "GDP" in df.columns:
        df["GDP"] = pd.to_numeric(df["GDP"], errors="coerce")
    if "GDP_per_Capita" in df.columns:
        df["GDP_per_Capita"] = pd.to_numeric(df["GDP_per_Capita"], errors="coerce")

    # Year selector
    if "Year" in df.columns and df["Year"].notna().any():
        min_year, max_year = int(df["Year"].min()), int(df["Year"].max())
        year = st.slider("Year", min_year, max_year, max_year)
        df_year = df[df["Year"] == year].copy()
    else:
        year = None
        df_year = df.copy()

    # Metric selector
    metric_options = []
    if "Population" in df.columns:
        metric_options.append("Population")
    if "GDP" in df.columns:
        metric_options.append("GDP")
    if "GDP_per_Capita" in df.columns:
        metric_options.append("GDP_per_Capita")

    if not metric_options:
        st.error("No numeric metric columns found (Population, GDP, or GDP_per_Capita).")
        st.stop()

    metric_display_names = {
        "Population": "Population",
        "GDP": "GDP",
        "GDP_per_Capita": "GDP per Capita",
    }

    metric_key = st.selectbox(
        "Metric",
        metric_options,
        format_func=lambda x: metric_display_names.get(x, x),
    )

    # 🔍 Focus on a continent/region or the whole world
    focus_area = "World"
    if "Region" in df_year.columns:
        regions = sorted(df_year["Region"].dropna().unique().tolist())
        focus_area = st.selectbox(
            "Focus on region",
            ["World"] + regions,
            index=0,
            help="Choose a region/continent to zoom in, or 'World' to see everything.",
        )

        if focus_area != "World":
            df_year = df_year[df_year["Region"] == focus_area]

    # Rows limit for table
    max_rows = st.slider("Max rows in table", 10, 500, 200, step=10)

# If we filtered away everything
if df_year.empty:
    st.warning("No data for the selected filters.")
    st.stop()

# ---------- MAIN LAYOUT ----------

left_col, right_col = st.columns((2, 1), gap="large")

# ----- MAP -----
with left_col:
    st.subheader("🗺️ Map")

    if {"ISO3", metric_key}.issubset(df_year.columns):
        map_df = df_year.dropna(subset=["ISO3", metric_key])

        fig = px.choropleth(
            map_df,
            locations="ISO3",
            color=metric_key,
            hover_name="Country",
            hover_data={
                "ISO3": False,
                "Population": "Population" in map_df.columns,
                "GDP": "GDP" in map_df.columns,
                "GDP_per_Capita": "GDP_per_Capita" in map_df.columns,
            },
            projection="natural earth",
            color_continuous_scale="Viridis",
            title=None,
        )

        # 🔍 Auto-zoom to the current data (region or world)
        fig.update_geos(
            fitbounds="locations",
            visible=False,
        )

        fig.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.error("Need ISO3 and the selected metric to draw the map.")

# ----- TABLE -----
with right_col:
    st.subheader("📊 Table")

    display_cols = [
        c
        for c in [
            "Country",
            "ISO3",
            "Region" if "Region" in df_year.columns else None,
            "Year" if "Year" in df_year.columns else None,
            "Population" if "Population" in df_year.columns else None,
            "GDP" if "GDP" in df_year.columns else None,
            "GDP_per_Capita" if "GDP_per_Capita" in df_year.columns else None,
        ]
        if c is not None
    ]

    table_df = df_year[display_cols].sort_values(
        by=metric_key, ascending=False, na_position="last"
    )

    st.caption(
        f"Sorted by **{metric_display_names.get(metric_key, metric_key)}** (descending). "
        "You can also sort by other columns directly in the table."
    )

    st.dataframe(table_df.head(max_rows), use_container_width=True)

# Optional: show raw data at the bottom
with st.expander("See raw data"):
    st.write(df_year)

