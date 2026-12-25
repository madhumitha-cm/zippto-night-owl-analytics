
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt

# Load data
orders = pd.read_csv(
    "data/cleaned/orders_with_economics.csv"
)

night = orders[
    (orders["since_launch"] == True)
    & (orders["hour_band"] == "Night")
].copy()

print("ZIPPTO NIGHT OWL - FOUR WEEK FORECAST")

# 1. Historical weekly performance
weekly = night.groupby("week").agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_margin=("contribution_margin", "sum"),
    store_cost=("night_store_cost", "sum")
).reset_index()

weekly["aov"] = (
    weekly["total_gmv"] / weekly["total_orders"]
)

weekly["margin_per_order"] = (
    weekly["total_margin"] / weekly["total_orders"]
)

print("\n1. HISTORICAL WEEKLY PERFORMANCE")
print(weekly.round(2).to_string(index=False))

# 2. Compare forecasting models
actual = []
baseline_predictions = []
trend_predictions = []

# Rolling validation using only earlier weeks
for i in range(4, len(weekly)):

    train = weekly.iloc[:i]
    test = weekly.iloc[i]

    baseline = train["total_orders"].tail(3).mean()

    model = LinearRegression()

    model.fit(
        train[["week"]],
        train["total_orders"]
    )

    trend = model.predict(
        pd.DataFrame({"week": [test["week"]]})
    )[0]

    actual.append(test["total_orders"])
    baseline_predictions.append(baseline)
    trend_predictions.append(trend)

actual = np.array(actual)

baseline_mae = np.mean(
    np.abs(actual - baseline_predictions)
)

trend_mae = np.mean(
    np.abs(actual - trend_predictions)
)

print("\n2. MODEL VALIDATION")
print("Moving average MAE:", round(baseline_mae, 2))
print("Linear trend MAE:", round(trend_mae, 2))

# 3. Forecast weeks 17 to 20
future = pd.DataFrame({
    "week": [17, 18, 19, 20]
})

if trend_mae < baseline_mae:

    model = LinearRegression()

    model.fit(
        weekly[["week"]],
        weekly["total_orders"]
    )

    predictions = model.predict(future)
    selected_model = "Linear trend"

else:

    predictions = [
        weekly["total_orders"].tail(3).mean()
    ] * 4

    selected_model = "Moving average"

future["forecast_orders"] = (
    np.maximum(predictions, 0).round().astype(int)
)

print("Selected model:", selected_model)

# 4. Estimate financial performance
recent = weekly.tail(4)

average_aov = (
    recent["total_gmv"].sum()
    / recent["total_orders"].sum()
)

variable_margin = (
    recent["total_margin"].sum()
    + recent["store_cost"].sum()
) / recent["total_orders"].sum()

weekly_fixed_cost = recent["store_cost"].mean()

future["forecast_gmv"] = (
    future["forecast_orders"] * average_aov
)

future["forecast_margin"] = (
    future["forecast_orders"] * variable_margin
    - weekly_fixed_cost
)

future["margin_per_order"] = (
    future["forecast_margin"]
    / future["forecast_orders"]
)

# 5. Break-even calculation
if variable_margin > 0:

    break_even_orders = int(
        np.ceil(weekly_fixed_cost / variable_margin)
    )

    future["break_even_orders"] = break_even_orders

    future["additional_orders_needed"] = (
        break_even_orders - future["forecast_orders"]
    ).clip(lower=0)

else:

    break_even_orders = None

print("\n3. FOUR WEEK FORECAST")
print(future.round(2).to_string(index=False))

print("\n4. BREAK-EVEN ANALYSIS")
print("Weekly fixed cost:", round(weekly_fixed_cost, 2))
print("Variable margin per order:", round(variable_margin, 2))
print("Weekly break-even orders:", break_even_orders)

print("\n5. TOTAL FORECAST")
print("Total orders:", future["forecast_orders"].sum())
print("Total GMV:", round(future["forecast_gmv"].sum(), 2))
print("Total margin:", round(future["forecast_margin"].sum(), 2))

# 6. Save results
weekly.to_csv(
    "outputs/forecast_historical.csv",
    index=False
)

future.to_csv(
    "outputs/four_week_forecast.csv",
    index=False
)

pd.DataFrame({
    "model": ["Moving average", "Linear trend"],
    "mae": [baseline_mae, trend_mae]
}).to_csv(
    "outputs/forecast_model_validation.csv",
    index=False
)

# 7. Generate forecast chart
plt.figure(figsize=(10, 5))

plt.plot(
    weekly["week"],
    weekly["total_orders"],
    marker="o",
    label="Actual orders"
)

plt.plot(
    future["week"],
    future["forecast_orders"],
    marker="o",
    linestyle="--",
    label="Forecast orders"
)

if break_even_orders is not None:
    plt.axhline(
        break_even_orders,
        linestyle=":",
        label="Break-even volume"
    )

plt.axvline(16.5, linestyle="--", alpha=0.5)

plt.title("Zippto Night Owl - Four Week Forecast")
plt.xlabel("Week")
plt.ylabel("Night Orders")
plt.legend()
plt.grid(alpha=0.2)
plt.tight_layout()

plt.savefig(
    "outputs/night_order_forecast.png",
    dpi=200
)

plt.close()

print("\nForecasting completed successfully!")
