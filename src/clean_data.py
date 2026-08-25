"""
Mobility & Delivery Analytics - Data Quality & Limpieza
Detecta, documenta y limpia issues realistas. Genera reporte y datasets limpios.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json

RAW = Path(__file__).parent.parent / "data" / "raw"
CLEANED = Path(__file__).parent.parent / "data" / "cleaned"
PROCESSED = Path(__file__).parent.parent / "data" / "processed"
REPORTS = Path(__file__).parent.parent / "reports"
for p in [CLEANED, PROCESSED, REPORTS]:
    p.mkdir(parents=True, exist_ok=True)

# Cargar
orders = pd.read_csv(RAW / "orders.csv")
customers = pd.read_csv(RAW / "customers.csv")
drivers = pd.read_csv(RAW / "drivers.csv")
locations = pd.read_csv(RAW / "locations.csv")
payments = pd.read_csv(RAW / "payments.csv")
ratings = pd.read_csv(RAW / "ratings.csv")

report = []
def log(msg):
    print(msg)
    report.append(msg)

log("="*70)
log("DATA QUALITY REPORT - Mobility & Delivery Analytics")
log("="*70)

# --- Helpers ---
def parse_times(df, cols):
    for c in cols:
        df[c] = pd.to_datetime(df[c], errors='coerce')

parse_times(orders, ["order_time","pickup_time","delivery_time"])
parse_times(payments, ["payment_time"])
parse_times(ratings, ["rated_at"])

# ===== ORDERS =====
log("\n[ORDERS] Filas raw: %d | Columnas: %s" % (len(orders), list(orders.columns)))
log(f"  Nulls por columna:\n{orders.isnull().sum().to_string()}")
log(f"  Duplicados exactos (todas las columnas): {orders.duplicated().sum()}")
# Duplicados por order_id
dup_order_id = orders.duplicated(subset=["order_id"], keep=False).sum()
log(f"  Filas con order_id duplicado: {dup_order_id} ({dup_order_id/len(orders)*100:.2f}%)")
# Tipos invalidos
log(f"  Status únicos: {orders['status'].value_counts().to_dict()}")
# Negative distances
neg_dist = (orders["distance_km"] < 0).sum()
log(f"  Distancias negativas: {neg_dist} ({neg_dist/len(orders)*100:.2f}%)")
abs_dist = (orders["distance_km"] > 50).sum()
log(f"  Distancias absurdas >50km: {abs_dist}")
neg_value = (orders["order_value"] <= 0).sum()
log(f"  order_value <=0: {neg_value}")
# Invalid timestamps
invalid_pickup = ((orders["pickup_time"] < orders["order_time"]) & orders["pickup_time"].notna() & orders["order_time"].notna()).sum()
invalid_delivery = ((orders["delivery_time"] < orders["pickup_time"]) & orders["delivery_time"].notna() & orders["pickup_time"].notna()).sum()
invalid_delivery2 = ((orders["delivery_time"] < orders["order_time"]) & orders["delivery_time"].notna()).sum()
log(f"  pickup_time < order_time: {invalid_pickup}")
log(f"  delivery_time < pickup_time: {invalid_delivery}")
log(f"  delivery_time < order_time: {invalid_delivery2}")
# Inconsistentes
delivered_null = ((orders["status"]=="Delivered") & orders["delivery_time"].isna()).sum()
cancelled_with_delivery = ((orders["status"]=="Cancelled") & orders["delivery_time"].notna()).sum()
log(f"  Delivered sin delivery_time: {delivered_null}")
log(f"  Cancelled con delivery_time: {cancelled_with_delivery}")
# Missing driver para delivered
delivered_no_driver = ((orders["status"]=="Delivered") & orders["driver_id"].isna()).sum()
log(f"  Delivered sin driver_id: {delivered_no_driver}")
# Null distances para delivered (no debería)
null_dist_delivered = ((orders["status"]=="Delivered") & orders["distance_km"].isna()).sum()
log(f"  Delivered con distance null: {null_dist_delivered}")

# ===== CUSTOMERS =====
log(f"\n[CUSTOMERS] Filas: {len(customers)} | Nulls:\n{customers.isnull().sum().to_string()}")
log(f"  Duplicados: {customers.duplicated().sum()}")
log(f"  customer_id duplicados: {customers.duplicated(subset=['customer_id']).sum()}")

# ===== DRIVERS =====
log(f"\n[DRIVERS] Filas: {len(drivers)} | Nulls:\n{drivers.isnull().sum().to_string()}")
log(f"  Duplicados: {drivers.duplicated().sum()}")

# ===== PAYMENTS =====
log(f"\n[PAYMENTS] Filas: {len(payments)} | Nulls:\n{payments.isnull().sum().to_string()}")
log(f"  Duplicados exactos: {payments.duplicated().sum()}")
log(f"  payment_id duplicados: {payments.duplicated(subset=['payment_id']).sum()}")
log(f"  Status: {payments['status'].value_counts().to_dict()}")
# orphan payments (order_id no existe? con dup podría existir)
order_ids_set = set(pd.read_csv(RAW/"orders.csv")["order_id"])
orphan_pay = (~payments["order_id"].isin(order_ids_set)).sum()
log(f"  Pagos con order_id huérfano: {orphan_pay}")

# ===== RATINGS =====
log(f"\n[RATINGS] Filas: {len(ratings)} | Nulls:\n{ratings.isnull().sum().to_string()}")
log(f"  Duplicados exactos: {ratings.duplicated().sum()}")
invalid_ratings = (~ratings["rating"].between(1,5)).sum()
log(f"  Ratings inválidos (fuera 1-5): {invalid_ratings} ({invalid_ratings/len(ratings)*100:.2f}%)")
log(f"  Distribución rating:\n{ratings['rating'].value_counts().sort_index().to_string()}")
# ratings para canceladas
cancelled_orders = set(orders[orders["status"]=="Cancelled"]["order_id"])
ratings_cancelled = ratings[ratings["order_id"].isin(cancelled_orders)]
log(f"  Ratings asociados a órdenes Cancelled: {len(ratings_cancelled)} (inconsistente)")

# ===== LOCATIONS =====
log(f"\n[LOCATIONS] Filas: {len(locations)} | Nulls:\n{locations.isnull().sum().to_string()}")

# ========= LIMPIEZA =========
log("\n" + "="*70)
log("LIMPIEZA")
log("="*70)

# Orders limpieza
orders_clean = orders.copy()
before = len(orders_clean)

# 1. Eliminar duplicados exactos por order_id (keep first)
orders_clean = orders_clean.drop_duplicates(subset=["order_id"], keep="first")
log(f"Orders: eliminados {before - len(orders_clean)} duplicados por order_id -> {len(orders_clean)} filas")

# 2. Corregir distancias negativas -> NaN para imputar o eliminar
orders_clean.loc[orders_clean["distance_km"] < 0, "distance_km"] = np.nan
# 3. Distancias absurdas >50 -> NaN
orders_clean.loc[orders_clean["distance_km"] > 50, "distance_km"] = np.nan
# 4. order_value <=0 -> NaN
orders_clean.loc[orders_clean["order_value"] <= 0, "order_value"] = np.nan
log(f"  Distancias negativas/absurdas y order_value<=0 puestos a NaN")

# 5. Fix timestamps inválidos -> NaT para recalcular o dejar null si inconsistente
mask_pickup_invalid = (orders_clean["pickup_time"] < orders_clean["order_time"])
orders_clean.loc[mask_pickup_invalid, "pickup_time"] = pd.NaT
mask_delivery_invalid = (orders_clean["delivery_time"] < orders_clean["pickup_time"]) | (orders_clean["delivery_time"] < orders_clean["order_time"])
orders_clean.loc[mask_delivery_invalid, "delivery_time"] = pd.NaT
log(f"  Timestamps inválidos corregidos a NaT: pickup {mask_pickup_invalid.sum()}, delivery {mask_delivery_invalid.sum()}")

# 6. Inconsistencias de status:
# - Delivered sin delivery_time -> cambiar a Cancelled si no hay pickup, o dejar Delivered pero imputar? Decisión: si Delivered sin delivery_time -> status a 'Cancelled' no, mejor eliminar fila? Optamos: marcar para revisión y eliminar solo si faltan ambos tiempos.
# Para analytics, eliminamos filas donde Delivered sin delivery_time (incompleta)
to_drop_inconsistent = ((orders_clean["status"]=="Delivered") & orders_clean["delivery_time"].isna())
log(f"  Delivered sin delivery_time (a eliminar por inconsistencia): {to_drop_inconsistent.sum()}")
orders_clean = orders_clean[~to_drop_inconsistent]
# Cancelled con delivery_time -> limpiar delivery_time
mask_cancelled_delivery = (orders_clean["status"]=="Cancelled") & orders_clean["delivery_time"].notna()
orders_clean.loc[mask_cancelled_delivery, "delivery_time"] = pd.NaT
log(f"  Cancelled con delivery_time limpiado: {mask_cancelled_delivery.sum()}")

# 7. Imputaciones finales:
# - distance_km null: imputar mediana por pickup_location
median_by_zone = orders_clean.groupby("pickup_location")["distance_km"].median()
orders_clean["distance_km"] = orders_clean.apply(
    lambda r: median_by_zone.get(r["pickup_location"], orders_clean["distance_km"].median()) if pd.isna(r["distance_km"]) else r["distance_km"], axis=1
)
# - order_value null: mediana por zona
median_val = orders_clean.groupby("pickup_location")["order_value"].median()
orders_clean["order_value"] = orders_clean.apply(
    lambda r: median_val.get(r["pickup_location"], orders_clean["order_value"].median()) if pd.isna(r["order_value"]) else r["order_value"], axis=1
)
# - delivery_location null: imputar pickup_location (mismo origen)
orders_clean["delivery_location"] = orders_clean["delivery_location"].fillna(orders_clean["pickup_location"])
orders_clean["pickup_location"] = orders_clean["pickup_location"].fillna("Palermo")
# - driver_id null para Delivered/In Transit/Pending: asignar 'UNKNOWN' y luego filtrar para métricas de driver
# Para análisis limpio, eliminamos filas Delivered sin driver
before_driver = len(orders_clean)
orders_clean_delivered_no_driver = ((orders_clean["status"]=="Delivered") & orders_clean["driver_id"].isna()).sum()
orders_clean = orders_clean[~((orders_clean["status"]=="Delivered") & orders_clean["driver_id"].isna())]
log(f"  Delivered sin driver eliminado: {orders_clean_delivered_no_driver} -> {len(orders_clean)} filas")

# 8. Eliminar filas con order_time NaT
orders_clean = orders_clean[orders_clean["order_time"].notna()]

# 9. Recalcular delivery_time_mins y validar
orders_clean["delivery_time_mins"] = (orders_clean["delivery_time"] - orders_clean["order_time"]).dt.total_seconds()/60
orders_clean["pickup_wait_mins"] = (orders_clean["pickup_time"] - orders_clean["order_time"]).dt.total_seconds()/60
# filtrar delivery_time_mins absurdos >180 o <5 para Delivered
absurd_time = ((orders_clean["status"]=="Delivered") & ((orders_clean["delivery_time_mins"] > 180) | (orders_clean["delivery_time_mins"] < 5)))
log(f"  Delivery times absurdos (>180 o <5 min): {absurd_time.sum()} -> puestos a NaN y fila conservada para análisis pero excluida de promedio")
orders_clean.loc[absurd_time, "delivery_time_mins"] = np.nan

# 10. Campos derivados
orders_clean["order_date"] = orders_clean["order_time"].dt.date
orders_clean["order_hour"] = orders_clean["order_time"].dt.hour
orders_clean["order_weekday"] = orders_clean["order_time"].dt.day_name()
orders_clean["order_month"] = orders_clean["order_time"].dt.to_period("M").astype(str)
orders_clean["weekday_num"] = orders_clean["order_time"].dt.weekday

log(f"\nOrders limpio final: {len(orders_clean)} filas (de {before})")
log(f"  Columnas finales: {list(orders_clean.columns)}")

# Customers limpieza
customers_clean = customers.copy()
customers_clean = customers_clean.drop_duplicates(subset=["customer_id"], keep="first")
customers_clean["email"] = customers_clean["email"].fillna("unknown@example.com")
customers_clean["zone"] = customers_clean["zone"].fillna(customers_clean["zone"].mode()[0])
log(f"Customers limpio: {len(customers_clean)} filas")

# Drivers limpieza
drivers_clean = drivers.copy()
drivers_clean = drivers_clean.drop_duplicates(subset=["driver_id"], keep="first")
drivers_clean["vehicle_type"] = drivers_clean["vehicle_type"].fillna(drivers_clean["vehicle_type"].mode()[0])
log(f"Drivers limpio: {len(drivers_clean)} filas")

# Payments limpieza
payments_clean = payments.copy()
payments_clean = payments_clean.drop_duplicates(subset=["payment_id"], keep="first")
# orphan no debería haber, pero deduplicar mantiene 1 por order
payments_clean["payment_method"] = payments_clean["payment_method"].fillna("Unknown")
# amount recalculado si difiere mucho? conservar
log(f"Payments limpio: {len(payments_clean)} filas")

# Ratings limpieza
ratings_clean = ratings.copy()
# eliminar ratings inválidos 1-5
ratings_clean = ratings_clean[ratings_clean["rating"].between(1,5)]
# eliminar ratings para órdenes canceladas
ratings_clean = ratings_clean[~ratings_clean["order_id"].isin(set(orders_clean[orders_clean["status"]=="Cancelled"]["order_id"]))]
# deduplicar por order_id (un rating por orden)
ratings_clean = ratings_clean.drop_duplicates(subset=["order_id"], keep="first")
# eliminar ratings huérfanos (order_id no en orders_clean delivered)
delivered_ids = set(orders_clean[orders_clean["status"]=="Delivered"]["order_id"])
ratings_clean = ratings_clean[ratings_clean["order_id"].isin(delivered_ids)]
log(f"Ratings limpio: {len(ratings_clean)} filas")

# Guardar limpios
orders_clean.to_csv(CLEANED / "orders_clean.csv", index=False)
customers_clean.to_csv(CLEANED / "customers_clean.csv", index=False)
drivers_clean.to_csv(CLEANED / "drivers_clean.csv", index=False)
locations.to_csv(CLEANED / "locations_clean.csv", index=False)
payments_clean.to_csv(CLEANED / "payments_clean.csv", index=False)
ratings_clean.to_csv(CLEANED / "ratings_clean.csv", index=False)

# También copia a processed para análisis
orders_clean.to_csv(PROCESSED / "orders_processed.csv", index=False)

# Guardar reporte
with open(REPORTS / "data_quality_report.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(report))

# Resumen JSON métricas de calidad
summary = {
    "raw_rows": {"orders": int(len(orders)), "customers": int(len(customers)), "drivers": int(len(drivers)), "payments": int(len(payments)), "ratings": int(len(ratings))},
    "clean_rows": {"orders": int(len(orders_clean)), "customers": int(len(customers_clean)), "drivers": int(len(drivers_clean)), "payments": int(len(payments_clean)), "ratings": int(len(ratings_clean))},
    "issues_detected": {
        "duplicate_order_ids": int(dup_order_id),
        "negative_distances": int(neg_dist),
        "absurd_distances": int(abs_dist),
        "negative_order_value": int(neg_value),
        "invalid_pickup_times": int(invalid_pickup),
        "invalid_delivery_times": int(invalid_delivery),
        "delivered_without_delivery_time": int(delivered_null),
        "cancelled_with_delivery_time": int(cancelled_with_delivery),
        "invalid_ratings": int(invalid_ratings),
        "ratings_for_cancelled": int(len(ratings_cancelled))
    },
    "cleaning_actions": [
        "Dedup por order_id keep first",
        "Distancias negativas/absurdas -> NaN -> mediana por zona",
        "order_value <=0 -> NaN -> mediana por zona",
        "Timestamps invalidos -> NaT",
        "Delivered sin delivery_time eliminado",
        "Cancelled con delivery_time -> NaT",
        "Delivered sin driver eliminado",
        "Ratings fuera 1-5 eliminados",
        "Ratings para Cancelled eliminados",
        "Dedup ratings por order_id"
    ]
}
with open(REPORTS / "data_quality_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

print("\nLimpieza completada. Archivos en data/cleaned/")
print(f"Orders: {len(orders)} -> {len(orders_clean)} | Ratings: {len(ratings)} -> {len(ratings_clean)}")
