import streamlit as st
import pandas as pd
import glob
import os

# Page settings
st.set_page_config(
    page_title="Consumer Waiting Time Dashboard",
    layout="wide"
)

# Dashboard heading
st.title("Consumer Waiting Time Dashboard")
st.write("Vidarbha Urja Vitran Limited")

# Find all monthly CSV files
data_files = glob.glob("data/VUVL_dockets_*.csv")

# Exclude target file
data_files = [
    file for file in data_files
    if "target" not in os.path.basename(file).lower()
]

# Read and combine monthly files
if not data_files:
    st.error("No monthly CSV files found in the data folder.")
    st.stop()

dataframes = []

for file in data_files:
    df = pd.read_csv(file)
    dataframes.append(df)

data = pd.concat(dataframes, ignore_index=True)

# Convert logged and closed dates into datetime format
data["LOGGED_AT"] = pd.to_datetime(
    data["LOGGED_AT"],
    dayfirst=True,
    errors="coerce"
)

data["CLOSED_AT"] = pd.to_datetime(
    data["CLOSED_AT"],
    dayfirst=True,
    errors="coerce"
)

# Calculate waiting time in hours
data["WAITING_HOURS"] = (
    data["CLOSED_AT"] - data["LOGGED_AT"]
).dt.total_seconds() / 3600

# Identify valid and invalid waiting times
valid_waiting = (
    data["LOGGED_AT"].notna()
    & data["CLOSED_AT"].notna()
    & (data["WAITING_HOURS"] >= 0)
)

invalid_waiting = (
    data["WAITING_HOURS"].notna()
    & (data["WAITING_HOURS"] < 0)
)

# Display calculation summary
st.subheader("Waiting Time Calculation")

st.write(
    "Records with valid waiting times:",
    int(valid_waiting.sum())
)

st.write(
    "Records with missing date values:",
    int(data["WAITING_HOURS"].isna().sum())
)

st.write(
    "Records with negative waiting times:",
    int(invalid_waiting.sum())
)

# Display sample calculations
st.subheader("Waiting Time Preview")

st.dataframe(
    data[
        ["DOCKET_NO", "LOGGED_AT", "CLOSED_AT",
         "STATUS", "WAITING_HOURS"]
    ].head(10),
    use_container_width=True
)

# Display basic information
st.success("Monthly CSV files loaded successfully!")

st.write("Number of monthly files:", len(data_files))
st.write("Total number of records:", len(data))

st.subheader("Data Preview")
st.dataframe(data.head(10), use_container_width=True)

st.subheader("Column Names")
st.write(data.columns.tolist())
# Check available consumer categories
st.subheader("Available Consumer Categories")

categories = sorted(
    data["CONS_CAT"].dropna().astype(str).unique().tolist()
)

st.write(categories)

# Check available subdivisions
st.subheader("Available Areas")

areas = sorted(
    data["SUBDIVISION"].dropna().astype(str).unique().tolist()
)

st.write(areas)

# Check complaint status
st.subheader("Available Complaint Status")

statuses = sorted(
    data["STATUS"].dropna().astype(str).unique().tolist()
)

st.write(statuses)
# =====================================
# STEP 27: INTERACTIVE DASHBOARD FILTERS
# =====================================

st.header("Consumer Service Analytics")

# Standardize text values without merging different spellings
data["CATEGORY_FILTER"] = (
    data["CONS_CAT"].fillna("Unknown").astype(str).str.strip().str.upper()
)

data["AREA_FILTER"] = (
    data["SUBDIVISION"].fillna("Unknown").astype(str).str.strip().str.upper()
)

data["STATUS_FILTER"] = (
    data["STATUS"].fillna("Unknown").astype(str).str.strip().str.upper()
)

# Date filter
valid_dates = data["LOGGED_AT"].dropna()

if valid_dates.empty:
    st.error("No valid logged dates available.")
    st.stop()

min_date = valid_dates.min().date()
max_date = valid_dates.max().date()

st.sidebar.header("Dashboard Filters")

selected_dates = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Category filter
category_options = sorted(data["CATEGORY_FILTER"].unique())

selected_categories = st.sidebar.multiselect(
    "Select Consumer Category",
    options=category_options,
    default=category_options
)

# Area filter
area_options = sorted(data["AREA_FILTER"].unique())

selected_areas = st.sidebar.multiselect(
    "Select Area",
    options=area_options,
    default=area_options
)

# Apply filters
if len(selected_dates) == 2:
    start_date, end_date = selected_dates

    filtered_data = data[
        (data["LOGGED_AT"].dt.date >= start_date)
        & (data["LOGGED_AT"].dt.date <= end_date)
        & (data["CATEGORY_FILTER"].isin(selected_categories))
        & (data["AREA_FILTER"].isin(selected_areas))
    ].copy()

    st.subheader("Filtered Data")
    st.write("Selected records:", len(filtered_data))

    st.dataframe(
        filtered_data.head(20),
        use_container_width=True
    )
else:
    st.info("Please select both start and end dates.")
# =====================================
# STEP 28: RANKED AREA WAITING TIME TABLE
# =====================================

st.header("Area-wise Waiting Time Ranking")

if len(selected_dates) == 2:

    # Keep only valid completed waiting times
    valid_area_data = filtered_data[
        filtered_data["WAITING_HOURS"].notna()
        & (filtered_data["WAITING_HOURS"] >= 0)
        & (filtered_data["STATUS_FILTER"] == "CLOSED")
    ].copy()

    if not valid_area_data.empty:

        # Calculate area-wise waiting time
        area_ranking = (
            valid_area_data
            .groupby("AREA_FILTER")
            .agg(
                Total_Complaints=("DOCKET_NO", "count"),
                Average_Waiting_Hours=("WAITING_HOURS", "mean"),
                Median_Waiting_Hours=("WAITING_HOURS", "median")
            )
            .reset_index()
        )

        # Longest average waiting time first
        area_ranking = area_ranking.sort_values(
            by="Average_Waiting_Hours",
            ascending=False
        )

        # Add rank
        area_ranking.insert(
            0,
            "Rank",
            range(1, len(area_ranking) + 1)
        )

        # Round waiting times
        area_ranking["Average_Waiting_Hours"] = (
            area_ranking["Average_Waiting_Hours"].round(2)
        )

        area_ranking["Median_Waiting_Hours"] = (
            area_ranking["Median_Waiting_Hours"].round(2)
        )

        st.write(
            "Areas are ranked from highest to lowest average "
            "waiting time. Only valid closed complaints are included."
        )

        st.dataframe(
            area_ranking,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.warning(
            "No valid closed complaints found for the selected filters."
        )
# =====================================
# STEP 29: DAILY WAITING TIME TREND
# =====================================

st.header("Daily Waiting Time Trend")

# Use valid completed complaints only
daily_data = valid_area_data.copy()

if not daily_data.empty:

    # Extract date from logged timestamp
    daily_data["LOGGED_DATE"] = (
        daily_data["LOGGED_AT"].dt.date
    )

    # Calculate average waiting time by day
    daily_trend = (
        daily_data
        .groupby("LOGGED_DATE")
        .agg(
            Average_Waiting_Hours=("WAITING_HOURS", "mean"),
            Total_Complaints=("DOCKET_NO", "count")
        )
        .reset_index()
        .sort_values("LOGGED_DATE")
    )

    # Draw daily trend chart
    st.line_chart(
        daily_trend,
        x="LOGGED_DATE",
        y="Average_Waiting_Hours"
    )

    st.subheader("Daily Trend Data")

    st.dataframe(
        daily_trend,
        use_container_width=True,
        hide_index=True
        
    )

st.subheader("Daily Complaint Count Trend")

st.line_chart(
    daily_trend,
    x="LOGGED_DATE",
    y="Total_Complaints"
)

st.header("Category-wise Waiting Time Analysis")

if not valid_area_data.empty:

    category_analysis = (
        valid_area_data
        .groupby("CATEGORY_FILTER")
        .agg(
            Total_Complaints=("DOCKET_NO", "count"),
            Average_Waiting_Hours=("WAITING_HOURS", "mean"),
            Median_Waiting_Hours=("WAITING_HOURS", "median")
        )
        .reset_index()
        .sort_values(
            by="Average_Waiting_Hours",
            ascending=False
        )
    )

    category_analysis["Average_Waiting_Hours"] = (
        category_analysis["Average_Waiting_Hours"].round(2)
    )

    category_analysis["Median_Waiting_Hours"] = (
        category_analysis["Median_Waiting_Hours"].round(2)
    )

    st.subheader("Average Waiting Time by Category")

    st.bar_chart(
        category_analysis,
        x="CATEGORY_FILTER",
        y="Average_Waiting_Hours"
    )

    st.subheader("Category-wise Analysis Table")

    st.dataframe(
        category_analysis,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No valid completed complaint records available.")

    st.header("Area-wise Complaint Analysis")

if not filtered_data.empty:

    area_complaints = (
        filtered_data
        .groupby("AREA_FILTER")
        .agg(
            Total_Complaints=("DOCKET_NO", "count")
        )
        .reset_index()
        .sort_values(
            by="Total_Complaints",
            ascending=False
        )
    )

    st.subheader("Complaints by Area")

    st.bar_chart(
        area_complaints,
        x="AREA_FILTER",
        y="Total_Complaints"
    )

    st.subheader("Area-wise Complaint Table")

    st.dataframe(
        area_complaints,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No complaint records available.")

    st.header("Consumer Category Complaint Analysis")

if not filtered_data.empty:

    category_complaints = (
        filtered_data
        .groupby("CATEGORY_FILTER")
        .agg(
            Total_Complaints=("DOCKET_NO", "count")
        )
        .reset_index()
        .sort_values(
            by="Total_Complaints",
            ascending=False
        )
    )

    st.subheader("Complaints by Consumer Category")

    st.bar_chart(
        category_complaints,
        x="CATEGORY_FILTER",
        y="Total_Complaints"
    )

    st.subheader("Category-wise Complaint Count Table")

    st.dataframe(
        category_complaints,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No category complaint records available.")

    st.header("Complaint Status Analysis")

if not filtered_data.empty:

    status_analysis = (
        filtered_data
        .groupby("STATUS_FILTER")
        .agg(
            Total_Complaints=("DOCKET_NO", "count")
        )
        .reset_index()
        .sort_values(
            by="Total_Complaints",
            ascending=False
        )
    )

    st.subheader("Complaints by Status")

    st.bar_chart(
        status_analysis,
        x="STATUS_FILTER",
        y="Total_Complaints"
    )

    st.subheader("Complaint Status Table")

    st.dataframe(
        status_analysis,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No complaint records available.")

    st.header("Average Waiting Time by Area")

if not valid_area_data.empty:

    area_waiting_chart = (
        valid_area_data
        .groupby("AREA_FILTER")
        .agg(
            Average_Waiting_Hours=("WAITING_HOURS", "mean")
        )
        .reset_index()
        .sort_values(
            by="Average_Waiting_Hours",
            ascending=False
        )
    )

    area_waiting_chart["Average_Waiting_Hours"] = (
        area_waiting_chart["Average_Waiting_Hours"].round(2)
    )

    st.bar_chart(
        area_waiting_chart,
        x="AREA_FILTER",
        y="Average_Waiting_Hours"
    )

    st.dataframe(
        area_waiting_chart,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No valid waiting-time records available.")

    st.header("Average Waiting Time by Consumer Category")

if not valid_area_data.empty:

    category_waiting_chart = (
        valid_area_data
        .groupby("CATEGORY_FILTER")
        .agg(
            Average_Waiting_Hours=("WAITING_HOURS", "mean")
        )
        .reset_index()
        .sort_values(
            by="Average_Waiting_Hours",
            ascending=False
        )
    )

    category_waiting_chart["Average_Waiting_Hours"] = (
        category_waiting_chart["Average_Waiting_Hours"].round(2)
    )

    st.bar_chart(
        category_waiting_chart,
        x="CATEGORY_FILTER",
        y="Average_Waiting_Hours"
    )

    st.dataframe(
        category_waiting_chart,
        use_container_width=True,
        hide_index=True
    )

else:
    st.warning("No valid waiting-time records available.")

    st.header("Waiting Time Summary")

if not valid_area_data.empty:

    minimum_waiting = valid_area_data["WAITING_HOURS"].min()
    maximum_waiting = valid_area_data["WAITING_HOURS"].max()
    average_waiting = valid_area_data["WAITING_HOURS"].mean()
    median_waiting = valid_area_data["WAITING_HOURS"].median()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Minimum Hours", round(minimum_waiting, 2))
    col2.metric("Maximum Hours", round(maximum_waiting, 2))
    col3.metric("Average Hours", round(average_waiting, 2))
    col4.metric("Median Hours", round(median_waiting, 2))

else:
    st.warning("No valid waiting-time records available.")

    st.header("Rural vs Urban Waiting Time Analysis")

st.info(
    "Rural and urban comparison cannot be calculated "
    "because the dataset does not contain a rural/urban classification column."
)

st.header("Data Quality Analysis")

total_records = len(data)

valid_records = int(valid_waiting.sum())

missing_records = int(data["WAITING_HOURS"].isna().sum())

negative_records = int(
    (data["WAITING_HOURS"] < 0).sum()
)

col1, col2 = st.columns(2)

col1.metric("Total Records", total_records)
col2.metric("Valid Waiting Records", valid_records)

col3, col4 = st.columns(2)

col3.metric("Missing Waiting Records", missing_records)
col4.metric("Negative Waiting Records", negative_records)

st.header("Download Dashboard Data")

download_data = filtered_data.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Data (CSV)",
    data=download_data,
    file_name="filtered_consumer_complaints.csv",
    mime="text/csv"
)

    