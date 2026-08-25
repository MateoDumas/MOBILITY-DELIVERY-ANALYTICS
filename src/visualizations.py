"""
Mobility & Delivery Analytics - Visualizaciones Plotly
Genera HTMLs interactivos + PNGs para reporte
"""
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

CLEANED = Path(__file__).parent.parent / "data" / "cleaned"
REPORTS = Path(__file__).parent.parent / "reports"
FIGS = REPORTS / "figures"
FIGS.mkdir(parents=True, exist_ok=True)

orders = pd.read_csv(CLEANED / "orders_clean.csv", parse_dates=["order_time","pickup_time","delivery_time"])
ratings = pd.read_csv(CLEANED / "ratings_clean.csv")
# Paleta
COLORS = {
    "primary": "#0F172A",
    "accent": "#06B6D4",
    "accent2": "#8B5CF6",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "muted": "#64748B"
}

# 1. HEATMAP Demanda por Zona y Horario
heatmap_data = orders.groupby(["delivery_location","order_hour"]).size().reset_index(name="orders")
heatmap_pivot = heatmap_data.pivot(index="delivery_location", columns="order_hour", values="orders").fillna(0)
# ordenar zonas por total demanda
zone_order = orders["delivery_location"].value_counts().index.tolist()
heatmap_pivot = heatmap_pivot.reindex(zone_order)

fig_heat = go.Figure(data=go.Heatmap(
    z=heatmap_pivot.values,
    x=heatmap_pivot.columns,
    y=heatmap_pivot.index,
    colorscale="YlOrRd",
    hovertemplate="Zona: %{y}<br>Hora: %{x}:00<br>Pedidos: %{z}<extra></extra>",
    colorbar=dict(title="Pedidos")
))
fig_heat.update_layout(
    title="Demanda por Zona y Horario (2024)",
    xaxis_title="Hora del día",
    yaxis_title="Zona (delivery)",
    template="plotly_white",
    height=520
)
fig_heat.write_html(str(FIGS / "heatmap_demand_zone_hour.html"))
try: fig_heat.write_image(str(FIGS / "heatmap_demand_zone_hour.png"), width=1100, height=600, scale=2)
except: pass
print("Heatmap guardado")

# 2. Orders by Hour (bar + line cancellation)
hour_g = orders.groupby("order_hour").agg(total=("order_id","count"), cancelled=("status", lambda x:(x=="Cancelled").sum())).reset_index()
hour_g["cancel_rate"] = hour_g["cancelled"]/hour_g["total"]*100
fig_hour = make_subplots(specs=[[{"secondary_y": True}]])
fig_hour.add_trace(go.Bar(x=hour_g["order_hour"], y=hour_g["total"], name="Pedidos", marker_color=COLORS["accent"], opacity=0.85), secondary_y=False)
fig_hour.add_trace(go.Scatter(x=hour_g["order_hour"], y=hour_g["cancel_rate"], name="Tasa cancelación %", mode="lines+markers", line=dict(color=COLORS["danger"], width=3), marker=dict(size=8)), secondary_y=True)
fig_hour.update_layout(title="Demanda por Hora y Tasa de Cancelación", template="plotly_white", height=420, legend=dict(orientation="h", y=1.08), bargap=0.2)
fig_hour.update_xaxes(title="Hora", dtick=1)
fig_hour.update_yaxes(title="Pedidos", secondary_y=False)
fig_hour.update_yaxes(title="Cancelación %", secondary_y=True)
fig_hour.write_html(str(FIGS / "orders_by_hour.html"))
try: fig_hour.write_image(str(FIGS / "orders_by_hour.png"), width=1000, height=500, scale=2)
except: pass

# 3. Orders by Zone (pickup vs delivery)
zone_counts = orders["delivery_location"].value_counts().reset_index()
zone_counts.columns = ["zone","orders"]
fig_zone = px.bar(zone_counts, x="zone", y="orders", color="orders", color_continuous_scale="Teal", title="Pedidos por Zona (Delivery)")
fig_zone.update_layout(template="plotly_white", height=420, xaxis_tickangle=-30)
fig_zone.write_html(str(FIGS / "orders_by_zone.html"))
try: fig_zone.write_image(str(FIGS / "orders_by_zone.png"), width=1000, height=500, scale=2)
except: pass

# 4. Orders by Weekday
wd_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
wd = orders["order_weekday"].value_counts().reindex(wd_order).reset_index()
wd.columns = ["weekday","orders"]
wd["weekday_es"] = wd["weekday"].map({"Monday":"Lun","Tuesday":"Mar","Wednesday":"Mié","Thursday":"Jue","Friday":"Vie","Saturday":"Sáb","Sunday":"Dom"})
fig_wd = px.bar(wd, x="weekday_es", y="orders", color="orders", color_continuous_scale="Blues", title="Demanda por Día de la Semana")
fig_wd.update_layout(template="plotly_white", height=400)
fig_wd.write_html(str(FIGS / "orders_by_weekday.html"))
try: fig_wd.write_image(str(FIGS / "orders_by_weekday.png"), width=800, height=450, scale=2)
except: pass

# 5. Orders by Month
month_g = orders.groupby("order_month").size().reset_index(name="orders")
fig_month = px.bar(month_g, x="order_month", y="orders", title="Pedidos por Mes (2024)", color="orders", color_continuous_scale="Purpor")
fig_month.update_layout(template="plotly_white", height=400)
fig_month.write_html(str(FIGS / "orders_by_month.html"))

# 6. Delivery Time Distribution (histogram)
delivered = orders[orders["status"]=="Delivered"]
fig_dist = px.histogram(delivered, x="delivery_time_mins", nbins=40, title="Distribución de Tiempo de Entrega (Delivered)", color_discrete_sequence=[COLORS["accent2"]])
fig_dist.add_vline(x=delivered["delivery_time_mins"].mean(), line_dash="dash", line_color=COLORS["danger"], annotation_text=f"Media {delivered['delivery_time_mins'].mean():.1f}m")
fig_dist.add_vline(x=delivered["delivery_time_mins"].median(), line_dash="dot", line_color=COLORS["success"], annotation_text=f"Mediana {delivered['delivery_time_mins'].median():.0f}m")
fig_dist.update_layout(template="plotly_white", height=400, xaxis_title="Minutos (order -> delivery)", yaxis_title="Frecuencia")
fig_dist.write_html(str(FIGS / "delivery_time_dist.html"))
try: fig_dist.write_image(str(FIGS / "delivery_time_dist.png"), width=900, height=500, scale=2)
except: pass

# 7. Driver Performance (top 20)
driver_perf = pd.read_csv(REPORTS / "driver_performance.csv")
top20 = driver_perf.nlargest(20, "orders_delivered")
fig_driver = px.scatter(top20, x="avg_delivery_time", y="avg_rating", size="orders_delivered", color="orders_delivered", hover_name="driver_id", hover_data={"avg_delivery_time":":.1f","avg_rating":":.2f","orders_delivered":True}, title="Performance de Drivers (Top 20 por volumen) - Tiempo vs Rating", color_continuous_scale="Viridis")
fig_driver.update_layout(template="plotly_white", height=500, xaxis_title="Tiempo medio entrega (min)", yaxis_title="Rating medio")
fig_driver.write_html(str(FIGS / "driver_performance.html"))
try: fig_driver.write_image(str(FIGS / "driver_performance.png"), width=1000, height=550, scale=2)
except: pass

# 8. Cancellation Analysis - donut + by hour
fig_cancel = px.pie(orders, names="status", hole=0.55, color_discrete_sequence=[COLORS["success"], COLORS["danger"], COLORS["warning"], COLORS["muted"]], title="Distribución por Estado del Pedido")
fig_cancel.write_html(str(FIGS / "cancellation_pie.html"))
try: fig_cancel.write_image(str(FIGS / "cancellation_pie.png"), width=600, height=500, scale=2)
except: pass

# 9. CORRELATION - 4 scatter + correlation matrix
corr_data = delivered[["distance_km","delivery_time_mins","order_value"]].copy()
corr_data["rating"] = delivered["order_id"].map(ratings.set_index("order_id")["rating"])
corr_data = corr_data.dropna(subset=["rating"])

# Correlation matrix heatmap
corr_mat = corr_data.corr(numeric_only=True)
fig_corr_mat = go.Figure(data=go.Heatmap(z=corr_mat.values, x=corr_mat.columns, y=corr_mat.columns, colorscale="RdBu", zmid=0, text=np.round(corr_mat.values,2), texttemplate="%{text}", hovertemplate="%{x} vs %{y}: %{z:.3f}<extra></extra>"))
fig_corr_mat.update_layout(title="Matriz de Correlación (Pearson)", template="plotly_white", height=450)
fig_corr_mat.write_html(str(FIGS / "correlation_matrix.html"))
try: fig_corr_mat.write_image(str(FIGS / "correlation_matrix.png"), width=600, height=550, scale=2)
except: pass

# Scatter: distance vs delivery time
fig_sc1 = px.scatter(corr_data.sample(min(6000, len(corr_data)), random_state=42), x="distance_km", y="delivery_time_mins", opacity=0.35, trendline="ols", trendline_color_override=COLORS["danger"], title=f"Distancia vs Tiempo de Entrega (r={corr_data['distance_km'].corr(corr_data['delivery_time_mins']):.3f})", labels={"distance_km":"Distancia (km)","delivery_time_mins":"Tiempo entrega (min)"}, color_discrete_sequence=[COLORS["accent"]])
fig_sc1.update_layout(template="plotly_white", height=450)
fig_sc1.write_html(str(FIGS / "corr_distance_time.html"))

fig_sc2 = px.scatter(corr_data.sample(min(6000, len(corr_data)), random_state=7), x="delivery_time_mins", y="rating", opacity=0.35, trendline="ols", trendline_color_override=COLORS["danger"], title=f"Tiempo Entrega vs Rating (r={corr_data['delivery_time_mins'].corr(corr_data['rating']):.3f}) — correlación fuerte negativa", labels={"delivery_time_mins":"Tiempo entrega (min)","rating":"Rating"}, color_discrete_sequence=[COLORS["warning"]])
fig_sc2.update_layout(template="plotly_white", height=450)
fig_sc2.write_html(str(FIGS / "corr_time_rating.html"))

fig_sc3 = px.scatter(corr_data.sample(min(6000, len(corr_data)), random_state=11), x="order_value", y="rating", opacity=0.35, trendline="ols", trendline_color_override=COLORS["danger"], title=f"Valor Pedido vs Rating (r={corr_data['order_value'].corr(corr_data['rating']):.3f}) — sin correlación relevante", labels={"order_value":"Valor pedido ($)"}, color_discrete_sequence=[COLORS["success"]])
fig_sc3.update_layout(template="plotly_white", height=450)
fig_sc3.write_html(str(FIGS / "corr_value_rating.html"))

# Hour vs cancellation scatter
hour_cancel = pd.read_csv(REPORTS / "hour_cancellation.csv")
# es una serie con header
if "order_hour" not in hour_cancel.columns:
    hour_cancel = pd.read_csv(REPORTS / "hour_cancellation.csv")
    # reconstruir si es series
    try:
        hour_cancel.columns = ["order_hour","cancel_rate"]
    except:
        pass
# Si no se pudo, recalcular
try:
    assert "order_hour" in hour_cancel.columns and "cancel_rate" in hour_cancel.columns
except:
    hc = orders.groupby("order_hour").apply(lambda g: (g["status"]=="Cancelled").mean(), include_groups=False).reset_index()
    hc.columns = ["order_hour","cancel_rate"]
    hour_cancel = hc

fig_sc4 = px.scatter(hour_cancel, x="order_hour", y="cancel_rate", size=[10]*len(hour_cancel), trendline="ols", trendline_color_override=COLORS["danger"], title=f"Hora del Día vs Tasa Cancelación (r={hour_cancel['order_hour'].corr(hour_cancel['cancel_rate']):.3f}) — correlación débil", labels={"order_hour":"Hora","cancel_rate":"Tasa cancelación"}, color_discrete_sequence=[COLORS["danger"]])
fig_sc4.update_layout(template="plotly_white", height=450)
fig_sc4.write_html(str(FIGS / "corr_hour_cancellation.html"))

# 10. Boxplot delivery time por zona
fig_box = px.box(delivered, x="delivery_location", y="delivery_time_mins", color="delivery_location", title="Tiempo de Entrega por Zona (distribución)")
fig_box.update_layout(template="plotly_white", height=500, xaxis_tickangle=-30, showlegend=False)
fig_box.write_html(str(FIGS / "box_delivery_by_zone.html"))

# 11. Rating vs delivery time bins
rating_by_time = pd.read_csv(REPORTS / "rating_by_time.csv")
fig_rating_time = px.bar(rating_by_time, x="time_bin", y="avg_rating", color="avg_rating", color_continuous_scale="RdYlGn", title="Rating Promedio según Tiempo de Entrega", text="avg_rating")
fig_rating_time.update_traces(texttemplate="%{text:.2f}", textposition="outside")
fig_rating_time.update_layout(template="plotly_white", height=450, yaxis=dict(range=[3,5.2]))
fig_rating_time.write_html(str(FIGS / "rating_by_time.html"))

print("Visualizaciones generadas en reports/figures/")
for p in sorted(FIGS.glob("*.html")):
    print(f"  {p.name}")
