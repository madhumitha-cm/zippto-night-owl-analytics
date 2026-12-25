import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")
stores = pd.read_csv("data/raw/stores.csv")

audit = []

def record(issue, count):
    audit.append({"issue": issue, "rows_affected": int(count)})
    print(issue, ":", count)


# 1. Raw data counts
record("Total raw rows", len(orders))
record("Raw test rows", orders["is_test"].sum())
record("Raw UTC rows", orders["created_at"].str.endswith("Z").sum())


# 2. Remove exact duplicates
record("Exact duplicates", orders.duplicated().sum())
orders = orders.drop_duplicates().copy()


# 3. Standardise city names
city_mapping = {
    "bengaluru": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "hyderabad": "Hyderabad",
    "Hyd": "Hyderabad",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram"
}

record("City spelling corrections",
       orders["city"].isin(city_mapping).sum())

orders["city"] = orders["city"].replace(city_mapping)

# Validate city against store information
store_city = stores.set_index("store_id")["city"]
correct_city = orders["store_id"].map(store_city)

assert correct_city.notna().all()

record("Store city mismatches",
       (orders["city"] != correct_city).sum())

orders["city"] = correct_city


# 4. Convert UTC timestamps to IST
utc = orders["created_at"].str.endswith("Z")

record("UTC rows converted", utc.sum())

orders.loc[utc, "created_at"] = (
    pd.to_datetime(orders.loc[utc, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.strftime("%Y-%m-%d %H:%M:%S")
)

orders["created_at"] = pd.to_datetime(orders["created_at"])


# 5. Remove remaining duplicate order IDs
record("Additional duplicate orders",
       orders.duplicated(subset="order_id").sum())

# Verify duplicates agree after normalisation
check = orders.drop(columns=["source_system"])
assert not check.drop_duplicates()["order_id"].duplicated().any()

orders = orders.drop_duplicates(subset="order_id").copy()


# 6. Remove test orders
record("Test orders removed", orders["is_test"].sum())

orders = orders[~orders["is_test"]].copy()


# 7. Handle missing promo codes
record("Missing promo codes",
       orders["promo_code"].isna().sum())

orders["promo_code"] = orders["promo_code"].fillna("NO_PROMO")


# 8. Separate refunds and delivered orders
refunds = orders[orders["status"] == "REFUNDED"].copy()

record("Refund rows", len(refunds))

record("Cancelled orders",
       (orders["status"] == "CANCELLED").sum())

delivered = orders[orders["status"] == "DELIVERED"].copy()


# 9. Link refunds to original orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

refunds["refund_amount"] = -refunds["gmv"]

refund_total = refunds.groupby(
    "original_order_id"
)["refund_amount"].sum()

delivered["refund_amount"] = (
    delivered["order_id"].map(refund_total).fillna(0)
)

delivered["net_gmv"] = (
    delivered["gmv"] - delivered["refund_amount"]
)


# 10. Create analytical columns
delivered["hour"] = delivered["created_at"].dt.hour

delivered["hour_band"] = "Day"

delivered.loc[
    delivered["hour"] < 4, "hour_band"
] = "Night"

delivered["since_launch"] = (
    delivered["created_at"] >= pd.Timestamp("2026-09-28")
)

delivered["on_time"] = (
    delivered["delivered_minutes"] <= delivered["promised_minutes"]
)

delivered["date"] = delivered["created_at"].dt.date

delivered["week"] = (
    (delivered["created_at"].dt.normalize()
     - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
)


# 11. Validate cleaned data
assert delivered["order_id"].is_unique
assert not delivered["is_test"].any()
assert delivered["city"].nunique() == 4
assert delivered["delivered_minutes"].notna().all()
assert refunds["original_order_id"].isin(delivered["order_id"]).all()

record("Final delivered orders", len(delivered))
record("Remaining duplicate orders",
       delivered["order_id"].duplicated().sum())
record("Remaining test orders", delivered["is_test"].sum())


# 12. Save cleaned data and audit report
delivered.to_csv(
    "data/cleaned/orders_cleaned.csv", index=False
)

refunds.to_csv(
    "data/cleaned/refunds_cleaned.csv", index=False
)

pd.DataFrame(audit).to_csv(
    "outputs/data_quality_report.csv", index=False
)

print("\nData cleaning completed successfully!")
print("Cleaned files and audit report saved.")