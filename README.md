# Mobility & Delivery Analytics

> **Plataforma de Delivery / Mobility — Caso profesional de Data Analytics**
> Optimización operativa basada en datos: demanda, zonas, tiempos, cancelaciones, performance de repartidores y correlación demora ↔ rating.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-6.9-3F4F75?style=flat)
![Dash](https://img.shields.io/badge/Dash-2.18-2397F3?style=flat)
![Status](https://img.shields.io/badge/Status-Complete-10B981?style=flat)
![No ML](https://img.shields.io/badge/ML-No_ML-F59E0B?style=flat)

---

## Business Problem

La empresa necesita optimizar operaciones y responder:

- ¿Cuándo existe mayor demanda? (hora, día, mes)
- ¿Qué zonas tienen mayor demanda y dónde hay cuellos de botella?
- ¿Cuánto tardan los pedidos y dónde existen demoras?
- ¿Cuál es la tasa de cancelación y qué la explica?
- ¿Qué repartidores tienen mejor performance?
- ¿Cómo impactan las demoras en los ratings?
- ¿Cuáles son las horas críticas (pico + demora)?

---

## Stack

| Capa | Herramientas |
|---|---|
| Lenguaje | Python 3.12, pandas 3.0, numpy |
| Visualización | Plotly 6.9 (interactivo), Kaleido (export) |
| Dashboard | Dash 2.18 + dash-bootstrap-components |
| Estadística | scipy, statsmodels (trendline OLS) |
| Datos | CSV sintéticos 12 meses (2024), CABA 15 zonas |

> **No Machine Learning** — análisis descriptivo, operacional y correlacional puro.

---

## Estructura del Proyecto

```
Mobility & Delivery Analytics/
├── data/
│   ├── raw/                  # 6 CSV con issues inyectados (42.170 órdenes)
│   ├── cleaned/              # Datasets limpios post-DQ
│   └── processed/
├── src/
│   ├── generate_data.py      # Generador sintético 12 meses + issues
│   ├── clean_data.py         # Data Quality: detección, reporte y limpieza
│   ├── metrics.py            # KPIs core
│   ├── analysis.py           # Análisis operacional detallado
│   └── visualizations.py     # Plotly: heatmap, distribución, correlaciones
├── dashboard/
│   └── app.py                # Dashboard Operations Overview (Dash)
├── reports/
│   ├── figures/              # 15 HTML interactivos + PNGs
│   ├── metrics.json
│   ├── operational_insights.json
│   ├── data_quality_report.txt
│   ├── data_quality_summary.json
│   └── business_recommendations.md
├── requirements.txt
└── README.md
```

---

## Datasets

| Archivo | Filas (raw → clean) | Descripción | Campos clave |
|---|---|---|---|
| `orders.csv` | 42.170 → 41.807 | Pedidos 2024 | `order_id, customer_id, driver_id, pickup_location, delivery_location, order_time, pickup_time, delivery_time, distance_km, order_value, delivery_fee, status` |
| `customers.csv` | 3.500 | Clientes | `customer_id, zone, segment, signup_date` |
| `drivers.csv` | 180 | Repartidores | `driver_id, vehicle_type, zone_base, rating_avg_historic` |
| `locations.csv` | 15 | Zonas CABA | `zone, lat, lon, is_restaurant_hub, avg_traffic_index` |
| `payments.csv` | 42.220 → 42.000 | Pagos | `payment_id, order_id, payment_method, amount, status` |
| `ratings.csv` | 31.618 → 31.253 | Ratings 1–5 | `rating_id, order_id, driver_id, rating, comment` |

**Período:** 2024-01-01 a 2024-12-31 — 366 días, ~114 órdenes/día promedio.

---

## Data Quality

### Issues Inyectados (realistas, ~3–4% filas)

| Tipo | Cantidad | % |
|---|---|---|
| Duplicados `order_id` | 340 filas | 0.81% |
| Distancias negativas | 85 | 0.20% |
| Distancias absurdas >50 km | 45 | 0.11% |
| `order_value <=0` | 45 | 0.11% |
| `pickup_time < order_time` | 67 | 0.16% |
| `delivery_time < pickup_time` | 52 | 0.12% |
| `Delivered` sin `delivery_time` | 40 | — |
| `Cancelled` con `delivery_time` | 40 | — |
| Ratings fuera 1–5 (0,6,10) | 35 | 0.11% |
| Ratings para órdenes canceladas | 30 | — |

### Limpieza (`src/clean_data.py`)

```
Dedup por order_id keep first → 42.170 → 42.000
Distancias negativas/absurdas → NaN → mediana por zona
order_value <=0 → NaN → mediana por zona
Timestamps inválidos → NaT (67 pickup, 52 delivery corregidos)
Delivered sin delivery_time eliminado (92 filas)
Cancelled con delivery_time → NaT (40)
Delivered sin driver eliminado (101)
Ratings fuera 1–5 eliminados, canceladas eliminadas, dedup por order_id
Resultado: 41.807 órdenes limpias, 31.253 ratings válidos
```

Reportes: `reports/data_quality_report.txt` y `data_quality_summary.json`.

---

## KPIs

| KPI | Valor |
|---|---|
| **Total órdenes** | 41.807 |
| **Delivered / Cancelled / In Transit / Pending** | 36.791 / 3.351 / 1.023 / 642 |
| **Avg Delivery Time** | **27.78 min** (mediana 26m, P90 42m) |
| **Cancellation Rate** | **8.02%** |
| **Avg Distance** | 2.48 km (mediana 2.01 km) |
| **Avg Order Value** | $27.16 |
| **Avg Delivery Fee** | $5.33 |
| **Avg Rating** | **4.70 / 5** |
| **Revenue (delivered)** | $1.195.395 |
| **Órdenes por día** | 114.2 |
| **Órdenes por hora pico** | 5.069 (20h) |
| **Zona top** | Palermo 5.575 (14.9%) |

Cálculo en `src/metrics.py` → `reports/metrics.json`, `zone_metrics.csv`, `driver_performance.csv`.

---

## Operational Analysis

### Demanda por Hora

Picos **11–13h** (almuerzo) y **18–21h** (cena) concentran 65.4% de demanda. Valle 02–06h <1.5% por hora.

**Horas críticas** (pico + demora > media): **12, 13, 19, 20, 21** — tiempo medio 29.3–29.6m vs 27.8m global.

### Demanda por Día

Sábado 20.0% (8.363) > Domingo 14.1% > weekdays ~13.2% c/u. Viernes tiene peor tiempo medio (27.96m).

### Demanda por Zona

Palermo 14.9% → Recoleta 11.7% → Belgrano 10.4% → resto <7.5%. Top 3 = 37% del volumen. Colegiales/Núñez/San Telmo con mayor `delay_rate` (10.7–11.2%).

### Delivery Time

Distribución sesgada a derecha, media 27.8m, P90 42m. 30% de pedidos >30m. Delay concentrado en horas pico.

### Driver Performance

Top: **D0116** (25.7m, 4.73★, 215 entregas) — Bottom: **D0180** (30.2m, 4.59★, 229 entregas). Diferencia 4.5m = impacto directo en rating.

### Rating vs Demora

| Tiempo | Rating | % 5★ |
|---|---|---|
| <20m | 4.92 | 92.2% |
| 20–30m | 4.84 | 84.1% |
| 30–40m | 4.58 | 58.8% |
| 40–50m | 4.08 | 22.6% |
| >50m | 3.69 | 3.7% |

Pérdida **-1.23 puntos** entre extremos. Evidencia más fuerte del proyecto.

Detalles en `src/analysis.py` → `operational_insights.json`, `hour_analysis.csv`, `rating_by_time.csv`.

---

## Correlation Analysis

| Par | Pearson r | Interpretación |
|---|---|---|
| **distance vs delivery_time** | **0.769** | Fuerte positiva — esperable mecánicamente |
| **delivery_time vs rating** | **-0.592** | Fuerte negativa — demora mata rating |
| **distance vs rating** | -0.481 | Moderada negativa (indirecta vía tiempo) |
| **order_value vs rating** | 0.006 | Nula — ticket alto no compensa demora |
| **hour vs cancellation** | -0.17 | Débil — hora no explica cancelación |

> **No se asume causalidad.** Correlación ≠ causalidad. Confusores posibles: zona, tráfico, tipo de comida, clima. Se requieren experimentos A/B para causalidad.

Visualizaciones: `reports/figures/corr_*.html` + `correlation_matrix.html`.

---

## Heatmap — Demanda por Zona y Horario

`reports/figures/heatmap_demand_zone_hour.html` — Plotly interactivo, escala YlOrRd, hover con conteo exacto. Eje X: 0–23h, Eje Y: 15 zonas ordenadas por demanda total. Patrón bimodal almuerzo/cena visible en todas las zonas, con Palermo saturado 12h y 19–20h.

---

## Dashboard — Operations Overview

```bash
pip install -r requirements.txt
python dashboard/app.py
# → http://127.0.0.1:8050
```

**KPIs:** Órdenes, Revenue, Avg Delivery Time, Cancellation Rate, Avg Rating, Distancia media.

**Visualizaciones:**
- Demand Heatmap (zona × hora)
- Orders by Hour (bar + línea cancelación)
- Orders by Zone
- Delivery Time Distribution (hist + media/mediana)
- Driver Performance (scatter tiempo vs rating, size=volumen)
- Cancellation pie + análisis
- Correlation matrix + Rating by Time

Stack: Dash + Bootstrap, responsive, tema claro, paleta Slate/Teal/Violet.

---

## Business Recommendations

Ver `reports/business_recommendations.md` — 5 recomendaciones priorizadas con evidencia, acción, KPI objetivo y roadmap Q1–Q3:

1. **Redistribución de drivers** — pool dinámico a Palermo/Recoleta/Belgrano en picos + refuerzo sábado
2. **Refuerzo de horarios críticos** — turnos partidos 11–14h/18–22h + pre-posicionamiento 11:30/18:30
3. **Optimización de zonas** — batching intra-zona, fee escalonado >3km, asignación por proximidad <1.5km
4. **Mejora de procesos** — SLA honesto por hora, alerta proactiva >35m + cupón, mentoring top drivers
5. **Reducir cancelaciones** — confirmación 2min, penalización cancelación tardía, fix estados inconsistentes

Objetivos: -1.5m en horas críticas, rating 4.70→4.80, cancelación 8.02%→<5.5%.

---

## Cómo Reproducir

```bash
# 1. Instalar
pip install -r requirements.txt

# 2. Generar datos (12 meses, con issues)
python src/generate_data.py

# 3. Data Quality + limpieza
python src/clean_data.py
#   → data/cleaned/*, reports/data_quality_report.txt

# 4. Métricas y análisis
python src/metrics.py
python src/analysis.py
#   → reports/metrics.json, operational_insights.json, zone_metrics.csv …

# 5. Visualizaciones Plotly
python src/visualizations.py
#   → reports/figures/*.html

# 6. Dashboard
python dashboard/app.py
```

---

## Metodología — Por qué No ML

El brief excluye ML deliberadamente: el valor está en **descriptivo + operacional + correlacional** bien ejecutado. Un modelo predictivo ocultaría los insights accionables (heatmap, P90, rating vs demora) bajo una caja negra. Todas las decisiones se toman con estadística descriptiva, segmentación y correlación Pearson con advertencia explícita de no-causalidad.

---

## Autor

Proyecto portfolio — Mobility & Delivery Analytics · 2024 · CABA · 41.807 órdenes · 15 zonas · 180 drivers · 3.500 clientes.

