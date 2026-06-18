"""Dashboard page: Alert History."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Alert History | TS-Monitor", layout="wide")
st.title("🚨 Alert History")

results = st.session_state.get("results", {})
if not results:
    st.warning("No results loaded.")
    st.stop()

alerts = results.get("alerts", [])

if not alerts:
    st.success("✅ No alerts raised in this monitoring cycle.")
    st.stop()

# ── Summary Counts ───────────────────────────────────────────────────────────
level_counts = {"CRITICAL": 0, "WARNING": 0, "INFO": 0}
category_counts: dict[str, int] = {}

for alert in alerts:
    level = alert.get("level", "INFO")
    level_counts[level] = level_counts.get(level, 0) + 1
    cat = alert.get("category", "UNKNOWN")
    category_counts[cat] = category_counts.get(cat, 0) + 1

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Total Alerts", len(alerts))
with col2:
    st.metric(
        "🔴 Critical",
        level_counts["CRITICAL"],
        delta="Requires immediate action" if level_counts["CRITICAL"] > 0 else None,
        delta_color="inverse",
    )
with col3:
    st.metric("🟡 Warning", level_counts["WARNING"])
with col4:
    st.metric("🔵 Info", level_counts["INFO"])

st.markdown("---")

# ── Distribution Charts ──────────────────────────────────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    fig = go.Figure(
        go.Pie(
            labels=list(level_counts.keys()),
            values=list(level_counts.values()),
            hole=0.5,
            marker_colors=["#e74c3c", "#f39c12", "#3498db"],
        )
    )
    fig.update_layout(title="Alerts by Severity Level", height=320)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    if category_counts:
        fig = px.bar(
            x=list(category_counts.keys()),
            y=list(category_counts.values()),
            title="Alerts by Category",
            color=list(category_counts.values()),
            color_continuous_scale="Reds",
            labels={"x": "Category", "y": "Count"},
        )
        fig.update_layout(height=320, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ── Filters ──────────────────────────────────────────────────────────────────
st.subheader("Alert Details")

col_f1, col_f2 = st.columns(2)
with col_f1:
    level_filter = st.multiselect(
        "Filter by Level",
        options=["CRITICAL", "WARNING", "INFO"],
        default=["CRITICAL", "WARNING", "INFO"],
    )
with col_f2:
    category_filter = st.multiselect(
        "Filter by Category",
        options=sorted(category_counts.keys()),
        default=sorted(category_counts.keys()),
    )

filtered = [
    a
    for a in alerts
    if a.get("level") in level_filter and a.get("category") in category_filter
]

st.caption(f"Showing {len(filtered)} of {len(alerts)} alerts")

# ── Alert Cards ───────────────────────────────────────────────────────────────
level_icons = {"CRITICAL": "🔴", "WARNING": "🟡", "INFO": "🔵"}
level_colors = {
    "CRITICAL": "background-color:#fadbd8; border-left:4px solid #e74c3c;",
    "WARNING": "background-color:#fef9e7; border-left:4px solid #f39c12;",
    "INFO": "background-color:#eaf4fb; border-left:4px solid #3498db;",
}

for alert in filtered:
    level = alert.get("level", "INFO")
    icon = level_icons.get(level, "🔵")
    style = level_colors.get(level, "")

    with st.expander(
        f"{icon} [{level}] {alert.get('category', '')} — {alert.get('title', '')}",
        expanded=(level == "CRITICAL"),
    ):
        st.markdown(
            f"<div style='{style} padding:0.75rem; border-radius:0 6px 6px 0;'>"
            f"{alert.get('message', '')}"
            f"</div>",
            unsafe_allow_html=True,
        )

        cols = st.columns(3)
        with cols[0]:
            if alert.get("metric_name"):
                st.write(f"**Metric:** `{alert['metric_name']}`")
            if alert.get("metric_value") is not None:
                st.write(f"**Value:** `{alert['metric_value']:.4f}`")
        with cols[1]:
            if alert.get("threshold") is not None:
                st.write(f"**Threshold:** `{alert['threshold']:.4f}`")
            st.write(f"**Series:** `{alert.get('series_name', 'N/A')}`")
        with cols[2]:
            st.write(f"**Raised:** `{alert.get('raised_at', 'N/A')}`")
            ack = "✅ Yes" if alert.get("acknowledged") else "❌ No"
            st.write(f"**Acknowledged:** {ack}")

        ctx = alert.get("context", {})
        if ctx:
            st.json(ctx)

st.markdown("---")

# ── Export Alerts ─────────────────────────────────────────────────────────────
st.subheader("Export Alerts")
if st.button("📥 Download as CSV"):
    df = pd.DataFrame(
        [
            {
                "alert_id": a.get("alert_id"),
                "level": a.get("level"),
                "category": a.get("category"),
                "title": a.get("title"),
                "message": a.get("message"),
                "series_name": a.get("series_name"),
                "metric_name": a.get("metric_name"),
                "metric_value": a.get("metric_value"),
                "threshold": a.get("threshold"),
                "raised_at": a.get("raised_at"),
                "acknowledged": a.get("acknowledged"),
            }
            for a in filtered
        ]
    )
    csv = df.to_csv(index=False)
    st.download_button(
        label="Download alerts.csv",
        data=csv,
        file_name="alerts.csv",
        mime="text/csv",
    )
