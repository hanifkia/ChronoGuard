"""Dashboard page: Forecast Performance."""

import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Forecast Performance | TS-Monitor", layout="wide")
st.title("🎯 Forecast Performance")

results = st.session_state.get("results", {})
if not results:
    st.warning("No results loaded.")
    st.stop()

fh = results.get("forecast_health")

if not fh:
    st.info(
        "No forecast health data available. "
        "To enable forecast monitoring, supply `actual` and `forecast` "
        "columns in your input data, or pass `--actual-col` / `--forecast-col` to the CLI."
    )
    st.stop()

cm = fh.get("current_metrics", {})
bm = fh.get("baseline_metrics")

# ── Key Metrics ──────────────────────────────────────────────────────────────
degradation_detected = fh.get("degradation_detected", False)
degradation_factor = fh.get("degradation_factor", 1.0)
health_score = fh.get("health_score", 0)

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("Health Score", f"{health_score:.1f}/100")
with col2:
    st.metric("SMAPE", f"{cm.get('smape', 0):.4f}")
with col3:
    st.metric("RMSE", f"{cm.get('rmse', 0):.4f}")
with col4:
    st.metric("MAE", f"{cm.get('mae', 0):.4f}")
with col5:
    st.metric(
        "Degradation",
        f"{degradation_factor:.2f}x",
        delta="⚠️ DEGRADED" if degradation_detected else "✅ STABLE",
        delta_color="inverse",
    )

st.markdown("---")

# ── Metrics Bar Chart ─────────────────────────────────────────────────────────
st.subheader("Error Metrics — Current Window")

metric_names = ["MAE", "RMSE", "MAPE", "SMAPE", "WAPE"]
metric_keys = ["mae", "rmse", "mape", "smape", "wape"]
current_vals = [cm.get(k, 0) for k in metric_keys]

fig = go.Figure()
fig.add_trace(
    go.Bar(
        name="Current",
        x=metric_names,
        y=current_vals,
        marker_color="#3498db",
        text=[f"{v:.4f}" for v in current_vals],
        textposition="auto",
    )
)

if bm:
    baseline_vals = [bm.get(k, 0) for k in metric_keys]
    fig.add_trace(
        go.Bar(
            name="Baseline",
            x=metric_names,
            y=baseline_vals,
            marker_color="#95a5a6",
            text=[f"{v:.4f}" for v in baseline_vals],
            textposition="auto",
        )
    )

fig.update_layout(
    barmode="group",
    title="Forecast Error Metrics (Current vs Baseline)",
    xaxis_title="Metric",
    yaxis_title="Error Value",
    height=400,
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ── Degradation Gauge ─────────────────────────────────────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("Health Score Gauge")
    color = (
        "#2ecc71"
        if health_score >= 70
        else "#f39c12" if health_score >= 50 else "#e74c3c"
    )
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=health_score,
            title={"text": "Forecast Health Score"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 40], "color": "#fadbd8"},
                    {"range": [40, 70], "color": "#fdebd0"},
                    {"range": [70, 100], "color": "#d5f5e3"},
                ],
                "threshold": {
                    "line": {"color": "black", "width": 3},
                    "value": 70,
                },
            },
        )
    )
    fig.update_layout(height=320, margin=dict(t=50, b=10, l=20, r=20))
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    st.subheader("Degradation Factor")
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=degradation_factor,
            delta={"reference": 1.0, "increasing": {"color": "#e74c3c"}},
            title={"text": "Degradation Factor (1.0 = baseline)"},
            gauge={
                "axis": {"range": [0, max(3.0, degradation_factor + 0.5)]},
                "bar": {"color": "#e74c3c" if degradation_detected else "#2ecc71"},
                "steps": [
                    {"range": [0, 1.0], "color": "#d5f5e3"},
                    {"range": [1.0, 1.3], "color": "#fdebd0"},
                    {"range": [1.3, 10], "color": "#fadbd8"},
                ],
                "threshold": {
                    "line": {"color": "darkred", "width": 3},
                    "value": 1.3,
                },
            },
        )
    )
    fig.update_layout(height=320, margin=dict(t=50, b=10, l=20, r=20))
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ── Metric Comparison Table ───────────────────────────────────────────────────
st.subheader("Detailed Metric Comparison")

rows = []
for name, key in zip(metric_names, metric_keys):
    cur = cm.get(key, 0)
    bas = bm.get(key, None) if bm else None
    change = (
        f"{((cur - bas) / max(abs(bas), 1e-8)) * 100:+.1f}%"
        if bas is not None
        else "N/A"
    )
    rows.append(
        {
            "Metric": name,
            "Current": round(cur, 6),
            "Baseline": round(bas, 6) if bas is not None else "N/A",
            "Change": change,
        }
    )

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)

# ── Alerts from Forecast ───────────────────────────────────────────────────────
forecast_alerts = fh.get("alerts_raised", [])
if forecast_alerts:
    st.markdown("---")
    st.subheader("⚠️ Forecast Alerts")
    for msg in forecast_alerts:
        level = "error" if "CRITICAL" in msg else "warning"
        getattr(st, level)(msg)
