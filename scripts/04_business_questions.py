import duckdb
import pandas as pd

# Create database connection
con = duckdb.connect()

# Load cleaned orders
con.execute("""
    CREATE TABLE orders AS
    SELECT * FROM read_csv_auto(
        'data/cleaned/orders_with_economics.csv'
    )
""")

# Load raw orders
con.execute("""
    CREATE TABLE raw_orders AS
    SELECT * FROM read_csv_auto(
        'data/raw/orders.csv',
        all_varchar = true
    )
""")

# Load unit economics results
con.execute("""
    CREATE TABLE economics AS
    SELECT * FROM read_csv_auto(
        'outputs/unit_economics_by_city.csv'
    )
""")

# Load experiment assignments
con.execute("""
    CREATE TABLE assignments AS
    SELECT * FROM read_csv_auto(
        'data/raw/experiment_assignment.csv'
    )
""")

# Read all SQL queries
with open("sql/business_questions.sql") as file:
    sql = file.read()

queries = sql.split(";")

answers = []
question_number = 1

# Execute each query
for query in queries:
    if not query.strip():
        continue

    result = con.execute(query).df()

    print("\n" + "=" * 60)
    print("QUESTION", question_number)
    print("=" * 60)
    print(result.to_string(index=False))

    answers.append({
        "question": "Q" + str(question_number),
        "query": query.strip(),
        "answer": result.to_string(index=False)
    })

    question_number += 1

# Save answer table
pd.DataFrame(answers).to_csv(
    "outputs/business_answers.csv",
    index=False
)

con.close()

print("\nAll 12 business questions completed!")
print("Answer table saved successfully!")