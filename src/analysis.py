"""
Mobility & Delivery Analytics - Análisis Operacional Detallado
Genera insights para: demanda, zonas, tiempos, cancelaciones, drivers, ratings
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json

CLEANED = Path(__file__).parent.parent / "data" / "cleaned"
REPORTS = Path(__file__).parent.parent / "reports"

orders = pd.read_csv(CLEANED / "orders_clean.csv", parse_dates=["order_time","pickup_time","delivery_time"])
ratings = pd.read_csv(CLEANED / "ratings_clean.csv")
drivers = pd.read_csv(CLEANED / "drivers_clean.csv")

# Delivery mins existe
delivered = orders[orders["status"]=="Delivered"].copy()

# 1. Demand by hour - detectar horas críticas
hour_analysis = orders.groupby("order_hour").agg(
    total_orders=("order_id","count"),
    delivered=("status", lambda x: (x=="Delivered").sum()),
    cancelled=("status", lambda x: (x=="Cancelled").sum()),
    avg_delivery_time=("delivery_time_mins","mean"),
    avg_distance=("distance_km","mean")
).reset_index()
hour_analysis["cancellation_rate"] = hour_analysis["cancelled"]/hour_analysis["total_orders"]*100
hour_analysis["demand_pct"] = hour_analysis["total_orders"]/len(orders)*100
# definir pico si > avg + 0.5*std
mean_h = hour_analysis["total_orders"].mean()
std_h = hour_analysis["total_orders"].std()
hour_analysis["is_peak"] = hour_analysis["total_orders"] > (mean_h + 0.5*std_h)
hour_analysis["is_critical"] = (hour_analysis["is_peak"]) & (hour_analysis["avg_delivery_time"] > delivered["delivery_time_mins"].mean())

# 2. Demand by weekday
weekday_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
wd = orders.groupby("order_weekday").agg(total_orders=("order_id","count"), avg_delivery_time=("delivery_time_mins","mean"), cancelled=("status", lambda x:(x=="Cancelled").sum())).reset_index()
wd["cancellation_rate"] = wd["cancelled"]/wd["total_orders"]*100
wd["weekday_num"] = wd["order_weekday"].map({d:i for i,d in enumerate(weekday_order)})
wd = wd.sort_values("weekday_num")

# 3. Demand by zone - top/bottleneck
zone = delivered.groupby("delivery_location").agg(
    orders=("order_id","count"),
    avg_delivery_time=("delivery_time_mins","mean"),
    p90=("delivery_time_mins", lambda x: x.quantile(0.90)),
    avg_distance=("distance_km","mean")
).reset_index()
# cancellation por zona
zone_cancel = orders.groupby("delivery_location").apply(lambda g: (g["status"]=="Cancelled").mean()*100, include_groups=False).reset_index(name="cancel_rate")
zone = zone.merge(zone_cancel, left_on="delivery_location", right_on="delivery_location")
zone = zone.sort_values("orders", ascending=False)
# bottleneck: alta demanda + alto tiempo
zone["is_bottleneck"] = (zone["avg_delivery_time"] > delivered["delivery_time_mins"].mean() + 2) & (zone["orders"] > zone["orders"].median())

# 4. Delivery time distribution - outliers
delivered["delay_flag"] = delivered["delivery_time_mins"] > delivered["delivery_time_mins"].quantile(0.90)
delay_by_zone = delivered.groupby("delivery_location")["delay_flag"].mean().reset_index().rename(columns={"delay_flag":"delay_rate"})
delay_by_hour = delivered.groupby("order_hour")["delay_flag"].mean().reset_index()

# 5. Driver performance deep
driver_stats = delivered.groupby("driver_id").agg(
    n_delivered=("order_id","count"),
    avg_time=("delivery_time_mins","mean"),
    median_time=("delivery_time_mins","median"),
    std_time=("delivery_time_mins","std"),
    avg_distance=("distance_km","mean"),
    avg_value=("order_value","mean")
).reset_index()
driver_ratings_avg = ratings.groupby("driver_id")["rating"].agg(["mean","count"]).reset_index().rename(columns={"mean":"avg_rating","count":"n_ratings"})
driver_stats = driver_stats.merge(driver_ratings_avg, on="driver_id", how="left")
# clasificar performance
driver_stats["performance_tier"] = pd.cut(driver_stats["avg_time"], bins=[0,25,32,100], labels=["Top","Medio","Bajo"])
driver_stats = driver_stats.sort_values("avg_time")

# 6. Impacto demora -> rating
# bins de delivery_time
bins = [0,20,30,40,50,180]
labels = ["<20m","20-30m","30-40m","40-50m",">50m"]
delivered["time_bin"] = pd.cut(delivered["delivery_time_mins"], bins=bins, labels=labels)
rating_by_time = delivered.merge(ratings[["order_id","rating"]], on="order_id", how="inner").groupby("time_bin", observed=True).agg(avg_rating=("rating","mean"), count=("rating","count"), pct_5stars=("rating", lambda x: (x==5).mean()*100)).reset_index()

# 7. Horas críticas resumen
critical_hours = hour_analysis[hour_analysis["is_critical"]]["order_hour"].tolist()
peak_hours = hour_analysis[hour_analysis["is_peak"]]["order_hour"].tolist()

insights = {
    "peak_hours": peak_hours,
    "critical_hours_high_delay": critical_hours,
    "busiest_weekday": wd.sort_values("total_orders", ascending=False).iloc[0]["order_weekday"],
    "slowest_weekday": wd.sort_values("avg_delivery_time", ascending=False).iloc[0]["order_weekday"],
    "bottleneck_zones": zone[zone["is_bottleneck"]]["delivery_location"].tolist(),
    "worst_delay_zones": delay_by_zone.sort_values("delay_rate", ascending=False).head(3).to_dict(orient="records"),
    "worst_delay_hours": delay_by_hour.sort_values("delay_flag", ascending=False).head(3).to_dict(orient="records"),
    "top_drivers_fastest": driver_stats.nsmallest(5,"avg_time")[["driver_id","n_delivered","avg_time","avg_rating"]].to_dict(orient="records"),
    "bottom_drivers": driver_stats.nlargest(5,"avg_time")[["driver_id","n_delivered","avg_time","avg_rating"]].to_dict(orient="records"),
    "rating_by_delivery_time": rating_by_time.to_dict(orient="records"),
    "hour_analysis": hour_analysis.to_dict(orient="records"),
    "weekday_analysis": wd.to_dict(orient="records"),
    "zone_analysis": zone.to_dict(orient="records")
}

with open(REPORTS / "operational_insights.json", "w", encoding="utf-8") as f:
    json.dump(insights, f, indent=2, ensure_ascii=False, default=str)

hour_analysis.to_csv(REPORTS / "hour_analysis.csv", index=False)
wd.to_csv(REPORTS / "weekday_analysis.csv", index=False)
zone.to_csv(REPORTS / "zone_analysis.csv", index=False)
driver_stats.to_csv(REPORTS / "driver_analysis.csv", index=False)
rating_by_time.to_csv(REPORTS / "rating_by_time.csv", index=False)

print("Analisis operacional generado")
print(f"Peak hours: {peak_hours}")
print(f"Critical (pico+demora): {critical_hours}")
print(f"Bottleneck zones: {insights['bottleneck_zones']}")
print("Rating by time:")
print(rating_by_time.to_string(index=False))
