import pandas as pd

SID = "2026201240"
merged = pd.read_parquet(f"merged_{SID}.parquet")
comp = merged[(merged["status"] == "completed") &
              merged["city"].notna()].copy()
comp["ay"] = comp["order_date"].dt.month

# (a) Şəhər × ay gəlir pivotu
pivot = comp.pivot_table(index="city", columns="ay",
                         values="amount", aggfunc="sum").round(2)
print("(a) Şəhər × ay gəlir:\n", pivot)

# (b) Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası
comp = comp.sort_values(["customer_id", "order_date"])
gap = (comp.groupby("customer_id")["order_date"]
           .apply(lambda s: (s.iloc[1] - s.iloc[0]).days if len(s) > 1 else None)
           .dropna())
print("(b) 1→2 sifariş arası günlərin medianası:", gap.median())

# (c) Gəlirin ən çox olduğu ay və şəhər
by_month = comp.groupby("ay")["amount"].sum()
by_city = comp.groupby("city")["amount"].sum()
print("(c) Ən gəlirli ay:", by_month.idxmax(), "→", round(by_month.max(), 2))
print("    Ən gəlirli şəhər:", by_city.idxmax(), "→", round(by_city.max(), 2))
