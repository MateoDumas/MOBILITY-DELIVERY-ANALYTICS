"""
Mobility & Delivery Analytics - Cálculo de Métricas Core
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json

CLEANED = Path(__file__).parent.parent / "data" / "cleaned"
REPORTS = Path(__file__).parent.parent / "reports"

orders = pd.read_csv(CLEANED / "orders_clean.csv", parse_dates=["order_time","pickup_time","delivery_time"])
ratings = pd.read_csv(CLEANED / "ratings_clean.csv")
payments = pd.read_csv(CLEANED / "payments_clean.csv")

# Métricas base
total_orders = len(orders)
delivered = orders[orders["status"]=="Delivered"]
cancelled = orders[orders["status"]=="Cancelled"]
in_transit = orders[orders["status"]=="In Transit"]
pending = orders[orders["status"]=="Pending"]

# KPIs
avg_delivery_time = delivered["delivery_time_mins"].mean()
median_delivery_time = delivered["delivery_time_mins"].median()
p90_delivery_time = delivered["delivery_time_mins"].quantile(0.90)
cancellation_rate = len(cancelled)/total_orders*100
avg_distance = delivered["distance_km"].mean()
median_distance = delivered["distance_km"].median()
avg_order_value = delivered["order_value"].mean()
avg_fee = delivered["delivery_fee"].mean()
# Revenue: solo delivered completados (payments completed) - aproximar con order_value+fee
revenue = (delivered["order_value"] + delivered["delivery_fee"]).sum()
revenue_payments = payments[payments["status"]=="Completed"]["amount"].sum()
avg_rating = ratings["rating"].mean()

# Orders per hour / per zone
orders_per_hour = orders.groupby("order_hour").size()
orders_per_zone_pickup = orders.groupby("pickup_location").size().sort_values(ascending=False)
orders_per_zone_delivery = orders.groupby("delivery_location").size().sort_values(ascending=False)
orders_per_weekday = orders.groupby("weekday_num").size()  # 0=Mon
orders_per_month = orders.groupby("order_month").size()

# Driver performance (solo delivered)
driver_perf = delivered.groupby("driver_id").agg(
    orders_delivered=("order_id","count"),
    avg_delivery_time=("delivery_time_mins","mean"),
    avg_distance=("distance_km","mean"),
    total_revenue=("order_value", lambda x: (x + delivered.loc[x.index, "delivery_fee"]).sum()),
    avg_order_value=("order_value","mean")
).reset_index()

# Merge con ratings promedio por driver
driver_ratings = ratings.groupby("driver_id").agg(avg_rating=("rating","mean"), n_ratings=("rating","count")).reset_index()
driver_perf = driver_perf.merge(driver_ratings, on="driver_id", how="left")
driver_perf["avg_rating"] = driver_perf["avg_rating"].fillna(0)
# Cancellation por driver (sobre todas sus órdenes)
driver_cancel = orders.groupby("driver_id").apply(lambda g: (g["status"]=="Cancelled").sum() / len(g) *100, include_groups=False).reset_index(name="cancellation_rate")
driver_perf = driver_perf.merge(driver_cancel, on="driver_id", how="left")
driver_perf = driver_perf.sort_values("orders_delivered", ascending=False)

# Métricas por zona detalladas (delivered)
zone_metrics = delivered.groupby("delivery_location").agg(
    orders=("order_id","count"),
    avg_delivery_time=("delivery_time_mins","mean"),
    median_delivery_time=("delivery_time_mins","median"),
    p90_delivery_time=("delivery_time_mins", lambda x: x.quantile(0.90)),
    avg_distance=("distance_km","mean"),
    avg_order_value=("order_value","mean"),
    total_revenue=("order_value", lambda x: (x + delivered.loc[x.index, "delivery_fee"]).sum())
).reset_index()
zone_metrics["cancellation_rate"] = zone_metrics["delivery_location"].map(
    orders.groupby("delivery_location").apply(lambda g: (g["status"]=="Cancelled").sum()/len(g)*100, include_groups=False)
)
zone_metrics = zone_metrics.sort_values("orders", ascending=False)

# Correlaciones (Pearson) - solo delivered con datos completos
corr_data = delivered[["distance_km","delivery_time_mins","order_value"]].copy()
corr_data["rating"] = delivered["order_id"].map(ratings.set_index("order_id")["rating"])
corr_data = corr_data.dropna()
# También hour vs cancellation (a nivel hora)
hour_cancel_rate = orders.groupby("order_hour").apply(lambda g: (g["status"]=="Cancelled").mean(), include_groups=False)
# Correlaciones numéricas
corrs = {}
if len(corr_data) > 10:
    corrs["distance_vs_delivery_time"] = corr_data["distance_km"].corr(corr_data["delivery_time_mins"])
    # delivery_time vs rating (rating puede ser NaN para algunos delivered sin rating)
    tmp = corr_data.dropna(subset=["rating"])
    corrs["delivery_time_vs_rating"] = tmp["delivery_time_mins"].corr(tmp["rating"]) if len(tmp)>10 else None
    corrs["order_value_vs_rating"] = tmp["order_value"].corr(tmp["rating"]) if len(tmp)>10 else None
    corrs["distance_vs_rating"] = tmp["distance_km"].corr(tmp["rating"]) if len(tmp)>10 else None
# hour vs cancellation (correlación entre hora y tasa cancelación)
hour_df = pd.DataFrame({"hour": hour_cancel_rate.index, "cancel_rate": hour_cancel_rate.values})
corrs["hour_vs_cancellation"] = hour_df["hour"].corr(hour_df["cancel_rate"])

# Guardar métricas
metrics = {
    "period": f"{orders['order_time'].min()} a {orders['order_time'].max()}",
    "total_orders": int(total_orders),
    "delivered": int(len(delivered)),
    "cancelled": int(len(cancelled)),
    "in_transit": int(len(in_transit)),
    "pending": int(len(pending)),
    "kpis": {
        "avg_delivery_time_mins": round(float(avg_delivery_time),2),
        "median_delivery_time_mins": round(float(median_delivery_time),2),
        "p90_delivery_time_mins": round(float(p90_delivery_time),2),
        "cancellation_rate_pct": round(float(cancellation_rate),2),
        "avg_distance_km": round(float(avg_distance),2),
        "median_distance_km": round(float(median_distance),2),
        "avg_order_value": round(float(avg_order_value),2),
        "avg_delivery_fee": round(float(avg_fee),2),
        "avg_rating": round(float(avg_rating),2),
        "total_revenue_delivered": round(float(revenue),2),
        "total_revenue_payments_completed": round(float(revenue_payments),2),
        "orders_per_day_avg": round(float(total_orders/366),1)
    },
    "orders_per_hour": orders_per_hour.to_dict(),
    "orders_per_weekday": orders_per_weekday.to_dict(),
    "orders_per_month": orders_per_month.to_dict(),
    "orders_per_zone_pickup": orders_per_zone_pickup.to_dict(),
    "orders_per_zone_delivery": orders_per_zone_delivery.to_dict(),
    "correlations_pearson": {k: round(float(v),3) if v is not None and not pd.isna(v) else None for k,v in corrs.items()},
    "top_zones": zone_metrics.head(5).to_dict(orient="records"),
    "top_drivers": driver_perf.head(5).to_dict(orient="records")
}

# Guardar
with open(REPORTS / "metrics.json", "w", encoding="utf-8") as f:
    json.dump(metrics, f, indent=2, ensure_ascii=False)

zone_metrics.to_csv(REPORTS / "zone_metrics.csv", index=False)
driver_perf.to_csv(REPORTS / "driver_performance.csv", index=False)
# Guardar hour cancel rate
hour_cancel_rate.to_csv(REPORTS / "hour_cancellation.csv", header=True)

print("Metrics calculadas:")
for k,v in metrics["kpis"].items():
    print(f"  {k}: {v}")
print(f"Correlaciones: {metrics['correlations_pearson']}")
print(f"Top zona: {zone_metrics.iloc[0]['delivery_location']} ({zone_metrics.iloc[0]['orders']} órdenes)")
