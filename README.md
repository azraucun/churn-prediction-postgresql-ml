# Customer Churn Prediction with PostgreSQL and Machine Learning

This project integrates a **PostgreSQL** database with a **machine learning model** to predict which telecom customers are likely to leave the company (churn).

The data flows in **both directions**:
- the model **reads** customer data directly from the database with SQL (no CSV files), and
- the model's predictions are **written back** to the database and shown on a dashboard.

```
Kaggle CSV ──(one-time import)──▶ PostgreSQL: customers
                                        │  SQL query
                                        ▼
                               Python: preprocessing + ML model
                                        │  predictions
                                        ▼
                                 PostgreSQL: predictions ──▶ Streamlit dashboard
```

![System architecture](diagrams/architecture.png)

## Dataset
[Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn) (Kaggle): 7,043 customers with 21 attributes such as contract type, tenure, services and monthly charges. The target column is `Churn` (Yes / No).

## Technologies
| Component | Tool |
|---|---|
| Database | PostgreSQL (Postgres.app on macOS) |
| Language | Python 3 |
| Data handling | pandas, SQLAlchemy, psycopg2 |
| Machine learning | scikit-learn (Logistic Regression, Random Forest) |
| Dashboard | Streamlit |

Exact package versions are listed in `requirements.txt`.

## Database design
- **`customers`**: one row per customer (imported once from the CSV). `customer_id` is the primary key.
- **`predictions`**: model output for each customer (`churn_probability`, `predicted_churn`, `model_name`, `predicted_at`). `customer_id` is a foreign key to `customers`, and it is indexed for fast lookups.

See `schema.sql` for the full definition.

## How to run

1. **Install PostgreSQL** (e.g. [Postgres.app](https://postgresapp.com) on macOS) and create the database:
   ```bash
   psql -c "CREATE DATABASE churn_db;"
   ```
2. **Create the tables**:
   ```bash
   psql -d churn_db -f schema.sql
   ```
3. **Set up Python**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Download the dataset** from Kaggle and place `WA_Fn-UseC_-Telco-Customer-Churn.csv` in a `data/` folder.
5. **Import the data** (run once):
   ```bash
   python load_data.py
   ```
6. **Train the models and write predictions back to the database**:
   ```bash
   python train_model.py
   ```
7. **Open the dashboard**:
   ```bash
   streamlit run app.py
   ```
8. *(Optional)* **Compare relational vs. JSONB storage**:
   ```bash
   python compare_structures.py
   ```

## Results
Test set: 20% of the data (stratified), never seen during training.

| Model | Accuracy | Precision | Recall | F1-score |
|---|---|---|---|---|
| **Logistic Regression** | **0.802** | **0.645** | **0.572** | **0.606** |
| Random Forest | 0.778 | 0.600 | 0.489 | 0.539 |

Logistic Regression performed better on all metrics, so it is used to generate the stored predictions. Customers with month-to-month contracts and short tenure have the highest predicted churn risk.

## Relational table vs. JSON documents
The same data was also stored as JSONB documents in PostgreSQL:

| Measurement | Relational | JSONB |
|---|---|---|
| Storage size | 1,552 kB | 4,616 kB |
| Read + convert to DataFrame | 26.3 ms | 78.0 ms |
| Filter query (`contract = 'Month-to-month'`) | 2.0 ms | 1.4 ms |

The JSONB version is about 3× larger, because every document repeats its field names. It is also about 3× slower to turn into a model-ready table. Filtering took 1–2 ms in both cases, which is negligible at this data size. Model accuracy does not change, because the model receives the same data in both cases.

## Project structure
```
schema.sql              # database tables
load_data.py            # one-time CSV import into PostgreSQL
train_model.py          # read from DB → preprocess → train/test → write predictions to DB
app.py                  # Streamlit dashboard
compare_structures.py   # relational vs. JSONB experiment
requirements.txt
diagrams/               # architecture diagram (PNG, SVG, Graphviz source)
```
