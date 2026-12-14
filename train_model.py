import os
import pandas as pd
from sqlalchemy import create_engine, text
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://localhost/churn_db"))

# 1) Read the data from the database with SQL
query = "SELECT * FROM customers WHERE total_charges IS NOT NULL;"
df = pd.read_sql(query, engine)
print("Rows loaded from the database:", len(df))

# 2) Preprocessing
numeric_cols = ["tenure", "monthly_charges", "total_charges"]
df[numeric_cols] = df[numeric_cols].astype(float)

y = (df["churn"] == "Yes").astype(int)
customer_ids = df["customer_id"]
X = df.drop(columns=["customer_id", "churn"])
X = pd.get_dummies(X, drop_first=True)   # one-hot encoding
print("Number of features:", X.shape[1])

# 3) Train/test split (80% / 20%)
X_train, X_test, y_train, y_test, id_train, id_test = train_test_split(
    X, y, customer_ids, test_size=0.2, random_state=42, stratify=y
)
X_train = X_train.copy()
X_test = X_test.copy()

# 4) Scaling: fit only on training data
scaler = StandardScaler()
X_train[numeric_cols] = scaler.fit_transform(X_train[numeric_cols])
X_test[numeric_cols] = scaler.transform(X_test[numeric_cols])

# 5) Train and evaluate the models
models = {
    "Logistic Regression": LogisticRegression(max_iter=1000),
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
}

for name, model in models.items():
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    print("\n=====", name, "=====")
    print("Accuracy :", round(accuracy_score(y_test, y_pred), 3))
    print("Precision:", round(precision_score(y_test, y_pred), 3))
    print("Recall   :", round(recall_score(y_test, y_pred), 3))
    print("F1-score :", round(f1_score(y_test, y_pred), 3))

# 6) Write the predictions back to the database
best_model = models["Logistic Regression"]

X_all = X.copy()
X_all[numeric_cols] = scaler.transform(X_all[numeric_cols])
probabilities = best_model.predict_proba(X_all)[:, 1]

results = pd.DataFrame({
    "customer_id": customer_ids,
    "model_name": "Logistic Regression",
    "churn_probability": probabilities.round(4),
    "predicted_churn": probabilities >= 0.5,
})

with engine.begin() as conn:
    conn.execute(text("DELETE FROM predictions;"))

results.to_sql("predictions", engine, if_exists="append", index=False)
print("\nPredictions written to the database ✅ Rows:", len(results))
