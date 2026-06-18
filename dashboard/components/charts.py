"""
Reusable Plotly chart builders for ts-monitor dashboard pages.

Every function returns a plotly.graph_objects.Figure ready to be
passed to st.plotly_chart().
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from dashboard.components.colour_scheme import (
    BAND_COLOURS,
    CHART_PALETTE,
    ALERT_COLOURS,
    severity_colour,
)


# ── Gauges ────────────────────────────────────────────────────────────────────


def reliability_gauge(
    score: float,
    band: str,
    title: str = "Overall Reliability Score",
) -> go.Figure:
    """Half-circle gauge for the reliability score."""
    colour = BAND_COLOURS.get(band, "#95a5a6")

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            title={"text": title, "font": {"size": 18}},
            number={"suffix": "/100", "font": {"size": 32}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1},
                "bar": {"color": colour, "thickness": 0.25},
                "steps": [
                    {"range": [0, 40], "color": "#fdecea"},
                    {"range": [40, 60], "color": "#fef5e4"},
                    {"range": [60, 80], "color": "#fef9e7"},
                    {"range": [80, 100], "color": "#eafaf1"},
                ],
                "threshold": {
                    "line": {"color": colour, "width": 4},
                    "thickness": 0.75,
                    "value": score,
                },
            },
        )
    )
    fig.update_layout(
        height=260,
        margin={"l": 20, "r": 20, "t": 50, "b": 10},
    )
    return fig


def forecast_health_gauge(score: float) -> go.Figure:
    """Compact gauge for forecast health score."""
    colour = severity_colour(1.0 - score / 100.0)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "/100"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": colour},
            },
        )
    )
    fig.update_layout(height=200, margin={"l": 10, "r": 10, "t": 30, "b": 10})
    return fig


# ── Distribution plots ────────────────────────────────────────────────────────


def distribution_overlay(
    reference: np.ndarray,
    current: np.ndarray,
    series_name: str = "series",
) -> go.Figure:
    """KDE overlay — reference vs current distribution."""
    fig = go.Figure()

    for arr, label, colour in [
        (reference, "Reference", CHART_PALETTE[0]),
        (current, "Current", CHART_PALETTE[1]),
    ]:
        arr = arr[~np.isnan(arr)]
        fig.add_trace(
            go.Violin(
                y=arr,
                name=label,
                box_visible=True,
                meanline_visible=True,
                fillcolor=colour + "55",
                line_color=colour,
            )
        )

    fig.update_layout(
        title=f"Distribution: {series_name}",
        yaxis_title="Value",
        height=350,
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
        showlegend=True,
    )
    return fig


# ── Time series ───────────────────────────────────────────────────────────────


def time_series_with_outliers(
    index: pd.DatetimeIndex | list,
    values: np.ndarray,
    outlier_indices: list[int],
    title: str = "Time Series",
) -> go.Figure:
    """Line chart with outlier positions highlighted as red markers."""
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=index,
            y=values,
            mode="lines",
            name="Value",
            line={"color": CHART_PALETTE[0], "width": 1.5},
        )
    )

    if outlier_indices:
        idx_arr = np.array(index)
        val_arr = np.array(values)
        fig.add_trace(
            go.Scatter(
                x=idx_arr[outlier_indices],
                y=val_arr[outlier_indices],
                mode="markers",
                name="Outlier",
                marker={"color": CHART_PALETTE[1], "size": 8, "symbol": "x"},
            )
        )

    fig.update_layout(
        title=title,
        xaxis_title="Time",
        yaxis_title="Value",
        height=320,
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
    )
    return fig


def actual_vs_forecast(
    index: np.ndarray | list,
    actuals: np.ndarray,
    forecasts: np.ndarray,
    title: str = "Actual vs Forecast",
) -> go.Figure:
    """Dual-line chart: actuals and forecasts on the same axis."""
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=index,
            y=actuals,
            mode="lines",
            name="Actual",
            line={"color": CHART_PALETTE[0], "width": 2},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=index,
            y=forecasts,
            mode="lines",
            name="Forecast",
            line={"color": CHART_PALETTE[1], "width": 1.5, "dash": "dot"},
        )
    )

    fig.update_layout(
        title=title,
        height=320,
        xaxis_title="Sample",
        yaxis_title="Value",
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
    )
    return fig


def residual_histogram(
    actuals: np.ndarray,
    forecasts: np.ndarray,
    title: str = "Residual Distribution",
) -> go.Figure:
    """Histogram of forecast residuals with zero-line annotation."""
    residuals = forecasts - actuals
    fig = px.histogram(
        x=residuals,
        nbins=40,
        title=title,
        color_discrete_sequence=[CHART_PALETTE[0]],
        labels={"x": "Forecast − Actual"},
    )
    fig.add_vline(x=0, line_dash="dash", line_color="red")
    fig.update_layout(
        height=300,
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
    )
    return fig


# ── Drift charts ──────────────────────────────────────────────────────────────


def drift_severity_radar(drift_results: list[dict[str, Any]]) -> go.Figure:
    """Radar chart — one spoke per detector, filled to severity level."""
    names = [r.get("detector_name", "?") for r in drift_results]
    severities = [r.get("severity", 0.0) for r in drift_results]

    # Close the polygon
    names = names + [names[0]]
    severities = severities + [severities[0]]

    fig = go.Figure(
        go.Scatterpolar(
            r=severities,
            theta=names,
            fill="toself",
            fillcolor=CHART_PALETTE[1] + "44",
            line_color=CHART_PALETTE[1],
            name="Severity",
        )
    )
    fig.update_layout(
        polar={"radialaxis": {"range": [0, 1]}},
        title="Drift Severity by Detector",
        height=350,
        margin={"l": 40, "r": 40, "t": 50, "b": 40},
    )
    return fig


def psi_bin_chart(psi_per_bin: list[float]) -> go.Figure:
    """Bar chart of PSI contribution per histogram bin."""
    bin_labels = [f"Bin {i + 1}" for i in range(len(psi_per_bin))]
    colours = [severity_colour(min(v / 0.25, 1.0)) for v in psi_per_bin]

    fig = go.Figure(
        go.Bar(
            x=bin_labels,
            y=psi_per_bin,
            marker_color=colours,
            name="PSI contribution",
        )
    )
    fig.add_hline(
        y=0.20,
        line_dash="dash",
        line_color="red",
        annotation_text="PSI threshold (0.20)",
    )
    fig.update_layout(
        title="PSI Contribution per Bin",
        yaxis_title="PSI",
        height=300,
        margin={"l": 40, "r": 20, "t": 50, "b": 40},
    )
    return fig


# ── Alert charts ──────────────────────────────────────────────────────────────


def alert_level_donut(alerts: list[dict[str, Any]]) -> go.Figure:
    """Donut chart of alert counts by level."""
    from collections import Counter

    counts = Counter(a.get("level", "INFO") for a in alerts)
    labels = list(counts.keys())
    values = list(counts.values())
    colours = [ALERT_COLOURS.get(l, "#95a5a6") for l in labels]

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.5,
            marker_colors=colours,
        )
    )
    fig.update_layout(
        title="Alerts by Level",
        height=280,
        margin={"l": 10, "r": 10, "t": 50, "b": 10},
    )
    return fig


def alert_category_bar(alerts: list[dict[str, Any]]) -> go.Figure:
    """Horizontal bar chart of alert counts by category."""
    from collections import Counter

    counts = Counter(a.get("category", "UNKNOWN") for a in alerts)
    cats = list(counts.keys())
    vals = [counts[c] for c in cats]

    fig = go.Figure(
        go.Bar(
            x=vals,
            y=cats,
            orientation="h",
            marker_color=CHART_PALETTE[0],
        )
    )
    fig.update_layout(
        title="Alerts by Category",
        xaxis_title="Count",
        height=max(200, 40 * len(cats) + 80),
        margin={"l": 140, "r": 20, "t": 50, "b": 40},
    )
    return fig
