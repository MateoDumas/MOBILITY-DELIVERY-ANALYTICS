"""
Mobility & Delivery Analytics - Generador de Datos Sintéticos
Simula plataforma de delivery/mobility: 12 meses (2024-01 a 2024-12)
6 datasets + issues realistas de calidad de datos
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from pathlib import Path

np.random.seed(42)
random.seed(42)

RAW = Path(__file__).parent.parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# --- Config ---
N_CUSTOMERS = 3500
N_DRIVERS = 180
N_LOCATIONS = 15
N_ORDERS = 42000  # ~3500/mes, ~115/día

START = datetime(2024, 1, 1)
END = datetime(2024, 12, 31, 23, 59, 59)

ZONES = [
    "Palermo", "Recoleta", "Belgrano", "Caballito", "Villa Crespo",
    "San Telmo", "La Boca", "Puerto Madero", "Núñez", "Flores",
    "Almagro", "Barracas", "Colegiales", "Chacarita", "Villa Urquiza"
]
# Pesos de demanda por zona (Palermo/Recoleta/Belgrano más altas)
ZONE_WEIGHTS = np.array([0.14, 0.11, 0.10, 0.07, 0.06, 0.05, 0.04, 0.06, 0.05, 0.05, 0.06, 0.04, 0.04, 0.04, 0.04])
ZONE_WEIGHTS = ZONE_WEIGHTS / ZONE_WEIGHTS.sum()

# Coords ficticias CABA por zona
ZONE_COORDS = {
    "Palermo": (-34.588, -58.430), "Recoleta": (-34.590, -58.390), "Belgrano": (-34.560, -58.450),
    "Caballito": (-34.620, -58.440), "Villa Crespo": (-34.600, -58.440), "San Telmo": (-34.620, -58.370),
    "La Boca": (-34.635, -58.360), "Puerto Madero": (-34.610, -58.360), "Núñez": (-34.545, -58.460),
    "Flores": (-34.640, -58.460), "Almagro": (-34.605, -58.420), "Barracas": (-34.635, -58.380),
    "Colegiales": (-34.575, -58.445), "Chacarita": (-34.585, -58.455), "Villa Urquiza": (-34.575, -58.480)
}

print("Generando customers.csv ...")
customers = []
for i in range(1, N_CUSTOMERS+1):
    signup = START + timedelta(days=random.randint(0, 350), hours=random.randint(0,23))
    customers.append({
        "customer_id": f"C{i:05d}",
        "name": f"Customer {i}",
        "email": f"customer{i}@example.com",
        "phone": f"+54911{random.randint(10000000,99999999)}",
        "signup_date": signup.strftime("%Y-%m-%d"),
        "zone": np.random.choice(ZONES, p=ZONE_WEIGHTS),
        "segment": np.random.choice(["Regular", "Premium", "New"], p=[0.6, 0.2, 0.2]),
        "total_orders_historic": np.random.poisson(12)
    })
customers_df = pd.DataFrame(customers)

# Introduce nulls/issues en customers (1.5%)
idx = np.random.choice(customers_df.index, size=int(0.015*len(customers_df)), replace=False)
customers_df.loc[idx[:20], "email"] = np.nan
customers_df.loc[idx[20:35], "zone"] = np.nan
customers_df.to_csv(RAW / "customers.csv", index=False)
print(f"  customers.csv: {len(customers_df)} filas")

print("Generando drivers.csv ...")
drivers = []
for i in range(1, N_DRIVERS+1):
    hire = START - timedelta(days=random.randint(30, 900))
    drivers.append({
        "driver_id": f"D{i:04d}",
        "name": f"Driver {i}",
        "vehicle_type": np.random.choice(["Moto", "Bici", "Auto"], p=[0.65, 0.25, 0.10]),
        "hire_date": hire.strftime("%Y-%m-%d"),
        "zone_base": np.random.choice(ZONES, p=ZONE_WEIGHTS),
        "rating_avg_historic": round(np.clip(np.random.normal(4.55, 0.35), 3.0, 5.0), 2),
        "total_deliveries_historic": np.random.poisson(400),
        "status": np.random.choice(["Active", "Inactive"], p=[0.92, 0.08])
    })
drivers_df = pd.DataFrame(drivers)
# nulls drivers
idx = np.random.choice(drivers_df.index, size=5, replace=False)
drivers_df.loc[idx, "vehicle_type"] = np.nan
drivers_df.to_csv(RAW / "drivers.csv", index=False)
print(f"  drivers.csv: {len(drivers_df)} filas")

print("Generando locations.csv ...")
locs = []
for z in ZONES:
    lat, lon = ZONE_COORDS[z]
    locs.append({
        "location_id": f"L{ZONES.index(z)+1:03d}",
        "zone": z,
        "district": "CABA",
        "lat": round(lat + np.random.normal(0, 0.005), 6),
        "lon": round(lon + np.random.normal(0, 0.005), 6),
        "is_restaurant_hub": z in ["Palermo", "Recoleta", "Belgrano", "Puerto Madero"],
        "avg_traffic_index": round(np.random.uniform(0.55, 0.92), 2)
    })
locations_df = pd.DataFrame(locs)
locations_df.to_csv(RAW / "locations.csv", index=False)
print(f"  locations.csv: {len(locations_df)} filas")

# Helpers
def random_order_time():
    # Demanda realista: picos 12-14hs y 19-22hs, más fines de semana, estacionalidad leve
    day = START + timedelta(days=random.randint(0, 365))
    # Hora con distribución bimodal
    # 30% almuerzo, 40% cena, 30% resto
    r = random.random()
    if r < 0.30:
        hour = int(np.clip(np.random.normal(12.5, 1.2), 11, 15))
    elif r < 0.70:
        hour = int(np.clip(np.random.normal(20.0, 1.5), 18, 23))
    else:
        hour = random.randint(0, 23)
        # penalizar madrugada 2-6am
        if 2 <= hour <= 6:
            if random.random() < 0.75:
                hour = random.choice([12,13,19,20,21])
    minute = random.randint(0,59)
    second = random.randint(0,59)
    dt = day.replace(hour=hour, minute=minute, second=second)
    # Boost fines de semana
    if dt.weekday() >= 5 and random.random() < 0.25:
        pass  # ya está en finde, dejar
    elif dt.weekday() < 5 and random.random() < 0.08:
        # mover algunos a finde
        dt += timedelta(days=(5 - dt.weekday()))
    if dt > END:
        dt = END - timedelta(hours=random.randint(1,48))
    if dt < START:
        dt = START + timedelta(hours=random.randint(1,48))
    return dt

print(f"Generando orders.csv ({N_ORDERS} órdenes) ...")
orders = []
status_choices = ["Delivered", "Cancelled", "In Transit", "Pending"]
# 88% delivered, 8% cancelled, 2.5% in transit (órdenes recientes), 1.5% pending
status_p = [0.88, 0.08, 0.025, 0.015]

customer_ids = customers_df["customer_id"].tolist()
driver_ids = drivers_df[drivers_df["status"]=="Active"]["driver_id"].tolist()

for i in range(1, N_ORDERS+1):
    order_time = random_order_time()
    pickup_zone = np.random.choice(ZONES, p=ZONE_WEIGHTS)
    # delivery zone: 60% misma zona, resto cercana ponderada
    if random.random() < 0.60:
        delivery_zone = pickup_zone
    else:
        delivery_zone = np.random.choice(ZONES, p=ZONE_WEIGHTS)

    distance = round(np.clip(np.random.gamma(shape=3, scale=1.2), 0.5, 18.0), 2)
    # si misma zona distancia menor
    if pickup_zone == delivery_zone:
        distance = round(np.clip(np.random.gamma(2, 0.9), 0.5, 8), 2)

    order_value = round(np.clip(np.random.lognormal(mean=3.15, sigma=0.55), 8, 180), 2)
    delivery_fee = round(np.clip(distance*1.15 + np.random.normal(2.5, 0.7), 1.5, 12), 2)
    status = np.random.choice(status_choices, p=status_p)

    # tiempos
    # pickup 5-20 min después de order
    prep = int(np.clip(np.random.normal(12, 5), 3, 35))
    pickup_time = order_time + timedelta(minutes=prep)
    # delivery travel 8-45 min según distancia + tráfico
    base_min_per_km = np.random.normal(4.2, 0.9)
    travel = int(np.clip(distance * base_min_per_km + np.random.normal(4, 3), 6, 70))
    # hora pico penalización
    if order_time.hour in [12,13,19,20,21]:
        travel = int(travel * np.random.uniform(1.15, 1.45))
    delivery_time = pickup_time + timedelta(minutes=travel)

    # si cancelado, no hay pickup/delivery
    if status == "Cancelled":
        # 70% cancela antes de pickup
        if random.random() < 0.7:
            pickup_time = pd.NaT
            delivery_time = pd.NaT
        else:
            delivery_time = pd.NaT
        driver_id = np.random.choice(driver_ids) if random.random()<0.5 else np.nan
    elif status in ["In Transit", "Pending"]:
        delivery_time = pd.NaT
        if status == "Pending":
            pickup_time = pd.NaT
        driver_id = np.random.choice(driver_ids)
    else:
        driver_id = np.random.choice(driver_ids)

    orders.append({
        "order_id": f"O{i:06d}",
        "customer_id": np.random.choice(customer_ids),
        "driver_id": driver_id,
        "pickup_location": pickup_zone,
        "delivery_location": delivery_zone,
        "order_time": order_time,
        "pickup_time": pickup_time,
        "delivery_time": delivery_time,
        "distance_km": distance,
        "order_value": order_value,
        "delivery_fee": delivery_fee,
        "status": status
    })

orders_df = pd.DataFrame(orders)
# Ordenar por order_time
orders_df = orders_df.sort_values("order_time").reset_index(drop=True)
# Reasignar order_id cronológico
orders_df["order_id"] = [f"O{i:06d}" for i in range(1, len(orders_df)+1)]

# --- Inyectar issues de calidad (realistas, ~3-4% filas afectadas) ---
n = len(orders_df)
print("  Inyectando issues de calidad...")

# 1. Duplicados (0.4%) = 170 filas duplicadas
dup_idx = np.random.choice(orders_df.index, size=170, replace=False)
dups = orders_df.loc[dup_idx].copy()
orders_df = pd.concat([orders_df, dups], ignore_index=True)

# 2. Nulls adicionales (1.2%)
null_idx = np.random.choice(orders_df.index, size=int(0.012*n), replace=False)
orders_df.loc[null_idx[:120], "driver_id"] = np.nan
orders_df.loc[null_idx[120:200], "delivery_location"] = np.nan
orders_df.loc[null_idx[200:300], "distance_km"] = np.nan
# otros nulls
orders_df.loc[np.random.choice(orders_df.index, 40, replace=False), "order_value"] = np.nan

# 3. Negative distances (0.3%)
neg_idx = np.random.choice(orders_df.index, size=85, replace=False)
orders_df.loc[neg_idx, "distance_km"] = -np.abs(orders_df.loc[neg_idx, "distance_km"].fillna(2.5))

# 4. Invalid timestamps: delivery_time < pickup_time o pickup < order (0.5%)
inv_idx = np.random.choice(orders_df.index, size=140, replace=False)
for idx in inv_idx:
    # swap pickup y delivery o hacer delivery antes de order
    if pd.notna(orders_df.at[idx, "pickup_time"]) and pd.notna(orders_df.at[idx, "delivery_time"]):
        if random.random() < 0.5:
            orders_df.at[idx, "delivery_time"] = orders_df.at[idx, "pickup_time"] - timedelta(minutes=random.randint(5,60))
        else:
            orders_df.at[idx, "pickup_time"] = orders_df.at[idx, "order_time"] - timedelta(minutes=random.randint(5,120))

# 5. Distancias absurdas >50km (0.15%)
abs_idx = np.random.choice(orders_df.index, size=45, replace=False)
orders_df.loc[abs_idx, "distance_km"] = np.random.uniform(55, 120, size=len(abs_idx)).round(2)

# 6. order_value negativo o 0 (0.15%)
ov_idx = np.random.choice(orders_df.index, size=45, replace=False)
orders_df.loc[ov_idx, "order_value"] = np.random.choice([-15.5, -3.0, 0], size=len(ov_idx))

# 7. status inconsistente: Delivered pero delivery_time null, Cancelled con delivery_time (0.3%)
# (ya hay casos naturales, agregamos más)
inc_idx = np.random.choice(orders_df.index, size=80, replace=False)
for idx in inc_idx[:40]:
    orders_df.at[idx, "status"] = "Delivered"
    orders_df.at[idx, "delivery_time"] = pd.NaT
for idx in inc_idx[40:]:
    orders_df.at[idx, "status"] = "Cancelled"
    # darle delivery_time
    if pd.notna(orders_df.at[idx, "order_time"]):
        orders_df.at[idx, "delivery_time"] = orders_df.at[idx, "order_time"] + timedelta(minutes=25)

# Shuffle final leve
orders_df = orders_df.sample(frac=1, random_state=42).reset_index(drop=True)

# Guardar
orders_df.to_csv(RAW / "orders.csv", index=False)
print(f"  orders.csv: {len(orders_df)} filas (con duplicados/issues)")

# --- payments.csv ---
print("Generando payments.csv ...")
# Un pago por orden (incluyendo duplicados para test de integridad)
pay_methods = ["Credit Card", "Debit Card", "Cash", "MercadoPago", "Transfer"]
pay_status = ["Completed", "Failed", "Pending", "Refunded"]
pay_status_p = [0.90, 0.04, 0.03, 0.03]

payments = []
for _, row in orders_df.iterrows():
    # amount = order_value + delivery_fee (si hay valores)
    ov = row["order_value"] if pd.notna(row["order_value"]) else round(np.random.lognormal(3.15,0.55),2)
    df_fee = row["delivery_fee"] if pd.notna(row["delivery_fee"]) else 3.5
    amount = round(float(ov) + float(df_fee), 2)
    # si cancelado y refunded
    p_status = np.random.choice(pay_status, p=pay_status_p)
    if row["status"] == "Cancelled" and random.random() < 0.75:
        p_status = "Refunded"
    elif row["status"] == "Cancelled":
        p_status = np.random.choice(["Refunded","Failed"], p=[0.8,0.2])
    payments.append({
        "payment_id": f"P{row['order_id'][1:]}",
        "order_id": row["order_id"],
        "customer_id": row["customer_id"],
        "payment_method": np.random.choice(pay_methods, p=[0.30,0.15,0.15,0.30,0.10]),
        "amount": amount,
        "status": p_status,
        "payment_time": row["order_time"] + timedelta(minutes=random.randint(1,10)) if pd.notna(row["order_time"]) else row["order_time"]
    })
payments_df = pd.DataFrame(payments)
# nulls y duplicados payments
payments_df.loc[np.random.choice(payments_df.index, 60, replace=False), "payment_method"] = np.nan
# duplicados pagos 0.2%
payments_df = pd.concat([payments_df, payments_df.sample(50, random_state=7)], ignore_index=True)
payments_df.to_csv(RAW / "payments.csv", index=False)
print(f"  payments.csv: {len(payments_df)} filas")

# --- ratings.csv ---
print("Generando ratings.csv ...")
# Solo órdenes Delivered tienen rating, pero con algunos issues
delivered = orders_df[orders_df["status"]=="Delivered"].copy()
# 85% de delivered tienen rating
rated = delivered.sample(frac=0.85, random_state=42)
ratings = []
for _, row in rated.iterrows():
    # rating inversamente correlacionado con delivery time y distancia
    # calcular delivery_time minutos si existe
    if pd.notna(row["delivery_time"]) and pd.notna(row["order_time"]):
        mins = (row["delivery_time"] - row["order_time"]).total_seconds()/60
        mins = max(5, mins)
    else:
        mins = np.random.normal(28, 10)
    # base rating 5, penalizar por demora
    base = 5.0
    if mins > 45:
        base -= np.random.uniform(0.8, 1.8)
    elif mins > 35:
        base -= np.random.uniform(0.3, 1.0)
    elif mins > 25:
        base -= np.random.uniform(0.0, 0.5)
    base += np.random.normal(0, 0.35)
    rating = int(np.clip(round(base), 1, 5))
    ratings.append({
        "rating_id": f"R{row['order_id'][1:]}",
        "order_id": row["order_id"],
        "customer_id": row["customer_id"],
        "driver_id": row["driver_id"],
        "rating": rating,
        "comment": np.random.choice(["Excelente", "Buen servicio", "Demorado", "Muy bueno", "Regular", np.nan], p=[0.25,0.25,0.15,0.15,0.10,0.10]),
        "rated_at": row["delivery_time"] + timedelta(minutes=random.randint(5, 180)) if pd.notna(row["delivery_time"]) else row["order_time"] + timedelta(hours=2)
    })
ratings_df = pd.DataFrame(ratings)
# Issues ratings
# invalid ratings 0,6,10
inv_r = np.random.choice(ratings_df.index, size=35, replace=False)
ratings_df.loc[inv_r[:12], "rating"] = 6
ratings_df.loc[inv_r[12:22], "rating"] = 0
ratings_df.loc[inv_r[22:], "rating"] = 10
# ratings para órdenes canceladas (inconsistente)
cancelled_ids = orders_df[orders_df["status"]=="Cancelled"]["order_id"].sample(30, random_state=99).tolist()
extra = []
for oid in cancelled_ids:
    row = orders_df[orders_df["order_id"]==oid].iloc[0]
    extra.append({"rating_id": f"R{oid[1:]}X", "order_id": oid, "customer_id": row["customer_id"], "driver_id": row["driver_id"], "rating": random.randint(1,5), "comment": "Rating inválido - orden cancelada", "rated_at": row["order_time"]+timedelta(minutes=30)})
ratings_df = pd.concat([ratings_df, pd.DataFrame(extra)], ignore_index=True)
# duplicados rating
ratings_df = pd.concat([ratings_df, ratings_df.sample(25, random_state=11)], ignore_index=True)
ratings_df.to_csv(RAW / "ratings.csv", index=False)
print(f"  ratings.csv: {len(ratings_df)} filas")
print("\n✓ Datasets generados en data/raw/")
print(f"  Total órdenes (con issues): {len(orders_df)}")
print(f"  Rango: {orders_df['order_time'].min()} a {orders_df['order_time'].max()}")
