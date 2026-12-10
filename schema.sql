-- Eğer tablolar daha önce oluşturulduysa sil (temiz başlangıç)
DROP TABLE IF EXISTS predictions;
DROP TABLE IF EXISTS customers;

-- 1) Müşteri verisi tablosu
CREATE TABLE customers (
    customer_id        VARCHAR(20) PRIMARY KEY,
    gender             VARCHAR(10),
    senior_citizen     SMALLINT,
    partner            VARCHAR(5),
    dependents         VARCHAR(5),
    tenure             INTEGER,
    phone_service      VARCHAR(5),
    multiple_lines     VARCHAR(30),
    internet_service   VARCHAR(30),
    online_security    VARCHAR(30),
    online_backup      VARCHAR(30),
    device_protection  VARCHAR(30),
    tech_support       VARCHAR(30),
    streaming_tv       VARCHAR(30),
    streaming_movies   VARCHAR(30),
    contract           VARCHAR(30),
    paperless_billing  VARCHAR(5),
    payment_method     VARCHAR(50),
    monthly_charges    NUMERIC(10,2),
    total_charges      NUMERIC(10,2),
    churn              VARCHAR(5)
);

-- 2) Model tahminleri tablosu
CREATE TABLE predictions (
    id                 SERIAL PRIMARY KEY,
    customer_id        VARCHAR(20) REFERENCES customers(customer_id),
    model_name         VARCHAR(50),
    churn_probability  NUMERIC(5,4),
    predicted_churn    BOOLEAN,
    predicted_at       TIMESTAMP DEFAULT NOW()
);

-- Tahminleri müşteriye göre hızlı bulmak için index
CREATE INDEX idx_predictions_customer ON predictions(customer_id);