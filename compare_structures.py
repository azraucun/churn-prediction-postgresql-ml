import os
import time
import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://localhost/churn_db"))

# 1) Store the same data as JSONB documents
with engine.begin() as conn:
    conn.execute(text("DROP TABLE IF EXISTS customers_json;"))
    conn.execute(text("""
        CREATE TABLE customers_json AS
        SELECT customer_id, to_jsonb(c) AS data
        FROM customers c;
    """))
print("JSON table created ✅")

# 2) Storage size
sizes = pd.read_sql("""
    SELECT pg_size_pretty(pg_total_relation_size('customers'))      AS relational_size,
           pg_size_pretty(pg_total_relation_size('customers_json')) AS json_size;
""", engine)
print("\n===== STORAGE SIZE =====")
print(sizes.to_string(index=False))


def measure(job):
    """Run a job 10 times and return the average time in ms."""
    times = []
    for _ in range(10):
        start = time.perf_counter()
        job()
        times.append(time.perf_counter() - start)
    return round(sum(times) / len(times) * 1000, 1)


# 3) Read the data into a DataFrame
def read_table():
    pd.read_sql("SELECT * FROM customers;", engine)

def read_json():
    docs = pd.read_sql("SELECT data FROM customers_json;", engine)
    pd.json_normalize(docs["data"].tolist())

print("\n===== READ + CONVERT TO DATAFRAME (avg ms) =====")
print("Relational:", measure(read_table), "ms")
print("JSON      :", measure(read_json), "ms")


# 4) Filter query
def filter_table():
    with engine.connect() as conn:
        conn.execute(text(
            "SELECT COUNT(*) FROM customers WHERE contract = 'Month-to-month';"))

def filter_json():
    with engine.connect() as conn:
        conn.execute(text(
            "SELECT COUNT(*) FROM customers_json WHERE data->>'contract' = 'Month-to-month';"))

print("\n===== FILTER QUERY (avg ms) =====")
print("Relational:", measure(filter_table), "ms")
print("JSON      :", measure(filter_json), "ms")
