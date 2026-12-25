import io
import logging
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from chatbot import answer_question

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
CLEANED = ROOT / "data" / "cleaned"
OUTPUTS = ROOT / "outputs"

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide",
)

BAND_COLORS = {"Day": "#38BDF8", "Night": "#A78BFA"}
GROUP_COLORS = {"control": "#38BDF8", "free_delivery": "#A78BFA"}


# --- Prepare the data locally or on Streamlit Community Cloud ---

def ensure_data():
    """Re-use local data; otherwise rebuild from the competition ZIP."""
    if (
        (CLEANED / "orders_with_economics.csv").is_file()
        and (RAW / "experiment_assignment.csv").is_file()
    ):
        return

    RAW.mkdir(parents=True, exist_ok=True)
    CLEANED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)

    # The dataset link belongs in Streamlit's private Secrets settings,
    # not in the public GitHub repository.
    url = st.secrets["ZIPPTO_DATASET_URL"]
    if not isinstance(url, str) or not url.startswith("https://"):
        raise ValueError("ZIPPTO_DATASET_URL must be an HTTPS URL.")

    request = urllib.request.Request(
        url, headers={"User-Agent": "Zippto-Night-Owl-Dashboard/1.0"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        archive = response.read()

    required_files = [
        "orders.csv",
        "customers.csv",
        "stores.csv",
        "riders.csv",
        "experiment_assignment.csv",
        "cost_sheet.json",
        "cost_rider_by_hour.csv",
    ]

    # Extract only the known files, never arbitrary archive paths.
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        missing = set(required_files) - set(z.namelist())
        if missing:
            raise ValueError("The dataset ZIP does not contain the expected files.")
        for filename in required_files:
            (RAW / filename).write_bytes(z.read(filename))

    for filename in ["02_data_cleaning.py", "03_unit_economics.py"]:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / filename)],
            cwd=ROOT,
            check=True,
        )

    if not (CLEANED / "orders_with_economics.csv").is_file():
        raise RuntimeError("Data preprocessing did not create the expected file.")


@st.cache_data(show_spinner="Loading cleaned order data...")
def load_data():
    orders = pd.read_csv(
        CLEANED / "orders_with_economics.csv",
        usecols=[
            "order_id", "customer_id", "store_id", "city", "week",
            "hour", "hour_band", "gmv", "net_gmv", "on_time",
            "net_revenue", "rider_cost_per_order", "packaging_cost",
            "night_store_cost", "contribution_margin",
        ],
    )
    assignments = pd.read_csv(
        RAW / "experiment_assignment.csv",
        usecols=["customer_id", "experiment_group"],
    )
    return orders.merge(
        assignments,
        on="customer_id",
        how="left",
        validate="many_to_one",
    )


@st.cache_data
def read_output(filename):
    return pd.read_csv(OUTPUTS / filename)


try:
    with st.spinner("Preparing dashboard data..."):
        ensure_data()
    orders = load_data()
except Exception:
    logging.exception("Dashboard data initialization failed.")
    st.error(
        "The dashboard data could not be prepared. "
        "Check the dataset configuration and application logs."
    )
    st.stop()


# --- Header and sidebar filters ---

st.title("🌙 Zippto Night Owl")
st.caption("Midnight Delivery | Business Intelligence Dashboard")

st.sidebar.header("Dashboard Filters")

city_options = sorted(orders["city"].dropna().unique().tolist())
cities = st.sidebar.multiselect("Select City", city_options, default=city_options)
bands = st.sidebar.multiselect("Hour Band", ["Day", "Night"], default=["Day", "Night"])
weeks = st.sidebar.slider("Select Week Range", 1, 16, (9, 16))
groups = st.sidebar.multiselect(
    "Experiment Group",
    ["control", "free_delivery"],
    default=["control", "free_delivery"],
)

data = orders.loc[
    orders["city"].isin(cities)
    & orders["hour_band"].isin(bands)
    & orders["week"].between(weeks[0], weeks[1])
    & orders["experiment_group"].isin(groups)
].copy()

if data.empty:
    st.warning("No orders match the selected filters. Adjust your selections.")
    st.stop()

# --- KPIs ---

night = data.loc[data["hour_band"] == "Night"]
night_counts = night.groupby("customer_id").size()
repeat_rate = (night_counts >= 2).mean() * 100 if not night_counts.empty else None

st.subheader("Key Performance Indicators")
c1, c2, c3 = st.columns(3)
c1.metric("Delivered Orders", f"{len(data):,}")
c2.metric("Net GMV", f"₹{data['net_gmv'].sum():,.2f}")
c3.metric("Average Order Value", f"₹{data['gmv'].mean():,.2f}")

c4, c5, c6 = st.columns(3)
c4.metric("Margin per Order", f"₹{data['contribution_margin'].mean():,.2f}")
c5.metric("Night Repeat Rate", f"{repeat_rate:.2f}%" if repeat_rate is not None else "N/A")
c6.metric("On-Time Delivery", f"{100 * data['on_time'].mean():.2f}%")

st.divider()
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Overview", "Unit Economics", "Experiment", "Order Drill-Down", "Forecast"]
)

# --- Overview ---

with tab1:
    weekly = data.groupby(["week", "hour_band"]).size().reset_index(name="orders")
    st.plotly_chart(
        px.line(
            weekly, x="week", y="orders", color="hour_band", markers=True,
            title="Weekly Order Trends", color_discrete_map=BAND_COLORS,
            labels={"week": "Week", "orders": "Delivered orders", "hour_band": "Hour band"},
        ),
        width="stretch",
        key="weekly_orders",
    )

    left, right = st.columns(2)
    city_gmv = data.groupby("city", as_index=False)["net_gmv"].sum()
    left.plotly_chart(
        px.bar(
            city_gmv, x="city", y="net_gmv", color="city",
            title="Net GMV by City", labels={"net_gmv": "Net GMV (INR)", "city": "City"},
        ),
        width="stretch",
        key="city_gmv",
    )

    band_orders = data.groupby("hour_band").size().reset_index(name="orders")
    right.plotly_chart(
        px.pie(
            band_orders, names="hour_band", values="orders", hole=0.55,
            title="Day vs Night Orders", color="hour_band",
            color_discrete_map=BAND_COLORS,
        ),
        width="stretch",
        key="band_orders",
    )

    hourly = data.groupby("hour").size().reset_index(name="orders")
    st.plotly_chart(
        px.bar(
            hourly, x="hour", y="orders", title="Orders by Hour (IST)",
            labels={"hour": "Hour (IST)", "orders": "Delivered orders"},
        ),
        width="stretch",
        key="hourly_orders",
    )

# --- Unit economics ---

with tab2:
    economics = data.groupby(["city", "hour_band"]).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging=("packaging_cost", "sum"),
        store_cost=("night_store_cost", "sum"),
        total_margin=("contribution_margin", "sum"),
        margin_per_order=("contribution_margin", "mean"),
    ).reset_index()

    st.plotly_chart(
        px.bar(
            economics, x="city", y="margin_per_order", color="hour_band",
            barmode="group", title="Contribution Margin by City and Hour Band",
            color_discrete_map=BAND_COLORS,
            labels={"city": "City", "margin_per_order": "Margin/order (INR)", "hour_band": "Hour band"},
        ),
        width="stretch",
        key="city_margin",
    )
    st.subheader("Unit Economics Breakdown")
    st.dataframe(economics.round(2), width="stretch", hide_index=True)
    st.caption(
        "Store-night costs are allocated using full store-night volumes before filtering. "
        "The supplied dataset has no empty post-launch store-nights. "
        "Net revenue follows the supplied cost sheet; refunds reduce net GMV separately."
    )

# --- Experiment: retain the entire randomised population ---

with tab3:
    st.subheader("Free Delivery Experiment")
    st.info(
        "This section uses the complete eight-week randomised experiment, "
        "including customers who placed zero orders, and is independent of sidebar filters."
    )

    experiment = read_output("experiment_summary.csv")
    weekly_exp = read_output("experiment_weekly.csv")
    significance = read_output("experiment_significance.csv")

    left, right = st.columns(2)
    left.plotly_chart(
        px.bar(
            experiment, x="experiment_group", y="orders_per_user",
            color="experiment_group", color_discrete_map=GROUP_COLORS,
            title="Night Orders per Assigned User",
            labels={"experiment_group": "Group", "orders_per_user": "Orders/user"},
        ),
        width="stretch",
        key="experiment_frequency",
    )
    right.plotly_chart(
        px.bar(
            experiment, x="experiment_group", y="margin_per_user",
            color="experiment_group", color_discrete_map=GROUP_COLORS,
            title="Contribution Margin per Assigned User",
            labels={"experiment_group": "Group", "margin_per_user": "Margin/user (INR)"},
        ),
        width="stretch",
        key="experiment_margin",
    )

    st.subheader("Experiment Summary")
    st.dataframe(experiment.round(4), width="stretch", hide_index=True)
    st.plotly_chart(
        px.line(
            weekly_exp, x="week", y="lift_percentage", markers=True,
            title="Weekly Frequency Lift (%)",
            labels={"week": "Week", "lift_percentage": "Lift (%)"},
        ),
        width="stretch",
        key="weekly_lift",
    )

    st.subheader("Statistical Significance")
    st.dataframe(significance, width="stretch", hide_index=True)
    st.caption("Treatment minus control; customer-level tests and 95% confidence intervals.")

# --- Drill-down and privacy-conscious download ---

with tab4:
    st.subheader("Explore Individual Orders")
    selected_city = st.selectbox("Drill Down by City", sorted(data["city"].unique()))
    city_data = data.loc[data["city"] == selected_city]
    selected_store = st.selectbox("Select Store", sorted(city_data["store_id"].unique()))
    details = city_data.loc[city_data["store_id"] == selected_store]

    st.metric("Matching Orders", f"{len(details):,}")

    # The public dashboard shows a limited example of transaction metrics,
    # without customer, rider or order identifiers or precise timestamps.
    safe_columns = [
        "city", "store_id", "week", "hour_band", "hour",
        "gmv", "net_gmv", "contribution_margin", "on_time",
    ]
    st.caption("Example transactions (up to 100 rows; identifiers withheld).")
    st.dataframe(
        details.loc[:, safe_columns].head(100).round(2),
        width="stretch",
        hide_index=True,
    )

    st.subheader("Store and Week Breakdown")
    store_summary = details.groupby(["city", "store_id", "week", "hour_band"]).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        margin_per_order=("contribution_margin", "mean"),
        on_time_percentage=("on_time", lambda x: x.mean() * 100),
    ).reset_index()

    st.dataframe(store_summary.round(2), width="stretch", hide_index=True)
    st.download_button(
        "Download Filtered Store Summary",
        store_summary.round(2).to_csv(index=False),
        file_name="filtered_store_summary.csv",
        mime="text/csv",
        key="download_store_summary",
    )

# --- Four-week forecast ---

with tab5:
    st.subheader("Four-Week Night Demand Forecast")
    st.caption("Full launch-period forecast; independent of sidebar filters.")
    history = read_output("forecast_historical.csv")
    forecast = read_output("four_week_forecast.csv")
    validation = read_output("forecast_model_validation.csv")

    f1, f2, f3 = st.columns(3)
    f1.metric("Forecast Orders", f"{forecast['forecast_orders'].sum():,}")
    f2.metric("Forecast GMV", f"₹{forecast['forecast_gmv'].sum():,.2f}")
    f3.metric("Forecast Contribution", f"₹{forecast['forecast_margin'].sum():,.2f}")

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=history["week"], y=history["total_orders"],
        mode="lines+markers", name="Actual orders",
        line=dict(color=BAND_COLORS["Night"]),
    ))
    fig.add_trace(go.Scatter(
        x=forecast["week"], y=forecast["forecast_orders"],
        mode="lines+markers", name="Forecast orders",
        line=dict(color=BAND_COLORS["Day"], dash="dash"),
    ))

    if "break_even_orders" in forecast.columns:
        break_even = int(forecast["break_even_orders"].iloc[0])
        fig.add_hline(
            y=break_even, line_dash="dot", line_color="#F87171",
            annotation_text=f"Break-even: {break_even:,} orders/week",
        )

    fig.update_layout(
        title="Actual vs Forecast Night Orders",
        xaxis_title="Week",
        yaxis_title="Night orders",
    )
    st.plotly_chart(fig, width="stretch", key="forecast_orders")
    st.dataframe(forecast.round(2), width="stretch", hide_index=True)
    st.subheader("Model Validation (MAE)")
    st.dataframe(validation.round(2), width="stretch", hide_index=True)
    st.caption(
        "The moving-average model was selected using rolling validation. "
        "Only eight post-launch weeks are available; projections assume unchanged operating conditions."
    )

# --- Ask Your Data ---

st.divider()
st.header("💬 Ask Your Data")
st.caption(
    "Rule-based question answering using the calculated full-dataset and "
    "launch-period results, independent of dashboard filters."
)

with st.expander("Example Questions"):
    st.write("Which city is the least profitable?")
    st.write("What is the night repeat rate?")
    st.write("Is free delivery profitable?")
    st.write("What is the four-week forecast?")
    st.write("How many orders are needed to break even?")
    st.write("What is the refund rate?")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask about your data...")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("Calculating answer..."):
            try:
                response = answer_question(question)
            except Exception:
                logging.exception("Ask Your Data calculation failed.")
                response = "I could not calculate that answer. Try a supported question."
        st.write(response)
    st.session_state.messages.append({"role": "assistant", "content": response})

st.divider()
st.caption("Zippto Night Owl Analytics | AccioJob Round 2")
