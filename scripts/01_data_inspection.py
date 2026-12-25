import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

print("ZIPPPTO NIGHT OWL - DATA INSPECTION")

print("\n1. Dataset size:")
print("Total rows:", len(orders))
print("Total columns:", len(orders.columns))

print("\n2. Column names:")
print(orders.columns.tolist())

print("\n3. First five rows:")
print(orders.head())

print("\n4. Missing values:")
print(orders.isnull().sum())

print("\n5. Data types:")
print(orders.dtypes)

print("\n6. Exact duplicate rows:")
print(orders.duplicated().sum())

print("\n7. Order statuses:")
print(orders["status"].value_counts())

print("\n8. City spellings:")
print(orders["city"].value_counts())

print("\n9. Timestamp source systems:")
print(orders["source_system"].value_counts())

print("\n10. Test orders:")
print(orders["is_test"].value_counts())