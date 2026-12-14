import pandas as pd

SID = "2026201240"
orders = pd.read_parquet(f"orders_clean_{SID}.parquet")
cust = pd.read_parquet(f"customers_clean_{SID}.parquet")

merged = orders.merge(cust, on="customer_id", how="left",
                      validate="m:1", indicator=True)

missing = merged[merged["_merge"] == "left_only"]
print(f"Müştərisi tapılmayan sifarişlər: {len(missing)} "
      f"({len(missing)/len(merged)*100:.2f}%)")
print(missing.head())

merged.to_parquet(f"merged_{SID}.parquet")
