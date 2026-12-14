# =====================================================================
#  compare_structures.py
#  AMAÇ: Aynı veriyi iki şekilde saklayıp karşılaştırmak:
#        1) İlişkisel tablo (customers)
#        2) JSON doküman (customers_json, JSONB sütunu)
#  Ölçtüklerimiz: diskteki boyut, okuma süresi, filtreleme süresi
# =====================================================================

import os
import time
import pandas as pd
from sqlalchemy import create_engine, text

# Bağlantı adresi: Docker içinde DATABASE_URL ortam değişkeninden gelir,
# yoksa (Docker olmadan) yerel PostgreSQL kullanılır.
engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://localhost/churn_db"))

# ---------- 1) AYNI VERİNİN JSON KOPYASINI OLUŞTUR ----------
# to_jsonb(c) -> her müşteri satırını bir JSON dokümana çevirir
with engine.begin() as conn:
    conn.execute(text("DROP TABLE IF EXISTS customers_json;"))
    conn.execute(text("""
        CREATE TABLE customers_json AS
        SELECT customer_id, to_jsonb(c) AS data
        FROM customers c;
    """))
print("JSON table created ✅")

# ---------- 2) DİSKTEKİ BOYUT ----------
sizes = pd.read_sql("""
    SELECT pg_size_pretty(pg_total_relation_size('customers'))      AS relational_size,
           pg_size_pretty(pg_total_relation_size('customers_json')) AS json_size;
""", engine)
print("\n===== STORAGE SIZE =====")
print(sizes.to_string(index=False))


# Kronometre: işi 10 kez yapar, ortalama süreyi milisaniye olarak verir
def measure(job):
    times = []
    for _ in range(10):
        start = time.perf_counter()
        job()
        times.append(time.perf_counter() - start)
    return round(sum(times) / len(times) * 1000, 1)


# ---------- 3) VERİYİ OKUYUP TABLOYA ÇEVİRME ----------
# Tablo: veri zaten sütunlara ayrılmış gelir
def read_table():
    pd.read_sql("SELECT * FROM customers;", engine)

# JSON: dokümanlar gelir, sonra Python'da sütunlara ayrılır (json_normalize)
def read_json():
    docs = pd.read_sql("SELECT data FROM customers_json;", engine)
    pd.json_normalize(docs["data"].tolist())

print("\n===== READ + CONVERT TO DATAFRAME (avg ms) =====")
print("Relational:", measure(read_table), "ms")
print("JSON      :", measure(read_json), "ms")


# ---------- 4) FİLTRELEME ----------
# Tabloda:  contract = '...'          (doğrudan sütun)
# JSON'da:  data->>'contract' = '...' (doküman içinden alan çıkararak)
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