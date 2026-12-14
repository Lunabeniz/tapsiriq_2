import polars as pl
import pandas as pd
import numpy as np
import time

SID = "2026201240"
CITY = {"baku": "Bakı", "baki": "Bakı", "gence": "Gəncə", "ganja": "Gəncə",
        "sumgait": "Sumqayıt", "lankaran": "Lənkəran"}

def polars_pipeline():
    lf_o = pl.scan_csv(f"orders_{SID}.csv")
    lf_c = pl.scan_ndjson(f"customers_{SID}.jsonl")

    o = (lf_o.filter(pl.col("amount") != "N/A")
             .with_columns(pl.col("amount").cast(pl.Float64, strict=False))
             .filter((pl.col("amount") >= 0) & (pl.col("amount") <= 1000))
             .unique()
             .with_columns(
                 pl.col("status").str.to_lowercase(),
                 pl.col("order_date").str.strptime(pl.Date, "%d.%m.%Y"))
             .filter(pl.col("order_date") <= pl.date(2026, 12, 14)))

    c = (lf_c.unique(subset="customer_id")
             .with_columns(pl.col("city").str.strip_chars()
                                   .str.to_lowercase()
                                   .map_elements(lambda s: CITY.get(s, s),
                                                 return_dtype=pl.String)))

    return (o.join(c, on="customer_id", how="left")
             .filter((pl.col("status") == "completed") &
                     pl.col("city").is_not_null())
             .with_columns(pl.col("order_date").dt.month().alias("ay"))
             .group_by(["city", "ay"])
             .agg(pl.col("amount").sum().alias("gəlir"))
             .sort(["city", "ay"]))

lf = polars_pipeline()
print("=== explain(optimized=True) ===\n", lf.explain(optimized=True))

times = []
for _ in range(3):
    t0 = time.perf_counter()
    res_pl = lf.collect()
    times.append(time.perf_counter() - t0)
print("Polars vaxtları:", [f"{t:.3f}s" for t in times],
      "| Median:", f"{sorted(times)[1]:.3f}s")

# pandas versiyası ilə müqayisə (4(a)-dan)
comp = pd.read_parquet(f"merged_{SID}.parquet")
comp = comp[(comp["status"] == "completed") & comp["city"].notna()].copy()
comp["ay"] = comp["order_date"].dt.month
res_pd = (comp.groupby(["city", "ay"])["amount"].sum()
              .reset_index().sort_values(["city", "ay"]))

check = res_pl.to_pandas().sort_values(["city", "ay"]).reset_index(drop=True)
ref = res_pd.reset_index(drop=True)
assert np.allclose(check["gəlir"], ref["amount"]), "NƏTİCƏLƏR FƏRQLİDİR!"
print("Nəticələr eynidir ✓")
