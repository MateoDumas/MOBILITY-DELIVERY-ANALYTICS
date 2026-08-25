"""
Mobility & Delivery Analytics - Dashboard Interactivo
Operations Overview | Plotly Dash + Bootstrap
"""
import pandas as pd
import numpy as np
import json
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import dash
from dash import dcc, html, dash_table
import dash_bootstrap_components as dbc

BASE = Path(__file__).parent.parent
CLEANED = BASE / "data" / "cleaned"
REPORTS = BASE / "reports"

# Load data
orders = pd.read_csv(CLEANED / "orders_clean.csv", parse_dates=["order_time","pickup_time","delivery_time"])
ratings = pd.read_csv(CLEANED / "ratings_clean.csv")
with open(REPORTS / "metrics.json", encoding="utf-8") as f:
    metrics = json.load(f)
with open(REPORTS / "operational_insights.json", encoding="utf-8") as f:
    insights = json.load(f)

COLORS = {"primary":"#0F172A","accent":"#06B6D4","accent2":"#8B5CF6","success":"#10B981","warning":"#F59E0B","danger":"#EF4444","muted":"#64748B","bg":"#F8FAFC"}

# Precompute figures for reuse
def fig_heatmap():
    hd = orders.groupby(["delivery_location","order_hour"]).size().reset_index(name="orders")
    pivot = hd.pivot(index="delivery_location", columns="order_hour", values="orders").fillna(0)
    zone_order = orders["delivery_location"].value_counts().index.tolist()
    pivot = pivot.reindex(zone_order)
    fig = go.Figure(data=go.Heatmap(z=pivot.values, x=pivot.columns, y=pivot.index, colorscale="YlOrRd", hovertemplate="Zona: %{y}<br>Hora: %{x}:00<br>Pedidos: %{z}<extra></extra>", colorbar=dict(title="Pedidos")))
    fig.update_layout(title="Demanda por Zona y Horario", xaxis_title="Hora", yaxis_title="Zona", template="plotly_white", height=460, margin=dict(l=120, r=20, t=50, b=40))
    return fig

def fig_hour():
    hg = orders.groupby("order_hour").agg(total=("order_id","count"), cancelled=("status", lambda x:(x=="Cancelled").sum())).reset_index()
    hg["cancel_rate"] = hg["cancelled"]/hg["total"]*100
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=hg["order_hour"], y=hg["total"], name="Pedidos", marker_color="#06B6D4", opacity=0.85), secondary_y=False)
    fig.add_trace(go.Scatter(x=hg["order_hour"], y=hg["cancel_rate"], name="Cancelación %", mode="lines+markers", line=dict(color="#EF4444", width=3), marker=dict(size=7)), secondary_y=True)
    fig.update_layout(template="plotly_white", height=380, title="Pedidos y Cancelación por Hora", legend=dict(orientation="h", y=1.08), margin=dict(t=50,b=40), bargap=0.2)
    fig.update_xaxes(title="Hora", dtick=1)
    fig.update_yaxes(title="Pedidos", secondary_y=False)
    fig.update_yaxes(title="Cancelación %", secondary_y=True)
    return fig

def fig_zone():
    zc = orders["delivery_location"].value_counts().reset_index()
    zc.columns=["zone","orders"]
    fig = px.bar(zc, x="zone", y="orders", color="orders", color_continuous_scale="Teal", title="Pedidos por Zona (Delivery)")
    fig.update_layout(template="plotly_white", height=380, xaxis_tickangle=-30, margin=dict(t=50,b=80))
    return fig

def fig_delivery_dist():
    delivered = orders[orders["status"]=="Delivered"]
    fig = px.histogram(delivered, x="delivery_time_mins", nbins=40, title="Distribución Tiempo de Entrega", color_discrete_sequence=["#8B5CF6"])
    fig.add_vline(x=delivered["delivery_time_mins"].mean(), line_dash="dash", line_color="#EF4444", annotation_text=f"Media {delivered['delivery_time_mins'].mean():.1f}m")
    fig.add_vline(x=delivered["delivery_time_mins"].median(), line_dash="dot", line_color="#10B981", annotation_text=f"Mediana {delivered['delivery_time_mins'].median():.0f}m")
    fig.update_layout(template="plotly_white", height=380, xaxis_title="Minutos", yaxis_title="Frecuencia")
    return fig

def fig_driver():
    df = pd.read_csv(REPORTS / "driver_performance.csv")
    top20 = df.nlargest(20, "orders_delivered")
    fig = px.scatter(top20, x="avg_delivery_time", y="avg_rating", size="orders_delivered", color="orders_delivered", hover_name="driver_id", title="Driver Performance (Top 20 por volumen)", color_continuous_scale="Viridis", hover_data={"avg_delivery_time":":.1f","avg_rating":":.2f","orders_delivered":True})
    fig.update_layout(template="plotly_white", height=400, xaxis_title="Tiempo medio (min)", yaxis_title="Rating medio")
    return fig

def fig_cancel():
    fig = px.pie(orders, names="status", hole=0.55, color_discrete_sequence=["#10B981","#EF4444","#F59E0B","#64748B"], title="Estados de Pedido")
    fig.update_layout(height=360)
    return fig

def fig_corr_matrix():
    delivered = orders[orders["status"]=="Delivered"]
    corr_data = delivered[["distance_km","delivery_time_mins","order_value"]].copy()
    corr_data["rating"] = delivered["order_id"].map(ratings.set_index("order_id")["rating"])
    corr_data = corr_data.dropna(subset=["rating"])
    corr_mat = corr_data.corr(numeric_only=True)
    fig = go.Figure(data=go.Heatmap(z=corr_mat.values, x=corr_mat.columns, y=corr_mat.columns, colorscale="RdBu", zmid=0, text=np.round(corr_mat.values,2), texttemplate="%{text}"))
    fig.update_layout(title="Matriz de Correlación (Pearson)", template="plotly_white", height=380)
    return fig

def fig_rating_time():
    rbt = pd.read_csv(REPORTS / "rating_by_time.csv")
    fig = px.bar(rbt, x="time_bin", y="avg_rating", color="avg_rating", color_continuous_scale="RdYlGn", title="Rating vs Tiempo de Entrega", text="avg_rating")
    fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
    fig.update_layout(template="plotly_white", height=360, yaxis=dict(range=[3,5.3]))
    return fig

# Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.FONT_AWESOME], title="Mobility & Delivery Analytics", suppress_callback_exceptions=True)
server = app.server

k = metrics["kpis"]

# KPI cards
def kpi_card(title, value, subtitle, icon, color):
    return dbc.Card([
        dbc.CardBody([
            html.Div([
                html.Div(html.I(className=f"fa {icon}", style={"fontSize":"1.6rem", "color":color}), style={"width":"44px","height":"44px","background":f"{color}18","borderRadius":"10px","display":"flex","alignItems":"center","justifyContent":"center"}),
                html.Div([
                    html.Div(title, style={"fontSize":"0.72rem","color":"#64748B","textTransform":"uppercase","letterSpacing":"0.06em","fontWeight":"600"}),
                    html.Div(value, style={"fontSize":"1.55rem","fontWeight":"800","color":"#0F172A","lineHeight":"1.2"}),
                    html.Div(subtitle, style={"fontSize":"0.75rem","color":"#94A3B8"})
                ], style={"marginLeft":"12px"})
            ], style={"display":"flex","alignItems":"center"})
        ])
    ], style={"border":"1px solid #E2E8F0","borderRadius":"14px","boxShadow":"0 1px 3px rgba(0,0,0,0.06)"}, className="h-100")

# Layout
app.layout = html.Div([
    # Header
    html.Div([
        html.Div([
            html.Div([
                html.Div("◉", style={"fontSize":"1.2rem", "color":"#06B6D4"}),
                html.Span("Mobility & Delivery", style={"fontWeight":"800","fontSize":"1.15rem","color":"#0F172A"}),
                html.Span(" Analytics", style={"fontWeight":"400","fontSize":"1.15rem","color":"#64748B"}),
            ], style={"display":"flex","alignItems":"center","gap":"8px"}),
            html.Div("Operations Overview  •  2024  •  12 meses  •  CABA", style={"fontSize":"0.78rem","color":"#94A3B8","marginTop":"2px"})
        ]),
        html.Div([
            html.Span(f"{metrics['total_orders']:,} órdenes", style={"background":"#0F172A","color":"white","padding":"6px 12px","borderRadius":"20px","fontSize":"0.75rem","fontWeight":"600"}),
            html.Span(f"Avg Rating {k['avg_rating']}", style={"background":"#FEF3C7","color":"#92400E","padding":"6px 12px","borderRadius":"20px","fontSize":"0.75rem","fontWeight":"700","marginLeft":"8px"}),
        ])
    ], style={"display":"flex","justifyContent":"space-between","alignItems":"center","padding":"16px 24px","background":"white","borderBottom":"1px solid #E2E8F0","position":"sticky","top":"0","zIndex":"100"}),

    html.Div([
        # KPIs
        dbc.Row([
            dbc.Col(kpi_card("Total Órdenes", f"{metrics['total_orders']:,}", f"{metrics['delivered']:,} entregadas", "fa-shopping-bag", "#0F172A"), md=2),
            dbc.Col(kpi_card("Revenue", f"${k['total_revenue_delivered']:,.0f}", f"Ticket ${k['avg_order_value']} + fee ${k['avg_delivery_fee']}", "fa-dollar-sign", "#10B981"), md=2),
            dbc.Col(kpi_card("Tiempo Medio", f"{k['avg_delivery_time_mins']} min", f"Mediana {k['median_delivery_time_mins']}m • P90 {k['p90_delivery_time_mins']}m", "fa-clock", "#8B5CF6"), md=2),
            dbc.Col(kpi_card("Cancelación", f"{k['cancellation_rate_pct']}%", f"{metrics['cancelled']:,} canceladas", "fa-times-circle", "#EF4444"), md=2),
            dbc.Col(kpi_card("Rating Medio", f"{k['avg_rating']} / 5", f"{len(ratings):,} ratings", "fa-star", "#F59E0B"), md=2),
            dbc.Col(kpi_card("Distancia Media", f"{k['avg_distance_km']} km", f"Mediana {k['median_distance_km']} km", "fa-route", "#06B6D4"), md=2),
        ], className="g-3 mb-4"),

        # Row 2: Heatmap (full width)
        dbc.Card([
            dbc.CardBody(dcc.Graph(figure=fig_heatmap(), config={"displayModeBar":False}))
        ], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}, className="mb-4"),

        # Row 3: hour + zone
        dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_hour(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=7),
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_zone(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=5),
        ], className="g-3 mb-4"),

        # Row 4: delivery dist + cancellation
        dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_delivery_dist(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=8),
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_cancel(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=4),
        ], className="g-3 mb-4"),

        # Row 5: driver + correlation + rating
        dbc.Row([
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_driver(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=6),
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_corr_matrix(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=3),
            dbc.Col(dbc.Card([dbc.CardBody(dcc.Graph(figure=fig_rating_time(), config={"displayModeBar":False}))], style={"border":"1px solid #E2E8F0","borderRadius":"14px"}), md=3),
        ], className="g-3 mb-4"),

        # Insights banner
        dbc.Card([
            dbc.CardBody([
                html.H6("Insights Clave", style={"fontWeight":"800","color":"#0F172A"}),
                dbc.Row([
                    dbc.Col(html.Div([
                        html.Div("Horas Pico", style={"fontSize":"0.70rem","color":"#64748B","fontWeight":"700","textTransform":"uppercase"}),
                        html.Div(", ".join([f"{h}:00" for h in insights["peak_hours"]]), style={"fontWeight":"700","color":"#0F172A"}),
                        html.Div("Horas críticas (pico+demora): " + ", ".join([f"{h}:00" for h in insights["critical_hours_high_delay"]]), style={"fontSize":"0.78rem","color":"#EF4444","marginTop":"4px"})
                    ]), md=4),
                    dbc.Col(html.Div([
                        html.Div("Correlación Fuerte", style={"fontSize":"0.70rem","color":"#64748B","fontWeight":"700","textTransform":"uppercase"}),
                        html.Div(f"Distancia ↔ Tiempo: r={metrics['correlations_pearson']['distance_vs_delivery_time']:.3f}", style={"fontSize":"0.85rem"}),
                        html.Div(f"Tiempo ↔ Rating: r={metrics['correlations_pearson']['delivery_time_vs_rating']:.3f} (a más demora, peor rating)", style={"fontSize":"0.85rem","color":"#DC2626","fontWeight":"600"}),
                        html.Div(f"Valor ↔ Rating: r={metrics['correlations_pearson']['order_value_vs_rating']:.3f} (sin relación)", style={"fontSize":"0.78rem","color":"#64748B"})
                    ]), md=4),
                    dbc.Col(html.Div([
                        html.Div("Impacto Demora en Rating", style={"fontSize":"0.70rem","color":"#64748B","fontWeight":"700","textTransform":"uppercase"}),
                        html.Div(" <20m → 4.92 ★ (92% 5★)  |  >50m → 3.69 ★ (4% 5★)", style={"fontSize":"0.78rem","fontWeight":"600"}),
                        html.Div("Pérdida de 1.23 puntos = churn risk", style={"fontSize":"0.78rem","color":"#92400E"})
                    ]), md=4),
                ])
            ])
        ], style={"border":"1px solid #E2E8F0","borderRadius":"14px","background":"#FFFBEB"}, className="mb-4"),

        # Footer
        html.Div([
            html.Span("Mobility & Delivery Analytics  •  Dashboard Operations Overview  •  Plotly Dash  •  2024", style={"fontSize":"0.72rem","color":"#94A3B8"}),
            html.Span("  No ML  •  Datos sintéticos 12 meses CABA", style={"fontSize":"0.72rem","color":"#94A3B8"})
        ], style={"textAlign":"center","padding":"12px"})
    ], style={"padding":"20px 24px", "background": COLORS["bg"], "minHeight":"100vh"})
], style={"fontFamily":"Inter, system-ui, -apple-system, sans-serif", "background": COLORS["bg"]})

if __name__ == "__main__":
    print("Dashboard: http://127.0.0.1:8050")
    app.run(debug=True, port=8050)
