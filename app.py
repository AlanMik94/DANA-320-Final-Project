import streamlit as st
import pandas as pd

MONTHS = ["May", "June", "July", "August"]

GROUPINGS = {
    "Temperature": "temp_bin",
    "Month": "month"
}

GROUP_ORDERS = {
    "temp_bin": ["Under 12 C", "12-15 C", "15-18 C", "18-21 C", "21 C+"],
    "month": MONTHS
}

SAMPLE_SIZES = ["All", 100, 250, 500]


@st.cache_data
def load_data():
    drives = pd.read_csv("data/drives.csv")
    yearly = pd.read_csv("data/yearly.csv")
    return drives, yearly


def apply_filters(df, years):
    return df[df["year"].between(*years) & ~df["is_duplicate_year"]]


def sample_drives(df, size):
    if size == "All" or size >= len(df):
        return df
    return df.sample(size, random_state=0)


def period_change(df):
    averages = df.groupby("period")["total_insects"].mean()
    if len(averages) < 2 or averages.iloc[0] == 0:
        return None
    return (averages.iloc[1] - averages.iloc[0]) / averages.iloc[0] * 100


def with_text_index(df):
    df = df.copy()
    df.index = df.index.astype(str)
    return df


st.set_page_config(page_title="Insect Decline Dashboard", layout="wide")

st.title("Insect Decline In Denmark Dashboard")
st.write("Insects hitting a car windshield on the same 1.2 km road in Kraghede, Denmark, counted from 1997 to 2018.")

drives, yearly = load_data()

st.sidebar.header("Filters")
years = st.sidebar.slider("Years", min_value=1997, max_value=2018, value=(1997, 2018))
chosen_months = st.sidebar.multiselect("Months", MONTHS, default=MONTHS)
sample_size = st.sidebar.selectbox(
    "Drives sample size",
    SAMPLE_SIZES,
    help="Randomly picks this many drives from those matching the filters.",
)

drives = apply_filters(drives, years)
drives = drives[drives["month"].isin(chosen_months)]
drives = sample_drives(drives, sample_size)
yearly = apply_filters(yearly, years)

st.sidebar.caption(f"Showing {len(drives):,} drives")

if drives.empty:
    st.warning("No drives match the filters.")
    st.stop()

change = period_change(drives)
st.metric("Insects, 1997–2007 vs. 2008–2018 average", "n/a" if change is None else f"{change:+.0f}%")

st.divider()

# Visualization 1: Insect trend over time
st.subheader("1. Insects Hitting the Windshield Over Time")

trend = drives.groupby("year")["total_insects"].mean().rename("Average insects")
st.line_chart(with_text_index(trend.to_frame()), x_label="Year", y_label="Average Insects")

st.divider()

# Visualization 2: What affects the count
st.subheader("2. What Affects How Many Insects Are Counted?")

group_col, compare_col = st.columns(2)
chosen_group = group_col.selectbox("Group drives by", list(GROUPINGS))
compare_periods = compare_col.checkbox("Compare early (1997–2007) vs. late (2008–2018) years")

group_column = GROUPINGS[chosen_group]

if compare_periods:
    effects = drives.pivot_table(index=group_column, columns="period", values="total_insects", aggfunc="mean")
else:
    effects = drives.groupby(group_column)["total_insects"].mean().to_frame("Average insects")

if group_column in GROUP_ORDERS:
    effects = effects.reindex(GROUP_ORDERS[group_column]).dropna(how="all")

st.bar_chart(
    with_text_index(effects),
    x_label=chosen_group,
    y_label="Average Insects",
    sort=False,
    stack=False,
)

st.divider()

# Visualization 3: Is the decline just the temperature
st.subheader("3. Is the Decline Just the Temperature?")

st.scatter_chart(
    drives,
    x="temperature_c",
    y="total_insects",
    color="period",
    x_label="Temperature (°C)",
    y_label="Insects counted",
)

with st.expander("About the data"):
    st.write("Source: Dryad dataset, Kraghede, Denmark, 1997–2018 (Tables S1–S3).")
    st.write("9 years (2000, 2003–2008, 2010, 2011) are copies of earlier years ")
    st.write("and are excluded from every chart.")
    st.dataframe(yearly[["year", "cars_used"]], hide_index=True)
