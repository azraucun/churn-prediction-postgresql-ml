# Müşteri verisini PostgreSQL'den çekmek, bir makine öğrenmesi
# modeli eğitmek ve modelin ne kadar başarılı olduğunu ölçmek.
# "Hangi müşteri şirketten ayrılacak?" sorusunu tahmin ediyoruz.


import os
import pandas as pd

# create_engine: Python ile PostgreSQL arasında bağlantı kurar.
from sqlalchemy import create_engine, text
# train_test_split: Veriyi "eğitim" ve "test" diye ikiye böler.
from sklearn.model_selection import train_test_split

# StandardScaler: Sayısal sütunları aynı ölçeğe getirir (normalizasyon).
from sklearn.preprocessing import StandardScaler

# Kullanacağımız iki makine öğrenmesi modeli:
from sklearn.linear_model import LogisticRegression      # Model 1
from sklearn.ensemble import RandomForestClassifier      # Model 2

# Modelin başarısını ölçen metrikler (puanlar):
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score


# Adresin anlamı:
#   postgresql -> veritabanı türü
#   psycopg2   -> Python ile PostgreSQL arasındaki "tercüman" (sürücü)
#   localhost  -> veritabanı bu bilgisayarda çalışıyor
#   churn_db   -> bizim oluşturduğumuz veritabanının adı
# Bağlantı adresi: Docker içinde DATABASE_URL ortam değişkeninden gelir,
# yoksa (Docker olmadan) yerel PostgreSQL kullanılır.
engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg2://localhost/churn_db"))


# 1) VERİYİ VERİTABANINDAN ÇEK
#    Proje kuralı: Veri CSV'den DEĞİL, doğrudan veritabanından gelmeli!

query = "SELECT * FROM customers WHERE total_charges IS NOT NULL;"

# read_sql: Sorguyu veritabanında çalıştırır, sonucu bir pandas tablosuna
# (DataFrame) koyar. "df" = DataFrame'in kısaltması, yaygın bir isimdir.
df = pd.read_sql(query, engine)

# len(df) -> tablodaki satır sayısı. 7032 görmeyi bekliyoruz (7043 - 11).
print("Rows loaded from the database:", len(df))


# 2) ÖN İŞLEME (Preprocessing)
#    Veriyi modelin anlayabileceği hale getiriyoruz.

# Model ve pandas bunu tam anlayamaz, bu yüzden "float"a (ondalıklı sayı)
# çeviriyoruz. Bu üç sütun müşteri başına sayısal bilgi tutuyor:
#   tenure          -> müşteri kaç aydır abone
#   monthly_charges -> aylık ücret
#   total_charges   -> şimdiye kadar ödediği toplam ücret
numeric_cols = ["tenure", "monthly_charges", "total_charges"]
df[numeric_cols] = df[numeric_cols].astype(float)

# y = modelin TAHMİN ETMEYİ ÖĞRENECEĞİ cevap.
# df["churn"] == "Yes"  -> her satır için True/False üretir
# .astype(int)          -> True'yu 1'e, False'u 0'a çevirir
# Sonuç: Ayrılan müşteri = 1, Kalan müşteri = 0
y = (df["churn"] == "Yes").astype(int)

# Model ID'yi kullanmayacak, ama tahminleri sonra veritabanına yazarken
# "bu tahmin hangi müşterinin?" bilgisine ihtiyacımız olacak.
customer_ids = df["customer_id"]

# X = modelin BAKACAĞI bilgiler (sözleşme tipi, ücret, süre vb.)
# drop(columns=[...]) -> belirtilen sütunları çıkarır:
#   customer_id -> rastgele bir kod, modele hiçbir şey öğretmez
#   churn       -> cevabın kendisi! Bırakırsak model "kopya çeker"
X = df.drop(columns=["customer_id", "churn"])

# Modeller sadece SAYI anlar
# ÖRNEK: contract sütunu 3 değer alıyor:
#   Month-to-month / One year / Two year
# get_dummies şu sütunları oluşturur:
#   contract_One year  -> 1 yıllıksa 1, değilse 0
#   contract_Two year  -> 2 yıllıksa 1, değilse 0
# drop_first=True -> İlk seçeneğin (Month-to-month) sütununu atar.
#   Çünkü iki sütun da 0 ise zaten "Month-to-month" olduğu anlaşılır.
#   Gereksiz tekrar olmasın diye.
X = pd.get_dummies(X, drop_first=True)

# X.shape -> (satır sayısı, sütun sayısı). [1] ile sütun sayısını alıyoruz.
print("Number of features:", X.shape[1])


# train_test_split'e X, y ve customer_ids'i veriyoruz; üçünü de aynı
# şekilde böler (satırlar birbirinden kopmaz). Geriye 6 parça döner:
#   X_train, X_test   -> özelliklerin eğitim ve test kısmı
#   y_train, y_test   -> cevapların eğitim ve test kısmı
#   id_train, id_test -> müşteri ID'lerinin eğitim ve test kısmı
#
# Parametreler:
#   test_size=0.2    -> verinin %20'si test için ayrılsın
#   random_state=42  -> bölme her çalıştırmada AYNI olsun (tekrarlanabilirlik).
#                       42 sayısı özel değil, sadece sabit bir sayı.
#   stratify=y       -> eğitim ve test kümelerinde ayrılan müşteri oranı
#                       aynı kalsın (ikisinde de ~%26.5)
X_train, X_test, y_train, y_test, id_train, id_test = train_test_split(
    X, y, customer_ids, test_size=0.2, random_state=42, stratify=y
)

# .copy() -> Bu tabloların bağımsız birer kopyasını oluşturur.
# Bir sonraki adımda içlerini değiştireceğiz; pandas'ın uyarı vermemesi için.
X_train = X_train.copy()
X_test = X_test.copy()


# NORMALİZASYON (Ölçeklendirme)
#    tenure 0-72 arası, total_charges 0-8000 arası değişiyor.
#    Ölçekler çok farklı olunca bazı modeller büyük sayılara gereğinden
#    fazla önem verir. StandardScaler her sütunu ortalaması 0,
#    standart sapması 1 olacak şekilde dönüştürür -> hepsi aynı ölçekte.
scaler = StandardScaler()

# fit_transform = önce ÖĞREN (fit), sonra DÖNÜŞTÜR (transform).
# Ortalama ve standart sapmayı SADECE eğitim verisinden öğreniyor.
X_train[numeric_cols] = scaler.fit_transform(X_train[numeric_cols])

# Test verisinde SADECE transform var, fit YOK!
# Eğitimden öğrenilen ortalama/sapma ile test verisi dönüştürülür.
# NEDEN? Test verisi "gelecekteki bilinmeyen veri"yi temsil eder.
# Ondan bir şey öğrenirsek bilgi sızar -> buna DATA LEAKAGE denir.
X_test[numeric_cols] = scaler.transform(X_test[numeric_cols])


# =====================================================================
# 5) MODELLERİ EĞİT VE TEST ET
# =====================================================================

# İki modeli bir sözlükte (dictionary) tutuyoruz: { "isim": model }
# Böylece aynı kodu iki model için döngüyle tekrar yazmadan çalıştırırız.
models = {
    # Logistic Regression: Her özelliğe bir ağırlık verir ve
    # "ayrılma olasılığı" hesaplar. Basit, hızlı, yorumlaması kolay.
    # max_iter=1000 -> öğrenmek için en fazla 1000 deneme yapsın.
    "Logistic Regression": LogisticRegression(max_iter=1000),

    # Random Forest: 200 tane karar ağacı kurar (n_estimators=200).
    # Her ağaç "sözleşme aylık mı? -> süre 6 aydan az mı? -> ..." gibi
    # sorular sorar. Sonunda ağaçlar OY VERİR, çoğunluk kazanır.
    "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
}

# for döngüsü: sözlükteki her model için aşağıdaki adımları tekrarla.
#   name  -> modelin adı ("Logistic Regression" vb.)
#   model -> modelin kendisi
for name, model in models.items():

    # fit = EĞİT. Model, eğitim verisindeki özellikler (X_train) ile
    # cevaplar (y_train) arasındaki ilişkiyi öğrenir.
    model.fit(X_train, y_train)

    # predict = TAHMİN ET. Model, hiç görmediği test verisi için
    # her müşteriye 1 (ayrılır) veya 0 (kalır) der.
    y_pred = model.predict(X_test)

    # Tahminleri (y_pred) gerçek cevaplarla (y_test) karşılaştırıp puanla.
    # round(..., 3) -> virgülden sonra 3 basamağa yuvarla.
    print("\n=====", name, "=====")
    print("Accuracy :", round(accuracy_score(y_test, y_pred), 3))   # Genel doğruluk
    print("Precision:", round(precision_score(y_test, y_pred), 3))  # "Ayrılacak" dediklerinin kaçı doğru?
    print("Recall   :", round(recall_score(y_test, y_pred), 3))     # Gerçekten ayrılanların kaçını yakaladı?
    print("F1-score :", round(f1_score(y_test, y_pred), 3))         # Precision ve Recall'un dengesi
    
# TAHMİNLERİ VERİTABANINA GERİ YAZ
#     (Logistic Regression)  TÜM
#    müşterilere bakıp her biri için "ayrılma ihtimali" söylüyor.

#  en iyi  modeli seçiyoruz
best_model = models["Logistic Regression"]

# Tüm müşterilerin kartlarını (X) alıp eğitimdeki gibi ölçeklendiriyoruz.
# (Model, kartları hep aynı biçimde görmeye alışkın.)
X_all = X.copy()
X_all[numeric_cols] = scaler.transform(X_all[numeric_cols])

# predict_proba -> her müşteri için "ayrılma ihtimali" (0 ile 1 arası).
# Örnek: 0.83 = %83 ihtimalle ayrılacak.
probabilities = best_model.predict_proba(X_all)[:, 1]

# Veritabanına yazacağımız tablo
# Sütun adları, predictions tablosundaki adlarla AYNI olmalı.
results = pd.DataFrame({
    "customer_id": customer_ids,                  # hangi müşteri
    "model_name": "Logistic Regression",          # hangi model tahmin etti
    "churn_probability": probabilities.round(4),  # ayrılma ihtimali
    "predicted_churn": probabilities >= 0.5,      # %50 üstü -> "ayrılacak" (True)
})

# Kodu her çalıştırdığımızda tahminler üst üste binmesin diye
# önce eski tahminleri siliyoruz.
with engine.begin() as conn:
    conn.execute(text("DELETE FROM predictions;"))

# Yeni tahminleri predictions tablosuna yaz
results.to_sql("predictions", engine, if_exists="append", index=False)
print("\nPredictions written to the database ✅ Rows:", len(results))