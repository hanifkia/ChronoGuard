"""Dashboard page: Drift Analysis."""

import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Drift Analysis | TS-Monitor", layout="wide")
st.title("📉 Drift Analysis")

results = st.session_state.get("results", {})
if not results:
    st.warning("No results loaded.")
    st.stop()

drift_results = results.get("drift_results", [])
concept_drift_results = results.get("concept_drift_results", [])

# ── Summary Metrics ──────────────────────────────────────────────────────────
n_drifted = sum(1 for r in drift_results if r.get("drift_detected"))
max_severity = max((r.get("severity", 0) for r in drift_results), default=0.0)
any_concept_drift = any(r.get("drift_detected") for r in concept_drift_results)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Detectors Run", len(drift_results))
with col2:
    st.metric("Drift Detected", f"{n_drifted}/{len(drift_results)}")
with col3:
    st.metric("Max Severity", f"{max_severity:.3f}")
with col4:
    st.metric(
        "Concept Drift",
        "⚠️ YES" if any_concept_drift else "✅ NO",
    )

st.markdown("---")

# ── Statistical Drift Results ────────────────────────────────────────────────
st.subheader("Statistical Drift Detectors")

if drift_results:
    # Bar chart: statistic values per detector
    detector_names = [r["detector_name"] for r in drift_results]
    statistics = [r["statistic"] for r in drift_results]
    severities = [r["severity"] for r in drift_results]
    drifted = [r["drift_detected"] for r in drift_results]
    bar_colors = ["#e74c3c" if d else "#2ecc71" for d in drifted]

    col_left, col_right = st.columns(2)

    with col_left:
        fig = go.Figure(
            go.Bar(
                x=detector_names,
                y=statistics,
                marker_color=bar_colors,
                text=[f"{s:.4f}" for s in statistics],
                textposition="auto",
            )
        )
        fig.update_layout(
            title="Drift Statistic per Detector<br><sup>Red = Drift Detected</sup>",
            xaxis_title="Detector",
            yaxis_title="Statistic",
            height=380,
            margin=dict(t=60, b=40, l=40, r=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        fig = go.Figure(
            go.Bar(
                x=detector_names,
                y=[s * 100 for s in severities],
                marker_color=[
                    f"rgba({int(255*s)},{int(255*(1-s))},50,0.85)" for s in severities
                ],
                text=[f"{s*100:.1f}%" for s in severities],
                textposition="auto",
            )
        )
        fig.update_layout(
            title="Drift Severity per Detector<br><sup>0% = No Drift, 100% = Maximum</sup>",
            xaxis_title="Detector",
            yaxis_title="Severity (%)",
            yaxis=dict(range=[0, 105]),
            height=380,
            margin=dict(t=60, b=40, l=40, r=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    # Detailed table
    st.subheader("Detector Detail Table")
    table_data = []
    for r in drift_results:
        table_data.append(
            {
                "Detector": r["detector_name"],
                "Statistic": round(r["statistic"], 6),
                "p-value": round(r["p_value"], 4) if r.get("p_value") else "N/A",
                "Severity": round(r["severity"], 4),
                "Ref. Window": r["reference_window_size"],
                "Cur. Window": r["current_window_size"],
                "Drift?": "⚠️ YES" if r["drift_detected"] else "✅ NO",
            }
        )

    df = pd.DataFrame(table_data)
    st.dataframe(
        df.style.apply(
            lambda col: [
                "background-color: #fadbd8; font-weight: bold" if v == "⚠️ YES" else ""
                for v in col
            ],
            subset=["Drift?"],
        ),
        use_container_width=True,
        hide_index=True,
    )

    # Per-detector details expander
    st.markdown("---")
    st.subheader("Detector Interpretation")
    for r in drift_results:
        icon = "🔴" if r["drift_detected"] else "🟢"
        with st.expander(
            f"{icon} {r['detector_name']} — statistic={r['statistic']:.4f}"
        ):
            details = r.get("details", {})
            if "interpretation" in details:
                st.info(f"**Interpretation:** {details['interpretation']}")

            col_a, col_b = st.columns(2)
            with col_a:
                st.write("**Core Metrics**")
                st.write(f"- Statistic: `{r['statistic']:.6f}`")
                st.write(f"- p-value: `{r.get('p_value', 'N/A')}`")
                st.write(f"- Severity: `{r['severity']:.4f}`")
                st.write(f"- Drift Detected: `{r['drift_detected']}`")
            with col_b:
                st.write("**Window Info**")
                st.write(f"- Reference size: `{r['reference_window_size']}`")
                st.write(f"- Current size: `{r['current_window_size']}`")
                st.write(f"- Computed at: `{r.get('computed_at', 'N/A')}`")

            # Show PSI per-bin chart if available
            psi_bins = details.get("psi_per_bin")
            if psi_bins:
                fig = go.Figure(
                    go.Bar(
                        x=[f"Bin {i+1}" for i in range(len(psi_bins))],
                        y=psi_bins,
                        marker_color="#e74c3c",
                        name="PSI contribution",
                    )
                )
                fig.update_layout(
                    title="PSI Contribution per Bin",
                    xaxis_title="Bin",
                    yaxis_title="PSI",
                    height=280,
                )
                st.plotly_chart(fig, use_container_width=True)

else:
    st.info(
        "No statistical drift results available. "
        "Provide a reference series to enable drift detection."
    )

st.markdown("---")

# ── Concept Drift Results ────────────────────────────────────────────────────
st.subheader("Concept Drift (Online Detectors)")

if concept_drift_results:
    col1, col2, col3 = st.columns(3)
    for i, r in enumerate(concept_drift_results):
        col = [col1, col2, col3][i % 3]
        with col:
            drifted = r.get("drift_detected", False)
            drift_point = r.get("drift_point_index")
            n_samples = r.get("n_samples_processed", 0)

            st.markdown(
                f"""
                <div style="
                    padding:1rem; border-radius:8px;
                    border:1px solid {'#e74c3c' if drifted else '#2ecc71'};
                    background:{'#fadbd8' if drifted else '#d5f5e3'};
                    margin-bottom:0.5rem;
                ">
                    <strong>{r['detector_name']}</strong><br>
                    Status: {'⚠️ <b>DRIFT</b>' if drifted else '✅ <b>STABLE</b>'}<br>
                    Samples: {n_samples}<br>
                    Drift Point: {drift_point if drift_point else '—'}
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Timeline: mark drift points if detected
    detected_with_points = [
        r
        for r in concept_drift_results
        if r.get("drift_detected") and r.get("drift_point_index") is not None
    ]
    if detected_with_points:
        st.markdown("---")
        st.subheader("Drift Point Timeline")

        n_total = max(r["n_samples_processed"] for r in concept_drift_results)
        fig = go.Figure()

        # Draw a baseline timeline
        fig.add_shape(
            type="line",
            x0=0,
            x1=n_total,
            y0=0,
            y1=0,
            line=dict(color="#aaa", width=2),
        )

        for r in detected_with_points:
            dp = r["drift_point_index"]
            fig.add_vline(
                x=dp,
                line_color="#e74c3c",
                line_dash="dash",
                annotation_text=r["detector_name"],
                annotation_position="top right",
            )

        fig.update_layout(
            title="Concept Drift Detection Points",
            xaxis_title="Sample Index",
            yaxis=dict(visible=False),
            height=220,
            margin=dict(t=50, b=40, l=20, r=20),
        )
        st.plotly_chart(fig, use_container_width=True)

else:
    st.info("No concept drift results available.")
