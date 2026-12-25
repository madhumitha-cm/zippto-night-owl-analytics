import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest

# 1. Load data
orders = pd.read_csv("data/cleaned/orders_with_economics.csv")
assignments = pd.read_csv("data/raw/experiment_assignment.csv")
customers = pd.read_csv("data/raw/customers.csv")

groups = ["free_delivery", "control"]

print("ZIPPPTO NIGHT OWL - EXPERIMENT ANALYSIS")

# 2. Validate experiment assignments
assert assignments["customer_id"].is_unique
assert assignments["experiment_group"].isin(groups).all()

assigned = assignments.merge(
    customers, on="customer_id",
    how="left", validate="one_to_one"
)

assert assigned["city"].notna().all()

# 3. Check randomisation
counts = assigned["experiment_group"].value_counts()

chi2, p_value = stats.chisquare(counts.values)

print("\n1. RANDOMISATION CHECK")
print(counts)
print("Assignment ratio p-value:", round(p_value, 6))

city_balance = pd.crosstab(
    assigned["city"],
    assigned["experiment_group"]
)

print("\nCity balance:")
print(city_balance)

chi2, city_p, dof, expected = stats.chi2_contingency(
    city_balance
)

print("City balance p-value:", round(city_p, 6))

# Check signup date balance
assigned["signup_date"] = pd.to_datetime(
    assigned["signup_date"]
)

assigned["customer_age_days"] = (
    pd.Timestamp("2026-09-28") - assigned["signup_date"]
).dt.days

print("\nAverage customer age by group:")
print(
    assigned.groupby("experiment_group")
    ["customer_age_days"].mean().round(2)
)

# 4. Select night orders since launch
night = orders[
    (orders["since_launch"] == True)
    & (orders["hour_band"] == "Night")
].copy()

night = night.merge(
    assignments[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

# 5. Calculate customer-level metrics
customer_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    total_gmv=("gmv", "sum"),
    total_margin=("contribution_margin", "sum")
).reset_index()

# Include users who placed zero orders
users = assigned.merge(
    customer_metrics,
    on="customer_id",
    how="left"
)

columns = ["night_orders", "total_gmv", "total_margin"]

users[columns] = users[columns].fillna(0)

users["converted"] = (
    users["night_orders"] > 0
).astype(int)

# 6. Calculate experiment summary
summary = users.groupby("experiment_group").agg(
    assigned_users=("customer_id", "count"),
    converted_users=("converted", "sum"),
    total_orders=("night_orders", "sum"),
    total_gmv=("total_gmv", "sum"),
    total_margin=("total_margin", "sum")
)

summary["conversion_rate"] = (
    100 * summary["converted_users"]
    / summary["assigned_users"]
)

summary["orders_per_user"] = (
    summary["total_orders"]
    / summary["assigned_users"]
)

summary["aov"] = (
    summary["total_gmv"]
    / summary["total_orders"]
)

summary["margin_per_order"] = (
    summary["total_margin"]
    / summary["total_orders"]
)

summary["margin_per_user"] = (
    summary["total_margin"]
    / summary["assigned_users"]
)

print("\n2. EXPERIMENT SUMMARY")
print(summary.round(4).T)

# 7. Separate treatment and control users
treatment = users[
    users["experiment_group"] == "free_delivery"
]

control = users[
    users["experiment_group"] == "control"
]

# 8. Conversion significance
successes = [
    treatment["converted"].sum(),
    control["converted"].sum()
]

sample_sizes = [len(treatment), len(control)]

z_stat, conversion_p = proportions_ztest(
    successes, sample_sizes
)

p1 = treatment["converted"].mean()
p2 = control["converted"].mean()

difference = p1 - p2

se = np.sqrt(
    p1 * (1 - p1) / len(treatment)
    + p2 * (1 - p2) / len(control)
)

results = [{
    "metric": "Conversion difference (percentage points)",
    "effect": difference * 100,
    "p_value": conversion_p,
    "ci_lower": (difference - 1.96 * se) * 100,
    "ci_upper": (difference + 1.96 * se) * 100
}]

# 9. Frequency and margin significance
def compare_means(metric, label):

    a = treatment[metric]
    b = control[metric]

    test = stats.ttest_ind(a, b, equal_var=False)

    effect = a.mean() - b.mean()

    v1 = a.var(ddof=1) / len(a)
    v2 = b.var(ddof=1) / len(b)

    se = np.sqrt(v1 + v2)

    df = (v1 + v2) ** 2 / (
        v1 ** 2 / (len(a) - 1)
        + v2 ** 2 / (len(b) - 1)
    )

    critical = stats.t.ppf(0.975, df)

    results.append({
        "metric": label,
        "effect": effect,
        "p_value": test.pvalue,
        "ci_lower": effect - critical * se,
        "ci_upper": effect + critical * se
    })


compare_means(
    "night_orders",
    "Night orders per assigned user"
)

compare_means(
    "total_margin",
    "Margin per assigned user"
)

# 10. Bootstrap AOV comparison
rng = np.random.default_rng(42)

a = treatment[
    ["total_gmv", "night_orders"]
].to_numpy()

b = control[
    ["total_gmv", "night_orders"]
].to_numpy()

bootstrap = []

for i in range(2000):

    sample_a = a[
        rng.integers(0, len(a), len(a))
    ]

    sample_b = b[
        rng.integers(0, len(b), len(b))
    ]

    aov_a = sample_a[:, 0].sum() / sample_a[:, 1].sum()
    aov_b = sample_b[:, 0].sum() / sample_b[:, 1].sum()

    bootstrap.append(aov_a - aov_b)

observed = (
    a[:, 0].sum() / a[:, 1].sum()
    - b[:, 0].sum() / b[:, 1].sum()
)

lower, upper = np.percentile(
    bootstrap, [2.5, 97.5]
)

# Approximate p-value using centered bootstrap
centered = np.array(bootstrap) - observed

aov_p = (
    1 + np.sum(np.abs(centered) >= abs(observed))
) / (len(bootstrap) + 1)

results.append({
    "metric": "Average order value",
    "effect": observed,
    "p_value": aov_p,
    "ci_lower": lower,
    "ci_upper": upper
})

significance = pd.DataFrame(results)

significance["significant"] = (
    significance["p_value"] < 0.05
)

print("\n3. STATISTICAL SIGNIFICANCE")
print(significance.round(6).to_string(index=False))

# 11. Calculate percentage lift
metrics = [
    "conversion_rate",
    "orders_per_user",
    "aov"
]

print("\n4. EXPERIMENT LIFT")

for metric in metrics:

    free = summary.loc["free_delivery", metric]
    regular = summary.loc["control", metric]

    lift = 100 * (free / regular - 1)

    print(metric, "lift:", round(lift, 2), "%")

# 12. Weekly novelty analysis
weekly = night.groupby(
    ["week", "experiment_group"]
).size().unstack(fill_value=0)

weekly = weekly.reindex(
    index=range(9, 17),
    columns=groups,
    fill_value=0
)

weekly["free_orders_per_user"] = (
    weekly["free_delivery"] / len(treatment)
)

weekly["control_orders_per_user"] = (
    weekly["control"] / len(control)
)

weekly["lift_percentage"] = (
    weekly["free_orders_per_user"]
    / weekly["control_orders_per_user"] - 1
) * 100

print("\n5. WEEKLY NOVELTY ANALYSIS")
print(weekly.round(4))

early_lift = weekly.loc[9:10, "lift_percentage"].mean()
late_lift = weekly.loc[15:16, "lift_percentage"].mean()

print("\nAverage lift in first two weeks:",
      round(early_lift, 2), "%")

print("Average lift in last two weeks:",
      round(late_lift, 2), "%")

# 13. Save all results
summary.to_csv("outputs/experiment_summary.csv")

significance.to_csv(
    "outputs/experiment_significance.csv",
    index=False
)

weekly.to_csv("outputs/experiment_weekly.csv")

city_balance.to_csv(
    "outputs/experiment_randomisation.csv"
)

users.to_csv(
    "data/cleaned/experiment_users.csv",
    index=False
)

print("\nExperiment analysis completed successfully!")