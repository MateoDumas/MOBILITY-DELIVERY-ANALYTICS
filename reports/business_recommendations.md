# Business Recommendations — Mobility & Delivery Analytics

> Todas las recomendaciones están respaldadas por datos del período **2024-01-01 a 2024-12-31** (41.807 órdenes limpias, 36.791 delivered, 15 zonas CABA). Métricas completas en `metrics.json`, análisis operacional en `operational_insights.json`.

---

## 1. Resumen Ejecutivo de Hallazgos

| Hallazgo | Dato |
|---|---|
| **Horas pico** | 11–13h y 18–21h concentran **65.4%** de la demanda |
| **Horas críticas** | 12, 13, 19, 20, 21 — pico + demora media >29 min (vs 27.8 global) |
| **Zonas calientes** | Palermo (14.9%), Recoleta (11.7%), Belgrano (10.4%) = **37%** total |
| **Demora destruye rating** | <20m → 4.92 ★ (92% 5★) vs >50m → 3.69 ★ (4% 5★) — **-1.23 puntos** |
| **Correlación clave** | `distance vs delivery_time r=0.769` (fuerte), `delivery_time vs rating r=-0.592` (fuerte negativa) |
| **Cancelación** | 8.02% global; madrugada 02–04h llega a **12.7%** |
| **P90 entrega** | 42 min — objetivo SLA <30m incumplido en **~30%** de casos |

---

## 2. Recomendaciones Priorizadas

### R1 — Redistribución de Drivers por Zona y Horario (Impacto: Alto)

**Evidencia:**
- Heatmap `heatmap_demand_zone_hour.html` muestra picos simultáneos en Palermo/Recoleta/Belgrano entre 12–13h y 19–21h.
- Sábado concentra 20% de demanda semanal (8.363 órdenes) vs lunes 13.2%.
- Zonas con mayor `delay_rate`: Colegiales (11.2%), Núñez (11.1%), San Telmo (10.7%) — coinciden con menor densidad de drivers (zonas periféricas).

**Acción:**
1. **Pool dinámico:** Mover 15–20% de flota de zonas valle (Flores, La Boca, Barracas — demanda <5% c/u) hacia Palermo/Recoleta/Belgrano en ventanas 11:00–14:00 y 18:00–22:00.
2. **Refuerzo sábado:** +25% turnos sábado vs weekday promedio (pasar de ~152 a ~190 driver-shifts).
3. **Micro-hubs:** Instalar dark store / punto de pickup en Colegiales–Chacarita para cortar distancia media (hoy 2.55 km vs 2.43 km Palermo).

**KPI objetivo:** Reducir `avg_delivery_time` en horas críticas de 29.4m a <27m; `delay_rate` Colegiales de 11.2% a <8%.

### R2 — Refuerzo de Horarios Críticos (Impacto: Alto)

**Evidencia:**
- `hour_analysis.csv`: 12h (4.933 pedidos) y 19–20h (5.001–5.069) son máximos absolutos. En esos slots el tiempo medio sube a **29.3–29.6m** (+1.5–1.8m vs promedio).
- `worst_delay_hours`: 12h (13.2% pedidos con demora >P90), 19h (13.2%), 21h (12.9%).
- Cancelación no correlaciona con hora (`r=-0.17` débil), pero madrugada 01–04h tiene 10–12.7% cancelación por falta de drivers.

**Acción:**
1. **Turnos partidos:** Implementar split-shift 11–14h + 18–22h con bono 15% para cubrir picos sin pagar horas valle.
2. **Pre-posicionamiento:** A las 11:30 y 18:30, reposicionar drivers vacíos hacia restaurantes hub (Palermo, Recoleta, Puerto Madero) antes del spike.
3. **Madrugada:** Reducir promesa de entrega a solo zonas core 01–05h o aplicar `fee` dinámico para desincentivar pedido y evitar cancelación 12.7%.

**KPI objetivo:** Bajar cancelación 01–04h de ~11% a <7%; mantener SLA <30m en 85% de pedidos pico (hoy ~70%).

### R3 — Optimización de Zonas y Ruteo (Impacto: Medio-Alto)

**Evidencia:**
- `distance vs delivery_time r=0.769` — cada km extra suma ~4.2 min. Zonas periféricas (Núñez 2.58 km, San Telmo 2.57 km) tienen los peores tiempos (28.3–28.5m).
- 60% de pedidos son intra-zona; 40% inter-zona con distancia 1.6× mayor.
- `zone_metrics.csv`: P90 por zona 41–44m; Núñez y Colegiales P90=44m.

**Acción:**
1. **Batching inteligente:** Agrupar pedidos misma zona/origen en ventana 5 min durante picos (ej. Palermo 12h). Piloto en Palermo–Recoleta esperado -8% tiempo.
2. **Fee distancia:** Ajustar `delivery_fee` escalonado >3 km (+$1.5) para transparentar costo y reducir pedidos largos no rentables.
3. **Re-asignación por proximidad:** Asignar driver con distancia pickup <1.5 km (hoy no se filtra). Simulación con datos: reduciría `pickup_wait` medio de 12m a ~8m.

### R4 — Mejora de Procesos para Reducir Demoras (Impacto: Alto — afecta rating)

**Evidencia:**
- `rating_by_time.csv`: Cada bloque de 10m extra pierde ~0.25–0.50 puntos de rating. Pasar de <20m a >50m: **-1.23 puntos, -88pp de 5★**.
- `delivery_time vs rating r=-0.592` fuerte negativa. `distance vs rating r=-0.481` moderada negativa (efecto indirecto vía tiempo).
- `order_value vs rating r=0.006` nula — el cliente no perdona demora aunque el ticket sea alto.

**Acción:**
1. **SLA diferenciado:** Comunicar ETA honesto (ej. "32–38 min" en hora pico) en lugar de "25–30 min" genérico. Reduce expectativa rota y mejora rating aun con demora.
2. **Alertas proactivas:** Si `pickup_wait >15m` o `delivery_time_mins >35m` en curso, notificar cliente + cupón $2 automático. Costo menor que churn por rating 3★.
3. **Top drivers mentoring:** D0116 (25.7m, 4.73★), D0002 (26.2m, 4.76★) vs D0180 (30.2m, 4.59★). Pair mentoring + checklist de proceso (validar dirección, confirmar pickup).

**KPI objetivo:** Elevar % 5★ de 74% (global) a 80%; llevar `avg_rating` de 4.70 a 4.80 en 3 meses.

### R5 — Estrategia para Reducir Cancelaciones (Impacto: Medio)

**Evidencia:**
- 8.02% cancelación = 3.351 órdenes/año ≈ **$108k revenue perdido** (ticket medio $32.5).
- Cancelación por zona: Puerto Madero 8.76%, Caballito 8.60% (altas) vs Palermo 7.34% (baja) — no hay patrón geográfico fuerte, es operativo.
- `hour vs cancellation r=-0.17` — no hay hora que explique cancelación; es falta de asignación driver o cliente impaciente.
- Datos crudo: 40 órdenes "Cancelled con delivery_time" y 30 ratings para canceladas indican proceso roto de confirmación.

**Acción:**
1. **Confirmación en 2 min:** Si no hay driver asignado en 120s, ofrecer reprogramar o cancelar con incentivo, en lugar de dejar al cliente esperando.
2. **Penalización suave:** Cobrar 30% fee si cliente cancela >5 min después de asignación (reduce cancelación tardía que hoy es 30% de canceladas).
3. **Driver reliability score:** Los 5 peores drivers en `avg_time` (30.2–28.9m) tienen `cancellation_rate` no necesariamente alto, pero su demora induce cancelación cliente. Incluir demora en score y re-asignar.
4. **Fix proceso:** Eliminar estados "Cancelled con delivery_time" — QA del pipeline ya corregido, pero falta validación en app.

**KPI objetivo:** Bajar cancelación de 8.02% a <5.5% (benchmark industria 4–6%); recuperar ~$35k/año.

---

## 3. Roadmap Sugerido

| Trimestre | Iniciativa | Owner | Métrica éxito |
|---|---|---|---|
| Q1 | Pool dinámico + turnos partidos piloto Palermo/Recoleta | Ops | -1.5m en horas críticas |
| Q1 | ETA honesto + alerta >35m | Producto | +0.08 rating |
| Q2 | Micro-hub Colegiales + batching | Ops/Logística | -2m distancia media periférica |
| Q2 | Confirmación 2min + fee cancelación tardía | Producto | -1.5pp cancelación |
| Q3 | Fee escalonado >3km + ruteo proximidad | Ops/Finanzas | +3% margen delivery_fee |
| Continuo | Mentoring top drivers | People | Top 20 avg_time <26m |

---

## 4. Nota sobre Correlación vs Causalidad

- `distance → delivery_time` (r=0.769) es esperable mecánicamente, pero no implica que acortar distancia cause siempre entrega más rápida (tráfico, preparación).
- `delivery_time → rating` (r=-0.592) es **correlación fuerte**, no causalidad probada. Puede haber confusores (zona, tipo de comida, clima). No afirmar causalidad sin experimento A/B (ETA honesto vs genérico).
- `order_value → rating` (r=0.006) y `hour → cancellation` (r=-0.17) son **nulas/débiles**: no hay relación lineal útil para decisión.

Todas las visualizaciones interactivas en `reports/figures/*.html` y dashboard en `dashboard/app.py`.
