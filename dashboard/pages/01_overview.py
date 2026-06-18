"""Dashboard page: Overview — high-level monitoring summary."""

import json
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Overview | TS-Monitor", layout="wide")
st.title("📊 Monitoring Overview")


def get_results():
    return st.session_state.get("results", {})


results = get_results()

if not results:
    st.warning("No results loaded. Upload a results.json file on the main page.")
    st.stop()

scores = results.get("reliability_scores", {})
qr = results.get("quality_report", {})
fh = results.get("forecast_health", {})
alerts = results.get("alerts", [])

# ── Series Info ─────────────────────────────────────────────────────────────
series_name = results.get("series_name", "Unknown")
st.subheader(f"Series: `{series_name}`")

profile = results.get("profile", {})
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Samples", profile.get("n_samples", "N/A"))
with col2:
    start = profile.get("window_start", "")[:10]
    end = profile.get("window_end", "")[:10]
    st.metric("Window", f"{start} → {end}")
with col3:
    st.metric("Missing Rate", f"{qr.get('missing', {}).get('missing_rate', 0):.1%}")
with col4:
    st.metric("Active Alerts", len(alerts))

st.markdown("---")

# ── Reliability Scores ───────────────────────────────────────────────────────
st.subheader("Reliability Scores")

c1, c2, c3, c4 = st.columns(4)


def score_delta(score, threshold=70):
    return f"{'✅' if score >= threshold else '⚠️'}"


with c1:
    s = scores.get("data_quality_score", 0)
    st.metric("Data Quality", f"{s:.1f}/100", delta=score_delta(s))
with c2:
    s = scores.get("drift_risk_score", 0)
    st.metric("Drift Risk", f"{s:.1f}/100", delta="⚠️ High" if s > 50 else "✅ Low")
with c3:
    s = scores.get("forecast_health_score", 0)
    st.metric("Forecast Health", f"{s:.1f}/100", delta=score_delta(s))
with c4:
    s = scores.get("overall_reliability_score", 0)
    band = scores.get("reliability_band", "N/A")
    st.metric("Overall Reliability", f"{s:.1f}/100", delta=band)

# ── Gauge Charts ─────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Score Gauges")

col_a, col_b = st.columns(2)


def make_gauge(value, title, color):
    return go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title, "font": {"size": 14}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 40], "color": "#fadbd8"},
                    {"range": [40, 70], "color": "#fdebd0"},
                    {"range": [70, 100], "color": "#d5f5e3"},
                ],
                "threshold": {"line": {"color": "black", "width": 3}, "value": 60},
            },
        )
    ).update_layout(height=280, margin=dict(t=50, b=10, l=20, r=20))


with col_a:
    fig = make_gauge(
        scores.get("data_quality_score", 0), "Data Quality Score", "#2ecc71"
    )
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    fig = make_gauge(
        scores.get("overall_reliability_score", 0), "Overall Reliability", "#3498db"
    )
    st.plotly_chart(fig, use_container_width=True)

# ── Recent Alerts Summary ───────────────────────────────────────────────────
st.markdown("---")
st.subheader(f"Recent Alerts ({len(alerts)})")

if alerts:
    for alert in alerts[:5]:
        level = alert.get("level", "INFO")
        icon = "🔴" if level == "CRITICAL" else "🟡" if level == "WARNING" else "🔵"
        with st.expander(f"{icon} [{level}] {alert.get('title', '')}"):
            st.write(alert.get("message", ""))
            st.caption(f"Raised at: {alert.get('raised_at', '')}")
else:
    st.success("✅ No alerts raised in this monitoring cycle.")
