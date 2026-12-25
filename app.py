
import streamlit as st
import pandas as pd
import plotly.express as px
from chatbot import answer_question

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

# Load data
@st.cache_data
def load_data():
    orders = pd.read_csv(
        "data/cleaned/orders_with_economics.csv"
    )

    assignments = pd.read_csv(
        "data/raw/experiment_assignment.csv"
    )

    orders = orders.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    return orders

orders = load_data()

st.title("🌙 Zippto Night Owl")
st.caption("Midnight Delivery | Business Intelligence Dashboard")

# Sidebar filters
st.sidebar.header("Dashboard Filters")

cities = st.sidebar.multiselect(
    "Select City",
    sorted(orders["city"].unique()),
    default=sorted(orders["city"].unique())
)

bands = st.sidebar.multiselect(
    "Hour Band",
    ["Day", "Night"],
    default=["Day", "Night"]
)

weeks = st.sidebar.slider(
    "Select Week Range",
    1, 16, (9, 16)
)

groups = st.sidebar.multiselect(
    "Experiment Group",
    ["control", "free_delivery"],
    default=["control", "free_delivery"]
)

# Apply filters
data = orders[
    orders["city"].isin(cities)
    & orders["hour_band"].isin(bands)
    & orders["week"].between(weeks[0], weeks[1])
    & orders["experiment_group"].isin(groups)
].copy()

if data.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

# Calculate KPIs
total_orders = len(data)
net_gmv = data["net_gmv"].sum()
aov = data["gmv"].mean()
margin = data["contribution_margin"].mean()
on_time = data["on_time"].mean() * 100

night = data[data["hour_band"] == "Night"]

repeat_counts = night.groupby("customer_id").size()

repeat_rate = (
    (repeat_counts >= 2).mean() * 100
    if len(repeat_counts) > 0 else None
)

# KPI cards
st.subheader("Key Performance Indicators")

c1, c2, c3 = st.columns(3)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Net GMV", f"₹{net_gmv:,.2f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")

c4, c5, c6 = st.columns(3)

c4.metric("Margin per Order", f"₹{margin:,.2f}")

c5.metric(
    "Night Repeat Rate",
    f"{repeat_rate:.2f}%" if repeat_rate is not None
    else "N/A"
)

c6.metric("On-Time Delivery", f"{on_time:.2f}%")

st.divider()

# Dashboard tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "Overview",
    "Unit Economics",
    "Experiment",
    "Order Drill-Down"
])

# Overview
with tab1:

    weekly = data.groupby(
        ["week", "hour_band"]
    ).size().reset_index(name="orders")

    fig = px.line(
        weekly,
        x="week",
        y="orders",
        color="hour_band",
        markers=True,
        title="Weekly Order Trends",
        color_discrete_map={
            "Day": "#38BDF8",
            "Night": "#A78BFA"
        }
    )

    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)

    city_gmv = data.groupby(
        "city"
    )["net_gmv"].sum().reset_index()

    left.plotly_chart(
        px.bar(
            city_gmv,
            x="city",
            y="net_gmv",
            color="city",
            title="Net GMV by City"
        ),
        use_container_width=True
    )

    band_orders = data.groupby(
        "hour_band"
    ).size().reset_index(name="orders")

    right.plotly_chart(
        px.pie(
            band_orders,
            names="hour_band",
            values="orders",
            hole=0.55,
            title="Day vs Night Orders"
        ),
        use_container_width=True
    )

    hourly = data.groupby(
        "hour"
    ).size().reset_index(name="orders")

    st.plotly_chart(
        px.bar(
            hourly,
            x="hour",
            y="orders",
            title="Orders by Hour (IST)"
        ),
        use_container_width=True
    )

# Unit economics
with tab2:

    economics = data.groupby(
        ["city", "hour_band"]
    ).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging=("packaging_cost", "sum"),
        store_cost=("night_store_cost", "sum"),
        total_margin=("contribution_margin", "sum"),
        margin_per_order=("contribution_margin", "mean")
    ).reset_index()

    st.plotly_chart(
        px.bar(
            economics,
            x="city",
            y="margin_per_order",
            color="hour_band",
            barmode="group",
            title="Contribution Margin by City and Hour Band"
        ),
        use_container_width=True
    )

    st.subheader("Unit Economics Breakdown")

    st.dataframe(
        economics.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Night store costs are allocated using full "
        "store-night order volumes before filtering. "
        "The dataset contains no zero-order store-nights."
    )

# Experiment
with tab3:

    st.subheader("Free Delivery Experiment")

    st.info(
        "This section shows the full eight-week experiment "
        "population and is independent of sidebar filters."
    )

    experiment = pd.read_csv(
        "outputs/experiment_summary.csv"
    )

    weekly_exp = pd.read_csv(
        "outputs/experiment_weekly.csv"
    )

    significance = pd.read_csv(
        "outputs/experiment_significance.csv"
    )

    left, right = st.columns(2)

    left.plotly_chart(
        px.bar(
            experiment,
            x="experiment_group",
            y="orders_per_user",
            color="experiment_group",
            title="Night Orders per Assigned User"
        ),
        use_container_width=True
    )

    right.plotly_chart(
        px.bar(
            experiment,
            x="experiment_group",
            y="margin_per_user",
            color="experiment_group",
            title="Contribution Margin per Assigned User"
        ),
        use_container_width=True
    )

    st.plotly_chart(
        px.line(
            weekly_exp,
            x="week",
            y="lift_percentage",
            markers=True,
            title="Weekly Frequency Lift (%)"
        ),
        use_container_width=True
    )

    st.subheader("Statistical Significance")

    st.dataframe(
        significance,
        use_container_width=True,
        hide_index=True
    )

# Drill-down
with tab4:

    st.subheader("Explore Individual Orders")

    selected_city = st.selectbox(
        "Drill Down by City",
        sorted(data["city"].unique())
    )

    city_data = data[data["city"] == selected_city]

    selected_store = st.selectbox(
        "Select Store",
        sorted(city_data["store_id"].unique())
    )

    details = city_data[
        city_data["store_id"] == selected_store
    ]

    st.metric("Matching Orders", len(details))
    st.dataframe(
        details[[
            "order_id",
            "created_at",
            "city",
            "store_id",
            "hour_band",
            "gmv",
            "net_gmv",
            "contribution_margin",
            "on_time"
        ]],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Filtered Orders",
        details.to_csv(index=False),
        file_name="filtered_orders.csv",
        mime="text/csv"
    )

st.divider()

st.caption(
    "Zippto Night Owl Analytics | AccioJob Round 2"
)
st.divider()

st.header("💬 Ask Your Data")

st.caption(
    "Ask questions about Zippto's business performance. "
    "Answers are based on the full dataset or launch period, "
    "independent of sidebar filters."
)

with st.expander("Example Questions"):
    st.write("Which city is the least profitable?")
    st.write("What is the night repeat rate?")
    st.write("Is free delivery profitable?")
    st.write("What is the four-week forecast?")
    st.write("How many orders are needed to break even?")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask about your data...")

if question:

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.write(question)

    response = answer_question(question)

    with st.chat_message("assistant"):
        st.write(response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })