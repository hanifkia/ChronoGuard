"""Dashboard page: Reliability Score — full scoring breakdown."""

import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Reliability Score | TS-Monitor", layout="wide")
st.title("🏆 Reliability Score Breakdown")

results = st.session_state.get("results", {})
if not results:
    st.warning("No results loaded.")
    st.stop()

scores = results.get("reliability_scores", {})
profile = results.get("profile", {})

# ── Overall Score Banner ──────────────────────────────────────────────────────
overall = scores.get("overall_reliability_score", 0)
band = scores.get("reliability_band", "N/A")

band_config = {
    "GREEN": {"color": "#2ecc71", "bg": "#d5f5e3", "msg": "System operating normally."},
    "YELLOW": {
        "color": "#f39c12",
        "bg": "#fef9e7",
        "msg": "Minor issues detected. Investigate.",
    },
    "ORANGE": {
        "color": "#e67e22",
        "bg": "#fdebd0",
        "msg": "Significant issues. Action recommended.",
    },
    "RED": {
        "color": "#e74c3c",
        "bg": "#fadbd8",
        "msg": "Critical issues. Immediate attention required.",
    },
}
bc = band_config.get(band, band_config["RED"])

st.markdown(
    f"""
    <div style="
        background:{bc['bg']};
        border:2px solid {bc['color']};
        border-radius:10px;
        padding:1.5rem 2rem;
        margin-bottom:1.5rem;
        display:flex; align-items:center; gap:1.5rem;
    ">
        <div style="font-size:3rem; font-weight:800; color:{bc['color']};">
            {overall:.1f}<span style="font-size:1.2rem;">/100</span>
        </div>
        <div>
            <div style="font-size:1.2rem; font-weight:700; color:{bc['color']};">
                {band} — Overall Reliability
            </div>
            <div style="color:#555; margin-top:0.25rem;">{bc['msg']}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")

# ── Component Scores ──────────────────────────────────────────────────────────
st.subheader("Component Score Breakdown")

col1, col2, col3 = st.columns(3)


def component_gauge(value, title, threshold=70):
    color = "#2ecc71" if value >= threshold else "#f39c12" if value >= 50 else "#e74c3c"
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            title={"text": title, "font": {"size": 13}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 40], "color": "#fadbd8"},
                    {"range": [40, 70], "color": "#fdebd0"},
                    {"range": [70, 100], "color": "#d5f5e3"},
                ],
            },
        )
    )
    fig.update_layout(height=270, margin=dict(t=50, b=5, l=10, r=10))
    return fig


with col1:
    st.plotly_chart(
        component_gauge(scores.get("data_quality_score", 0), "Data Quality Score"),
        use_container_width=True,
    )
with col2:
    # Invert drift risk score for display (low risk = good)
    drift_reliability = max(0.0, 100 - scores.get("drift_risk_score", 0))
    st.plotly_chart(
        component_gauge(drift_reliability, "Drift Reliability (100 - Risk)"),
        use_container_width=True,
    )
with col3:
    st.plotly_chart(
        component_gauge(
            scores.get("forecast_health_score", 0), "Forecast Health Score"
        ),
        use_container_width=True,
    )

st.markdown("---")

# ── Score Radar Chart ─────────────────────────────────────────────────────────
st.subheader("Score Radar")

radar_categories = [
    "Data Quality",
    "Drift Safety",
    "Forecast Health",
    "Low Missing Rate",
    "Low Outlier Rate",
]
radar_values = [
    scores.get("data_quality_score", 0),
    max(0, 100 - scores.get("drift_risk_score", 0)),
    scores.get("forecast_health_score", 0),
    max(0, 100 - scores.get("missing_rate", 0) * 1000),
    max(0, 100 - scores.get("outlier_rate", 0) * 1000),
]
# Close the loop
radar_categories_closed = radar_categories + [radar_categories[0]]
radar_values_closed = radar_values + [radar_values[0]]

fig = go.Figure(
    go.Scatterpolar(
        r=radar_values_closed,
        theta=radar_categories_closed,
        fill="toself",
        fillcolor="rgba(52,152,219,0.2)",
        line=dict(color="#3498db", width=2),
        name="Current",
    )
)
fig.update_layout(
    polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
    title="Reliability Radar",
    height=420,
    margin=dict(t=60, b=20, l=40, r=40),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

# ── Sub-Component Metrics ─────────────────────────────────────────────────────
st.subheader("Sub-Component Details")

sub_metrics = [
    (
        "Missing Rate",
        f"{scores.get('missing_rate', 0):.4f}",
        scores.get("missing_rate", 0) < 0.05,
    ),
    (
        "Outlier Rate",
        f"{scores.get('outlier_rate', 0):.4f}",
        scores.get("outlier_rate", 0) < 0.05,
    ),
    (
        "Max Drift Severity",
        f"{scores.get('max_drift_severity', 0):.4f}",
        scores.get("max_drift_severity", 0) < 0.3,
    ),
    (
        "Forecast SMAPE",
        f"{scores.get('forecast_smape', 0):.4f}",
        scores.get("forecast_smape", 0) < 0.15,
    ),
    (
        "Degradation Factor",
        f"{scores.get('degradation_factor', 1.0):.4f}",
        scores.get("degradation_factor", 1.0) < 1.3,
    ),
]

table_html = """
<table style="width:100%; border-collapse:collapse; font-size:0.92rem;">
<thead>
    <tr style="background:#f1f3f5;">
        <th style="padding:0.6rem 1rem; text-align:left;">Sub-Metric</th>
        <th style="padding:0.6rem 1rem; text-align:left;">Value</th>
        <th style="padding:0.6rem 1rem; text-align:left;">Status</th>
    </tr>
</thead>
<tbody>
"""
for name, value, ok in sub_metrics:
    status = "✅ OK" if ok else "⚠️ Needs Attention"
    bg = "" if ok else "background:#fef9e7;"
    table_html += f"""
    <tr style="{bg}">
        <td style="padding:0.5rem 1rem; border-bottom:1px solid #dee2e6;">{name}</td>
        <td style="padding:0.5rem 1rem; border-bottom:1px solid #dee2e6; font-family:monospace;">{value}</td>
        <td style="padding:0.5rem 1rem; border-bottom:1px solid #dee2e6;">{status}</td>
    </tr>
    """
table_html += "</tbody></table>"
st.markdown(table_html, unsafe_allow_html=True)

st.markdown("---")

# ── Statistical Profile Summary ───────────────────────────────────────────────
st.subheader("Statistical Profile Summary")

if profile:
    col_a, col_b = st.columns(2)

    with col_a:
        st.write("**Distribution**")
        profile_rows = [
            ("Mean", profile.get("mean", 0)),
            ("Std Dev", profile.get("std", 0)),
            ("Skewness", profile.get("skewness", 0)),
            ("Kurtosis", profile.get("kurtosis", 0)),
            ("Entropy", profile.get("entropy", 0)),
            ("SNR", profile.get("snr", 0)),
        ]
        df1 = pd.DataFrame(profile_rows, columns=["Metric", "Value"])
        df1["Value"] = df1["Value"].apply(lambda x: round(x, 4))
        st.dataframe(df1, use_container_width=True, hide_index=True)

    with col_b:
        st.write("**Time Series Characteristics**")
        ts_rows = [
            ("Trend Strength", profile.get("trend_strength", 0)),
            ("Seasonality Strength", profile.get("seasonality_strength", 0)),
            ("ACF Lag-1", profile.get("autocorrelation_lag1", 0)),
            ("ACF Lag-7", profile.get("autocorrelation_lag7", 0)),
            ("ACF Lag-24", profile.get("autocorrelation_lag24", 0)),
            ("ADF Stationary", profile.get("adf_is_stationary", "N/A")),
            ("KPSS Stationary", profile.get("kpss_is_stationary", "N/A")),
        ]
        df2 = pd.DataFrame(ts_rows, columns=["Metric", "Value"])
        st.dataframe(df2, use_container_width=True, hide_index=True)
