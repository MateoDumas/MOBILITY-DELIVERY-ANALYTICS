# Mobility & Delivery Analytics

> **Delivery / Mobility Platform — Professional Data Analytics Case Study**
> Data-driven operations optimization: demand, zones, delivery times, cancellations, courier performance, and delay ↔ rating correlation.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-6.9-3F4F75?style=flat)
![Dash](https://img.shields.io/badge/Dash-4.4-2397F3?style=flat)
![Status](https://img.shields.io/badge/Status-Complete-10B981?style=flat)
![No ML](https://img.shields.io/badge/ML-No_ML-F59E0B?style=flat)

![Delivery dashboard with KPIs and a heatmap of demand by zone and hour](docs/dashboard.png)

---

## Business Problem

The company needs to optimize operations and answer:

- When is demand highest? (hour, weekday, month)
- Which zones have the highest demand and where are the bottlenecks?
- How long do deliveries take and where do delays occur?
- What is the cancellation rate and what drives it?
- Which couriers perform best?
- How do delays impact ratings?
- What are the critical hours (peak + delay)?

---

## Stack

| Layer | Tools |
|---|---|
| Language | Python 3.12, pandas 3.0, numpy |
| Visualization | Plotly 6.9 (interactive), Kaleido (export) |
| Dashboard | Dash 4.4 + dash-bootstrap-components |
| Statistics | scipy, statsmodels (OLS trendline) |
| Data | Synthetic CSVs, 12 months (2024), 15 zones — CABA, Buenos Aires |

> **No Machine Learning** — pure descriptive, operational, and correlational analysis.

---

## Project Structure

```
Mobility & Delivery Analytics/
├── data/
│   ├── raw/                  # 6 CSVs with injected issues (42,170 orders)
│   ├── cleaned/              # Clean datasets after DQ
│   └── processed/
├── src/
│   ├── generate_data.py      # Synthetic generator (12 months + quality issues)
│   ├── clean_data.py         # Data Quality: detection, report & cleaning
│   ├── metrics.py            # Core KPIs
│   ├── analysis.py           # Operational deep-dive
│   └── visualizations.py     # Plotly: heatmap, distributions, correlations
├── dashboard/
│   └── app.py                # Operations Overview Dashboard (Dash)
├── reports/
│   ├── figures/              # 15 interactive HTML + PNGs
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

| File | Rows (raw → clean) | Description | Key Fields |
|---|---|---|---|
| `orders.csv` | 42,170 → 41,807 | Orders 2024 | `order_id, customer_id, driver_id, pickup_location, delivery_location, order_time, pickup_time, delivery_time, distance_km, order_value, delivery_fee, status` |
| `customers.csv` | 3,500 | Customers | `customer_id, zone, segment, signup_date` |
| `drivers.csv` | 180 | Couriers | `driver_id, vehicle_type, zone_base, rating_avg_historic` |
| `locations.csv` | 15 | CABA zones | `zone, lat, lon, is_restaurant_hub, avg_traffic_index` |
| `payments.csv` | 42,220 → 42,000 | Payments | `payment_id, order_id, payment_method, amount, status` |
| `ratings.csv` | 31,618 → 31,253 | Ratings 1–5 | `rating_id, order_id, driver_id, rating, comment` |

**Period:** 2024-01-01 to 2024-12-31 — 366 days, ~114 orders/day avg.

---

## Data Quality

### Injected Issues (realistic, ~3–4% of rows)

| Issue | Count | % |
|---|---|---|
| Duplicate `order_id` | 340 rows | 0.81% |
| Negative distances | 85 | 0.20% |
| Absurd distances >50 km | 45 | 0.11% |
| `order_value <=0` | 45 | 0.11% |
| `pickup_time < order_time` | 67 | 0.16% |
| `delivery_time < pickup_time` | 52 | 0.12% |
| `Delivered` without `delivery_time` | 40 | — |
| `Cancelled` with `delivery_time` | 40 | — |
| Ratings outside 1–5 (0,6,10) | 35 | 0.11% |
| Ratings for cancelled orders | 30 | — |

### Cleaning (`src/clean_data.py`)

```
Dedup by order_id keep first → 42,170 → 42,000
Negative/absurd distances → NaN → median by zone
order_value <=0 → NaN → median by zone
Invalid timestamps → NaT (67 pickup, 52 delivery fixed)
Delivered without delivery_time removed (92 rows)
Cancelled with delivery_time → NaT (40)
Delivered without driver removed (101)
Ratings outside 1–5 removed, cancelled orders removed, dedup by order_id
Result: 41,807 clean orders, 31,253 valid ratings
```

Reports: `reports/data_quality_report.txt` and `data_quality_summary.json`.

---

## KPIs

| KPI | Value |
|---|---|
| **Total orders** | 41,807 |
| **Delivered / Cancelled / In Transit / Pending** | 36,791 / 3,351 / 1,023 / 642 |
| **Avg Delivery Time** | **27.78 min** (median 26m, P90 42m) |
| **Cancellation Rate** | **8.02%** |
| **Avg Distance** | 2.48 km (median 2.01 km) |
| **Avg Order Value** | $27.16 |
| **Avg Delivery Fee** | $5.33 |
| **Avg Rating** | **4.70 / 5** |
| **Revenue (delivered)** | $1,195,395 |
| **Orders per day** | 114.2 |
| **Peak hour orders** | 5,069 (8 PM) |
| **Top zone** | Palermo — 5,575 (14.9%) |

Computed in `src/metrics.py` → `reports/metrics.json`, `zone_metrics.csv`, `driver_performance.csv`.

---

## Operational Analysis

### Demand by Hour

Peaks **11 AM–1 PM** (lunch) and **6–9 PM** (dinner) = 65.4% of demand. Trough 2–6 AM <1.5% per hour.

**Critical hours** (peak + delay > avg): **12, 13, 19, 20, 21** — avg time 29.3–29.6m vs 27.8m global.

### Demand by Weekday

Saturday 20.0% (8,363) > Sunday 14.1% > weekdays ~13.2% each. Friday has worst avg time (27.96m).

### Demand by Zone

Palermo 14.9% → Recoleta 11.7% → Belgrano 10.4% → rest <7.5%. Top 3 = 37% of volume. Colegiales/Núñez/San Telmo highest `delay_rate` (10.7–11.2%).

### Delivery Time

Right-skewed, mean 27.8m, P90 42m. 30% of orders >30m. Delay concentrated in peak hours.

### Courier Performance

Top: **D0116** (25.7m, 4.73★, 215 deliveries) — Bottom: **D0180** (30.2m, 4.59★, 229 deliveries). Gap 4.5m = direct rating impact.

### Rating vs Delay

| Time | Rating | % 5★ |
|---|---|---|
| <20m | 4.92 | 92.2% |
| 20–30m | 4.84 | 84.1% |
| 30–40m | 4.58 | 58.8% |
| 40–50m | 4.08 | 22.6% |
| >50m | 3.69 | 3.7% |

Drop **-1.23 points** between extremes. Strongest finding in the project.

Details in `src/analysis.py` → `operational_insights.json`, `hour_analysis.csv`, `rating_by_time.csv`.

---

## Correlation Analysis

| Pair | Pearson r | Interpretation |
|---|---|---|
| **distance vs delivery_time** | **0.769** | Strong positive — mechanically expected |
| **delivery_time vs rating** | **-0.592** | Strong negative — delay kills rating |
| **distance vs rating** | -0.481 | Moderate negative (indirect via time) |
| **order_value vs rating** | 0.006 | None — high ticket doesn't offset delay |
| **hour vs cancellation** | -0.17 | Weak — hour doesn't explain cancellations |

> **Correlation ≠ causation.** Confounders: zone, traffic, food type, weather. A/B tests required for causality.

Visuals: `reports/figures/corr_*.html` + `correlation_matrix.html`.

---

## Heatmap — Demand by Zone & Hour

`reports/figures/heatmap_demand_zone_hour.html` — interactive Plotly, YlOrRd scale, hover with exact counts. X: 0–23h, Y: 15 zones sorted by total demand. Bimodal lunch/dinner pattern visible across zones, Palermo saturated at 12 PM and 7–8 PM.

---

## Dashboard — Operations Overview

```bash
pip install -r requirements.txt
python dashboard/app.py
# → http://127.0.0.1:8050
```

**KPIs:** Orders, Revenue, Avg Delivery Time, Cancellation Rate, Avg Rating, Avg Distance.

**Visuals:**
- Demand Heatmap (zone × hour)
- Orders by Hour (bar + cancellation line)
- Orders by Zone
- Delivery Time Distribution (hist + mean/median)
- Courier Performance (scatter time vs rating, size=volume)
- Cancellation pie + analysis
- Correlation matrix + Rating by Time

Stack: Dash + Bootstrap, responsive, light theme, Slate/Teal/Violet palette.

---

## Business Recommendations

See `reports/business_recommendations.md` — 5 prioritized, data-backed recommendations with action, target KPI, and Q1–Q3 roadmap:

1. **Courier reallocation** — dynamic pool to Palermo/Recoleta/Belgrano at peaks + Saturday boost
2. **Critical hours staffing** — split shifts 11 AM–2 PM / 6–10 PM + pre-positioning at 11:30 AM / 6:30 PM
3. **Zone optimization** — intra-zone batching, tiered fee >3 km, proximity assignment <1.5 km
4. **Process improvement** — honest ETA by hour, proactive alert >35m + coupon, top courier mentoring
5. **Reduce cancellations** — 2-min confirmation, late-cancellation penalty, fix inconsistent states

Targets: -1.5m in critical hours, rating 4.70→4.80, cancellations 8.02%→<5.5%.

---

## Reproducibility

```bash
# 1. Install
pip install -r requirements.txt

# 2. Generate data (12 months, with issues)
python src/generate_data.py

# 3. Data Quality + cleaning
python src/clean_data.py
#   → data/cleaned/*, reports/data_quality_report.txt

# 4. Metrics & analysis
python src/metrics.py
python src/analysis.py
#   → reports/metrics.json, operational_insights.json, zone_metrics.csv …

# 5. Plotly visuals
python src/visualizations.py
#   → reports/figures/*.html

# 6. Dashboard
python dashboard/app.py
```

---

## Methodology — Why No ML

The brief excludes ML on purpose: value lies in **well-executed descriptive + operational + correlational** analysis. A predictive model would hide actionable insights (heatmap, P90, rating vs delay) behind a black box. All decisions use descriptive stats, segmentation, and Pearson correlation with explicit non-causality disclaimer.

---

## Author

Portfolio project — Mobility & Delivery Analytics · 2024 · CABA · 41,807 orders · 15 zones · 180 couriers · 3,500 customers.
