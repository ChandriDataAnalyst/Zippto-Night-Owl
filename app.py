
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# Page configuration
st.set_page_config(
    page_title="Zippto Night Owl Dashboard",
    page_icon="🌙",
    layout="wide"
)

# Dashboard title
st.title("🌙 ZIPPTO NIGHT OWL")
st.subheader("Are Late-Night Orders Making or Losing Money?")

st.markdown("""
### Business Performance Dashboard

Compare daytime and nighttime orders,
revenue, delivery performance and customer activity.
""")

# Load processed data
orders = pd.read_csv(
    "data/processed/launch_delivered_orders.csv.gz"
)

# Load experiment assignment data
experiment = pd.read_csv(
    "data/raw/extracted/experiment_assignment.csv"
)

# Connect experiment group to customer orders
orders = orders.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left"
)

# Sidebar filters
st.sidebar.header("Dashboard Filters")

# 1. Day / Night filter
periods = st.sidebar.radio(
    "Select Time Period",
    options=["Day", "Night"],
    index=0
)

periods = [periods]

# 2. City filter
cities = st.sidebar.multiselect(
    "Select City",
    options=sorted(orders["city"].dropna().unique()),
    default=sorted(orders["city"].dropna().unique())
)

# 3. Hour band filter
hour_bands = {
    "Night (12 AM–3 AM)": [0, 1, 2, 3],
    "Early morning (4 AM–5 AM)": [4, 5],
    "Day (6 AM–9 PM)": list(range(6, 22)),
    "Late evening (10 PM–11 PM)": [22, 23]
}

selected_bands = st.sidebar.multiselect(
    "Select Hour Band",
    options=list(hour_bands.keys()),
    default=list(hour_bands.keys())
)

selected_hours = [
    hour
    for band in selected_bands
    for hour in hour_bands[band]
]

# 4. Week filter
orders["week"] = (
    pd.to_datetime(orders["order_date_ist"])
    .dt.to_period("W")
    .astype(str)
)

weeks = st.sidebar.multiselect(
    "Select Week",
    options=sorted(orders["week"].dropna().unique()),
    default=sorted(orders["week"].dropna().unique())
)

# 5. Experiment group filter
experiment_group = st.sidebar.selectbox(
    "Select Experiment Group",
    options=[
        "All customers",
        "control",
        "free_delivery",
        "Not assigned"
    ]
)

# Apply first four filters
filtered = orders[
    (orders["time_period"].isin(periods)) &
    (orders["city"].isin(cities)) &
    (orders["order_hour_ist"].isin(selected_hours)) &
    (orders["week"].isin(weeks))
].copy()

# Apply experiment filter
if experiment_group == "control":
    filtered = filtered[
        filtered["experiment_group"] == "control"
    ].copy()

elif experiment_group == "free_delivery":
    filtered = filtered[
        filtered["experiment_group"] == "free_delivery"
    ].copy()

elif experiment_group == "Not assigned":
    filtered = filtered[
        filtered["experiment_group"].isna()
    ].copy()

# Key performance indicators
total_orders = len(filtered)
total_gmv = filtered["gmv"].sum()

average_order_value = (
    filtered["gmv"].mean()
    if total_orders > 0 else 0
)

# Contribution margin calculation
filtered["rider_cost"] = filtered["order_hour_ist"].apply(
    lambda hour: 58 if 0 <= hour <= 3
    else 42 if hour in [4, 5, 22, 23]
    else 34
)

filtered["packaging_cost"] = 7

filtered["net_revenue"] = (
    0.22 * (filtered["gmv"] - filtered["discount"])
    + filtered["delivery_fee"]
)

filtered["contribution"] = (
    filtered["net_revenue"]
    - filtered["rider_cost"]
    - filtered["packaging_cost"]
)

contribution_per_order = (
    filtered["contribution"].mean()
    if total_orders > 0 else 0
)

# Display KPIs
col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Delivered Orders",
    f"{total_orders:,}"
)

col2.metric(
    "Total GMV",
    f"₹{total_gmv:,.2f}"
)

col3.metric(
    "Average Order Value",
    f"₹{average_order_value:,.2f}"
)

col4.metric(
    "Contribution Margin / Order",
    f"₹{contribution_per_order:,.2f}"
)

st.divider()

# Chart 1: Day vs Night Orders
st.subheader("1. Day vs Night Orders")

order_counts = filtered.groupby("time_period").size()

fig, ax = plt.subplots(figsize=(8, 4))
order_counts.plot(kind="bar", ax=ax)

ax.set_xlabel("Time Period")
ax.set_ylabel("Number of Orders")
ax.set_title("Delivered Orders Comparison")

st.pyplot(fig)
plt.close(fig)

# Chart 2: Average Order Value
st.subheader("2. Average Order Value")

aov_data = filtered.groupby("time_period")["gmv"].mean()

fig, ax = plt.subplots(figsize=(8, 4))
aov_data.plot(kind="bar", ax=ax)

ax.set_ylabel("Average Order Value (₹)")
ax.set_title("Day vs Night AOV")

st.pyplot(fig)
plt.close(fig)

# Chart 3: On-Time Delivery
st.subheader("3. On-Time Delivery Performance")

if "is_on_time" in filtered.columns:

    ontime = (
        filtered.groupby("time_period")["is_on_time"].mean()
        * 100
    )

    fig, ax = plt.subplots(figsize=(8, 4))
    ontime.plot(kind="bar", ax=ax)

    ax.set_ylabel("On-Time Delivery (%)")
    ax.set_title("On-Time Delivery Comparison")

    st.pyplot(fig)
    plt.close(fig)

# Chart 4: Order Data Preview
st.subheader("4. Order Data Preview")

st.dataframe(
    filtered.head(100),
    use_container_width=True
)

# Chart 5: Contribution Margin Comparison
st.subheader("5. Contribution Margin Per Order")

margin_data = pd.Series({
    "Day": 97.17,
    "Night": -21.52
})

fig, ax = plt.subplots(figsize=(8, 4))
margin_data.plot(kind="bar", ax=ax)

ax.set_ylabel("Contribution Margin (₹)")
ax.set_title("Day vs Night Contribution Per Order")
ax.axhline(0)

st.pyplot(fig)
plt.close(fig)

st.info(
    "Day contribution: ₹97.17 per order | "
    "Night contribution: -₹21.52 per order"
)

# Chart 6: Night Repeat Customer Rate
st.subheader("6. Night Repeat Customer Rate")

repeat_data = pd.Series({
    "Repeat Customers": 85.72,
    "One-Time Customers": 14.28
})

fig, ax = plt.subplots()

repeat_data.plot(kind="pie", autopct="%1.1f%%", ax=ax)

ax.set_ylabel("")
ax.set_title("Night Customer Repeat Rate")

st.pyplot(fig)
plt.close(fig)

st.info("Night repeat customer rate: 85.72%")

# Chart 7: Night Contribution Margin by City
st.divider()
st.subheader("7. Night Contribution Margin by City")

city_margin = pd.Series({
    "Bengaluru": -1.77,
    "Mumbai": -9.41,
    "Gurugram": -50.65,
    "Hyderabad": -52.14
})

fig, ax = plt.subplots(figsize=(9, 5))
city_margin.plot(kind="bar", ax=ax)

ax.set_xlabel("City")
ax.set_ylabel("Contribution Margin per Order (₹)")
ax.set_title("Night Contribution Margin by City")
ax.axhline(0)

plt.xticks(rotation=0)
plt.tight_layout()

st.pyplot(fig)
plt.close(fig)

# Chart 8: Day vs Night Refund Rate
st.divider()
st.subheader("8. Day vs Night Refund Rate")

refund_data = pd.Series({
    "Day": 1.66,
    "Night": 3.71
})

fig, ax = plt.subplots(figsize=(8, 5))
refund_data.plot(kind="bar", ax=ax)

ax.set_xlabel("Time Period")
ax.set_ylabel("Refund Rate (%)")
ax.set_title("Day vs Night Refund Rate")
ax.set_ylim(0, 5)

plt.xticks(rotation=0)
plt.tight_layout()

st.pyplot(fig)
plt.close(fig)

st.info(
    "Day refund rate: 1.66% | Night refund rate: 3.71%"
)

# Chart 9: Free Delivery Experiment
st.divider()
st.subheader("9. Free Delivery vs Control Experiment")

experiment_data = pd.Series({
    "Control": 0.6501,
    "Free Delivery": 0.7467
})

fig, ax = plt.subplots(figsize=(8, 5))
experiment_data.plot(kind="bar", ax=ax)

ax.set_xlabel("Experiment Group")
ax.set_ylabel("Night Orders per Assigned User")
ax.set_title("Free Delivery vs Control")
ax.set_ylim(0, 0.9)

plt.xticks(rotation=0)
plt.tight_layout()

st.pyplot(fig)
plt.close(fig)

st.success("Free Delivery Experiment Lift: 14.85%")

# Footer
st.success(
    "Zippto Night Owl Dashboard Loaded Successfully!"
)
