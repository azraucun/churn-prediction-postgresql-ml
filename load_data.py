import pandas as pd
from sqlalchemy import create_engine

# 1) Veritabanına bağlan
engine = create_engine("postgresql+psycopg2://localhost/churn_db")
# 2) CSV dosyasını oku
df = pd.read_csv("data/WA_Fn-UseC_-Telco-Customer-Churn.csv")
print("Rows read from CSV:", len(df))

# 3) Sütun adlarını tablomuzdaki adlarla eşleştir
df = df.rename(columns={
    "customerID": "customer_id",
    "gender": "gender",
    "SeniorCitizen": "senior_citizen",
    "Partner": "partner",
    "Dependents": "dependents",
    "tenure": "tenure",
    "PhoneService": "phone_service",
    "MultipleLines": "multiple_lines",
    "InternetService": "internet_service",
    "OnlineSecurity": "online_security",
    "OnlineBackup": "online_backup",
    "DeviceProtection": "device_protection",
    "TechSupport": "tech_support",
    "StreamingTV": "streaming_tv",
    "StreamingMovies": "streaming_movies",
    "Contract": "contract",
    "PaperlessBilling": "paperless_billing",
    "PaymentMethod": "payment_method",
    "MonthlyCharges": "monthly_charges",
    "TotalCharges": "total_charges",
    "Churn": "churn",
})

# 4) total_charges sütununda boş metinler var -> sayıya çevir, boşlar NULL olsun
df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce")
print("Empty total_charges values:", df["total_charges"].isna().sum())

# 5) Veriyi customers tablosuna yaz
df.to_sql("customers", engine, if_exists="append", index=False)
print("Data loaded into the database ✅")