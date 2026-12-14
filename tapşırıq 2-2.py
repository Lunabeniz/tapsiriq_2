import pandas as pd
import unicodedata
import re

SID = "2026201240"
log = []

def q(addim, evvel, sonra, tesir, sebebeb):
    log.append({"addım": addim, "əvvəl_sətir": evvel, "sonra_sətir": sonra,
                "təsir_edən_sətir": tesir, "səbəb": sebebeb})

orders = pd.read_csv(f"orders_{SID}.csv", dtype={"amount": str})
cust = pd.read_json(f"customers_{SID}.jsonl", lines=True)

print("Başlanğıc:", orders.shape, cust.shape)

# 1) Tam dublikat sifariş sətirləri (unikallıq)
n = len(orders)
orders = orders.drop_duplicates()
q("Dublikat sifariş sətirləri silindi", n, len(orders), n - len(orders),
  "Tam eyni sətirlər — unikallıq problemi, hər sifariş 1 dəfə sayılmalıdır")

# 2) Müştəri cədvəlində customer_id təkrarı (unikallıq)
n = len(cust)
cust = cust.drop_duplicates(subset="customer_id")
q("Dublikat müştərilər silindi", n, len(cust), n - len(cust),
  "Eyni customer_id iki dəfə — birləşdirmədə m:1 validate səhvi verərdi")

# 3) amount == "N/A" sətirləri (tamlıq)
mask = orders["amount"].eq("N/A")
n = len(orders)
orders = orders[~mask].copy()
q("'N/A' məbləğli sətirlər silindi", n, len(orders), int(mask.sum()),
  "Məbləğsiz sifariş gəlir hesablamasına daxil edilə bilməz; doldurmaq medianla nəticəni saxtalaşdırardı")

# 4) Mənfi məbləğlər (dəqiqlik)
mask = pd.to_numeric(orders["amount"]) < 0
n = len(orders)
orders = orders[~mask].copy()
q("Mənfi məbləğli sətirlər silindi", n, len(orders), int(mask.sum()),
  "Mənfi məbləğ ləğv/qaytarma səhvini göstərir; 'completed' gəlirdə mənasızdır")

# 5) Aşırılmış outlier-lər: məbləğin ~500 dəfə böyüdülməsi (dəqiqlik)
orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
mask = orders["amount"] > 1000     # legitim paylar ~e^3.5±0.8 səviyyəsindədir, maks ~360
n = len(orders)
orders = orders[~mask].copy()
q("Outlier məbləğlər (×500) silindi", n, len(orders), int(mask.sum()),
  "Lognormal paylaşımın ən yüksək qiyməti ~360; >1000 yalnız ×500 xətası ilə alınır")

# 6) Status normalizasiyası (ardıcıllıq)
n = len(orders)
old = orders["status"].copy()
orders["status"] = orders["status"].str.lower()
q("Status kiçik hərflərə salındı", n, len(orders), int((old != orders["status"]).sum()),
  "'completed' və 'Completed' eyni kateqoriyanın iki yazılışıdır")

# 7) Şəhər normalizasiyası: NFC + trim + lüğət (düzgünlük/ardıcıllıq)
CITY = {"baku": "Bakı", "baki": "Bakı", "gence": "Gəncə", "ganja": "Gəncə",
        "sumgait": "Sumqayıt", "lankaran": "Lənkəran"}
def norm_city(s):
    s = unicodedata.normalize("NFC", str(s)).strip().lower()
    return CITY.get(s, s)
n = len(cust)
old = cust["city"].copy()
cust["city"] = cust["city"].map(norm_city)
q("Şəhər adları normalizə olundu", n, len(cust), int((old != cust["city"]).sum()),
  "'Bakı', 'BAKU', 'baki', ' Bakı ' eyni şəhərdir; pivotda fərqli sütunlara düşürdü")

# 8) Telefon normalizasiyası (düzgünlük) — yalnız rəqəmlər
old = cust["phone"].copy()
cust["phone"] = cust["phone"].map(lambda p: re.sub(r"\D", "", str(p)))
q("Telefon formatı vahidləşdirildi", n, len(cust), int((old != cust["phone"]).sum()),
  "3 fərqli format ('+994 50 ', '050-', '(055) ') — analitikada axtarış üçün uyğunsuzdur")

# 9) Tarix: parse + gələcək tarixlər (vaxtında olma)
orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y")
mask = orders["order_date"] > pd.Timestamp("2026-12-14")
n = len(orders)
orders = orders[~mask].copy()
q("Gələcək tarixli sifarişlər silindi", n, len(orders), int(mask.sum()),
  "Tarix bu gündən sonradır (15.03.2027) — real sifariş ola bilməz")

orders.to_parquet(f"orders_clean_{SID}.parquet")
cust.to_parquet(f"customers_clean_{SID}.parquet")
pd.DataFrame(log).to_csv("cleaning_log.csv", index=False)
print(pd.DataFrame(log).to_string(index=False))
print(f"Son sətir sayı: orders={len(orders)}, customers={len(cust)}")
