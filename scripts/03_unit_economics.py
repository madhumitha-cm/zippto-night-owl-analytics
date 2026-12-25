import pandas as pd
import json

# 1. Load cleaned data and cost files
orders = pd.read_csv("data/cleaned/orders_cleaned.csv")
stores = pd.read_csv("data/raw/stores.csv")
rider_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")

with open("data/raw/cost_sheet.json") as file:
    costs = json.load(file)

# 2. Read cost values
gross_margin = costs["gross_margin_on_goods"]
packaging = costs["packaging_cost_per_order"]
night_cost = costs["night_store_cost_per_store_per_night_inr"]

# 3. Calculate revenue and variable costs
orders = orders.merge(
    rider_cost, on="hour", how="left", validate="many_to_one"
)

orders["net_revenue"] = (
    gross_margin * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["packaging_cost"] = packaging

orders["margin_before_store_cost"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
)

# 4. Filter orders since launch
launch_orders = orders[orders["since_launch"]].copy()

night = launch_orders[
    launch_orders["hour_band"] == "Night"
].copy()

# 5. Create every possible store-night
night_stores = stores[stores["night_enabled"]].copy()

dates = pd.DataFrame({
    "date": pd.date_range(
        "2026-09-28", periods=56
    ).strftime("%Y-%m-%d")
})

store_nights = night_stores.merge(dates, how="cross")

# 6. Count orders for each store-night
night_counts = night.groupby(
    ["store_id", "date"]
).size().reset_index(name="order_count")

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

store_nights["store_cost"] = night_cost

# 7. Allocate cost to orders on active nights
store_nights["cost_per_order"] = (
    store_nights["store_cost"]
    / store_nights["order_count"].replace(0, float("nan"))
)

allocation = store_nights[
    ["store_id", "date", "cost_per_order"]
]

orders = orders.merge(
    allocation,
    on=["store_id", "date"],
    how="left",
    validate="many_to_one"
)

orders["night_store_cost"] = 0.0

mask = (
    orders["since_launch"]
    & (orders["hour_band"] == "Night")
)

orders.loc[mask, "night_store_cost"] = (
    orders.loc[mask, "cost_per_order"].fillna(0)
)

orders["contribution_margin"] = (
    orders["margin_before_store_cost"]
    - orders["night_store_cost"]
)

# 8. Include store-nights with zero orders
empty_nights = store_nights[
    store_nights["order_count"] == 0
]

empty_cost = empty_nights["store_cost"].sum()

# 9. Calculate margin by city and hour band
launch_orders = orders[orders["since_launch"]].copy()

summary = launch_orders.groupby(
    ["city", "hour_band"]
).agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    store_cost=("night_store_cost", "sum"),
    total_margin=("contribution_margin", "sum")
).reset_index()

# Include empty store-night costs in city summaries
for city, group in empty_nights.groupby("city"):
    condition = (
        (summary["city"] == city)
        & (summary["hour_band"] == "Night")
    )

    extra_cost = group["store_cost"].sum()

    summary.loc[condition, "store_cost"] += extra_cost
    summary.loc[condition, "total_margin"] -= extra_cost

summary["margin_per_order"] = (
    summary["total_margin"] / summary["total_orders"]
)

# 10. Calculate overall night and day margin
overall = summary.groupby("hour_band")[
    ["total_orders", "total_margin", "store_cost"]
].sum()

overall["margin_per_order"] = (
    overall["total_margin"] / overall["total_orders"]
)

# 11. Validate total store cost
assert abs(
    summary["store_cost"].sum()
    - store_nights["store_cost"].sum()
) < 0.01

# 12. Display results
print("\nZIPPPTO NIGHT OWL - UNIT ECONOMICS")

print("\nNight-enabled stores:", len(night_stores))
print("Total store-nights:", len(store_nights))
print("Store-nights with zero orders:", len(empty_nights))
print("Cost of empty store-nights:", empty_cost)
print("Total night store cost:", store_nights["store_cost"].sum())

print("\nCity-wise contribution margin:")
print(summary.round(2).to_string(index=False))

print("\nOverall day and night margin:")
print(overall.round(2))

print("\nWorst performing night city:")
print(
    summary[summary["hour_band"] == "Night"]
    .sort_values("margin_per_order")
    .head(1)
    .to_string(index=False)
)

# 13. Save results
orders.to_csv(
    "data/cleaned/orders_with_economics.csv", index=False
)

store_nights.to_csv(
    "data/cleaned/store_nights.csv", index=False
)

summary.to_csv(
    "outputs/unit_economics_by_city.csv", index=False
)

overall.to_csv("outputs/unit_economics_overall.csv")

print("\nUnit economics analysis completed!")