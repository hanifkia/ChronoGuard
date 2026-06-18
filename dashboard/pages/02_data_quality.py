"""Dashboard page: Data Quality."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Data Quality | TS-Monitor", layout="wide")
st.title("🩺 Data Quality")

results = st.session_state.get("results", {})
if not results:
    st.warning("No results loaded.")
    st.stop()

qr = results.get("quality_report", {})
missing = qr.get("missing", {})
outliers = qr.get("outliers", {})
freq = qr.get("frequency", {})

# ── Quality Score ──────────────────────────────────────────────────────────
quality_score = qr.get("quality_score", 0)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Quality Score", f"{quality_score:.1f}/100")
with col2:
    st.metric("Missing Rate", f"{missing.get('missing_rate', 0):.2%}")
with col3:
    st.metric("Duplicate Records", qr.get("duplicate_count", 0))
with col4:
    gap_count = freq.get("gap_count", 0) if freq else 0
    st.metric("Frequency Gaps", gap_count)

st.markdown("---")

# ── Missing Data ──────────────────────────────────────────────────────────
st.subheader("Missing Data Analysis")
col_a, col_b = st.columns(2)

with col_a:
    fig = go.Figure(
        go.Pie(
            labels=["Present", "Missing"],
            values=[
                missing.get("total_points", 0) - missing.get("missing_count", 0),
                missing.get("missing_count", 0),
            ],
            hole=0.5,
            marker_colors=["#2ecc71", "#e74c3c"],
        )
    )
    fig.update_layout(title="Missing vs Present Values", height=300)
    st.plotly_chart(fig, use_container_width=True)

with col_b:
    blocks = missing.get("consecutive_blocks", [])
    if blocks:
        block_df = {
            "Block": [f"Block {i+1}" for i in range(len(blocks))],
            "Size": [b["size"] for b in blocks],
            "Start": [b["start"][:10] for b in blocks],
        }
        fig = px.bar(
            block_df,
            x="Block",
            y="Size",
            title="Consecutive Missing Blocks",
            color="Size",
            color_continuous_scale="Reds",
        )
        fig.update_layout(height=300)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No consecutive missing blocks detected.")

# ── Outlier Detection ─────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Outlier Detection Results")

if outliers:
    detector_names = [v.get("method", k) for k, v in outliers.items()]
    outlier_counts = [v.get("outlier_count", 0) for v in outliers.values()]
    outlier_rates = [v.get("outlier_rate", 0) * 100 for v in outliers.values()]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Outlier Count",
            x=detector_names,
            y=outlier_counts,
            marker_color="#e74c3c",
            yaxis="y",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Outlier Rate (%)",
            x=detector_names,
            y=outlier_rates,
            mode="lines+markers",
            marker_color="#f39c12",
            yaxis="y2",
        )
    )
    fig.update_layout(
        title="Outliers by Detection Method",
        yaxis=dict(title="Count"),
        yaxis2=dict(title="Rate (%)", overlaying="y", side="right"),
        height=350,
    )
    st.plotly_chart(fig, use_container_width=True)

# ── Frequency Validation ──────────────────────────────────────────────────
if freq:
    st.markdown("---")
    st.subheader("Frequency Validation")

    consistent = freq.get("frequency_consistent", True)
    if consistent:
        st.success(
            f"✅ Frequency consistent — Expected: `{freq.get('expected_frequency')}`, "
            f"Inferred: `{freq.get('inferred_frequency')}`"
        )
    else:
        st.error(
            f"⚠️ Frequency inconsistent! Expected: `{freq.get('expected_frequency')}`, "
            f"Inferred: `{freq.get('inferred_frequency')}`, "
            f"Gaps: {freq.get('gap_count', 0)}"
        )
        gaps = freq.get("gaps", [])
        if gaps:
            st.write("**Top Gaps:**")
            for g in gaps[:5]:
                st.write(
                    f"  - {g.get('gap_start', '')} → {g.get('gap_end', '')} "
                    f"({g.get('gap_duration_seconds', 0):.0f}s, ratio: {g.get('ratio', 0):.1f}x)"
                )
