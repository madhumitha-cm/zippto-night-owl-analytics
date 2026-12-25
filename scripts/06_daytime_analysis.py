
import pandas as pd
from scipy import stats

# Load data
orders = pd.read_csv(
    "data/cleaned/orders_with_economics.csv"
)

assignments = pd.read_csv(
    "data/raw/experiment_assignment.csv"
)

orders = orders.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

print("ZIPPTO NIGHT OWL - DAYTIME BEHAVIOUR ANALYSIS")

# Define periods
orders["period"] = orders["since_launch"].map({
    False: "Before Launch",
    True: "After Launch"
})

day = orders[orders["hour_band"] == "Day"].copy()

# 1. Before and after launch
summary = day.groupby("period").agg(
    total_orders=("order_id", "count"),
    unique_customers=("customer_id", "nunique"),
    total_gmv=("gmv", "sum"),
    net_gmv=("net_gmv", "sum"),
    average_order_value=("gmv", "mean")
)

print("\n1. DAYTIME BEFORE VS AFTER LAUNCH")
print(summary.round(2).to_string())

# 2. Customer-level daytime behaviour
customer_day = day.groupby(
    ["customer_id", "period"]
).size().unstack(fill_value=0)

customer_day = customer_day.reindex(
    columns=["Before Launch", "After Launch"],
    fill_value=0
).reset_index()

users = assignments.merge(
    customer_day,
    on="customer_id",
    how="left"
)

cols = ["Before Launch", "After Launch"]
users[cols] = users[cols].fillna(0)

users["change"] = (
    users["After Launch"] - users["Before Launch"]
)

group_summary = users.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    before_orders=("Before Launch", "sum"),
    after_orders=("After Launch", "sum"),
    before_per_user=("Before Launch", "mean"),
    after_per_user=("After Launch", "mean"),
    change_per_user=("change", "mean")
)

group_summary["percentage_change"] = (
    100 * (
        group_summary["after_per_user"]
        / group_summary["before_per_user"] - 1
    )
)

print("\n2. DAYTIME BEHAVIOUR BY EXPERIMENT GROUP")
print(group_summary.round(4).to_string())

# 3. Difference-in-differences
treatment = users[
    users["experiment_group"] == "free_delivery"
]["change"]

control = users[
    users["experiment_group"] == "control"
]["change"]

did = treatment.mean() - control.mean()

test = stats.ttest_ind(
    treatment,
    control,
    equal_var=False
)

print("\n3. DIFFERENCE-IN-DIFFERENCES")
print("Treatment effect:", round(did, 6))
print("P-value:", test.pvalue)

if test.pvalue < 0.05 and did < 0:
    print("Evidence of reduced daytime demand.")
elif test.pvalue < 0.05 and did > 0:
    print("Evidence of increased daytime demand.")
else:
    print("No significant daytime demand effect detected.")

# 4. Total order frequency
post = orders[orders["since_launch"] == True]

frequency = post.groupby(
    ["customer_id", "hour_band"]
).size().unstack(fill_value=0)

frequency = frequency.reindex(
    columns=["Day", "Night"],
    fill_value=0
).reset_index()

all_users = assignments.merge(
    frequency,
    on="customer_id",
    how="left"
)

all_users[["Day", "Night"]] = (
    all_users[["Day", "Night"]].fillna(0)
)

all_users["Total"] = (
    all_users["Day"] + all_users["Night"]
)

total_frequency = all_users.groupby(
    "experiment_group"
)[["Day", "Night", "Total"]].mean()

print("\n4. TOTAL ORDERS PER ASSIGNED USER")
print(total_frequency.round(4))

# 5. Weekly daytime trends
weekly = day.groupby(
    ["week", "experiment_group"]
).agg(
    total_orders=("order_id", "count"),
    total_gmv=("gmv", "sum")
).reset_index()

group_sizes = assignments[
    "experiment_group"
].value_counts()

weekly["assigned_users"] = (
    weekly["experiment_group"].map(group_sizes)
)

weekly["orders_per_user"] = (
    weekly["total_orders"] / weekly["assigned_users"]
)

print("\n5. WEEKLY DAYTIME TRENDS")
print(weekly.round(4).to_string(index=False))

# 6. Save results
summary.to_csv("outputs/daytime_before_after.csv")

group_summary.to_csv(
    "outputs/daytime_experiment.csv"
)

total_frequency.to_csv(
    "outputs/total_order_frequency.csv"
)

weekly.to_csv(
    "outputs/daytime_weekly.csv",
    index=False
)

pd.DataFrame([{
    "treatment_effect": did,
    "p_value": test.pvalue,
    "significant": test.pvalue < 0.05
}]).to_csv(
    "outputs/daytime_significance.csv",
    index=False
)

print("\nDaytime behaviour analysis completed successfully!")
