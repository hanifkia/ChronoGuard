"""
HTML report generator using Jinja2 templates and Plotly interactive charts.

Generates a self-contained HTML report with all monitoring results,
interactive visualizations, and actionable recommendations.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from jinja2 import Environment, FileSystemLoader, select_autoescape


class HTMLReporter:
    """
    Generates a rich, self-contained HTML monitoring report.

    Design decision: The HTML report is fully self-contained (no external CDN).
    Plotly JS is embedded inline, making reports portable and offline-accessible.
    This is important for production environments without internet access.
    """

    def __init__(self, output_dir: str = "./reports") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Template directory
        template_dir = Path(__file__).parent / "templates"
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(["html"]),
        )

    def generate(self, results: dict[str, Any]) -> str:
        """Generate a full HTML report from monitoring results dict."""
        charts = self._build_charts(results)
        recommendations = self._generate_recommendations(results)

        template = self.env.get_template("report.html.jinja2")

        html_content = template.render(
            results=results,
            charts=charts,
            recommendations=recommendations,
            generated_at=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
            series_name=results.get("series_name", "Unknown"),
        )

        output_path = (
            self.output_dir
            / f"report_{results.get('series_name', 'unknown')}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html"
        )
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return str(output_path)

    def _build_charts(self, results: dict) -> dict[str, str]:
        """Build all Plotly charts and return as HTML div strings."""
        charts = {}

        try:
            charts["quality_gauge"] = self._quality_gauge(results)
            charts["drift_bar"] = self._drift_bar_chart(results)
            charts["reliability_gauge"] = self._reliability_gauge(results)
            if results.get("forecast_health"):
                charts["forecast_metrics"] = self._forecast_metrics_chart(results)
        except Exception:
            pass

        return charts

    def _quality_gauge(self, results: dict) -> str:
        score = results.get("quality_report", {}).get("quality_score", 0)
        fig = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=score,
                title={"text": "Data Quality Score"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#2ecc71" if score >= 70 else "#e74c3c"},
                    "steps": [
                        {"range": [0, 40], "color": "#fadbd8"},
                        {"range": [40, 70], "color": "#fdebd0"},
                        {"range": [70, 100], "color": "#d5f5e3"},
                    ],
                },
            )
        )
        fig.update_layout(height=300, margin=dict(t=50, b=10, l=10, r=10))
        return pio.to_html(fig, full_html=False, include_plotlyjs=False)

    def _reliability_gauge(self, results: dict) -> str:
        scores = results.get("reliability_scores", {})
        score = scores.get("overall_reliability_score", 0)
        fig = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=score,
                title={"text": "Overall Reliability Score"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#3498db"},
                    "steps": [
                        {"range": [0, 40], "color": "#fadbd8"},
                        {"range": [40, 60], "color": "#fdebd0"},
                        {"range": [60, 80], "color": "#fef9e7"},
                        {"range": [80, 100], "color": "#d5f5e3"},
                    ],
                    "threshold": {
                        "line": {"color": "red", "width": 4},
                        "thickness": 0.75,
                        "value": 60,
                    },
                },
            )
        )
        fig.update_layout(height=300, margin=dict(t=50, b=10, l=10, r=10))
        return pio.to_html(fig, full_html=False, include_plotlyjs=False)

    def _drift_bar_chart(self, results: dict) -> str:
        drift_results = results.get("drift_results", [])
        if not drift_results:
            return ""

        detectors = [r["detector_name"] for r in drift_results]
        statistics = [r["statistic"] for r in drift_results]
        colors = [
            "#e74c3c" if r["drift_detected"] else "#2ecc71" for r in drift_results
        ]

        fig = go.Figure(
            go.Bar(
                x=detectors,
                y=statistics,
                marker_color=colors,
                text=[f"{s:.4f}" for s in statistics],
                textposition="auto",
            )
        )
        fig.update_layout(
            title="Drift Statistics by Detector (Red = Drift Detected)",
            xaxis_title="Detector",
            yaxis_title="Statistic Value",
            height=350,
            margin=dict(t=60, b=40, l=40, r=10),
        )
        return pio.to_html(fig, full_html=False, include_plotlyjs=False)

    def _forecast_metrics_chart(self, results: dict) -> str:
        fh = results.get("forecast_health", {})
        metrics = fh.get("current_metrics", {})

        metric_names = ["MAE", "RMSE", "MAPE", "SMAPE", "WAPE"]
        metric_keys = ["mae", "rmse", "mape", "smape", "wape"]
        values = [metrics.get(k, 0) for k in metric_keys]

        fig = go.Figure(
            go.Bar(
                x=metric_names,
                y=values,
                marker_color="#3498db",
                text=[f"{v:.4f}" for v in values],
                textposition="auto",
            )
        )
        fig.update_layout(
            title="Forecast Error Metrics",
            xaxis_title="Metric",
            yaxis_title="Value",
            height=350,
            margin=dict(t=60, b=40, l=40, r=10),
        )
        return pio.to_html(fig, full_html=False, include_plotlyjs=False)

    def _generate_recommendations(self, results: dict) -> list[str]:
        """Generate actionable recommendations based on monitoring results."""
        recommendations = []
        qr = results.get("quality_report", {})
        missing = qr.get("missing", {})
        scores = results.get("reliability_scores", {})

        if missing.get("missing_rate", 0) > 0.05:
            recommendations.append(
                "🔧 High missing rate detected. Consider upstream data pipeline inspection "
                "and evaluate imputation strategies (forward fill, interpolation, or model-based)."
            )

        freq = qr.get("frequency")
        if freq and not freq.get("frequency_consistent", True):
            recommendations.append(
                "⏱ Irregular timestamps detected. Validate sensor connectivity and "
                "consider resampling to a regular grid before forecasting."
            )

        drift_results = results.get("drift_results", [])
        if any(r.get("drift_detected") for r in drift_results):
            recommendations.append(
                "📊 Statistical drift detected. Consider retraining your forecasting model "
                "on more recent data. Evaluate whether the drift is seasonal or permanent."
            )

        fh = results.get("forecast_health", {})
        if fh and fh.get("degradation_detected"):
            factor = fh.get("degradation_factor", 1.0)
            recommendations.append(
                f"📉 Forecast degradation detected (factor: {factor:.2f}x). "
                "Trigger model retraining pipeline immediately. "
                "Check for input feature drift or target variable distribution shift."
            )

        if scores.get("overall_reliability_score", 100) < 60:
            recommendations.append(
                "🚨 Overall reliability score is below 60. This forecasting system "
                "requires immediate attention before production use."
            )

        if not recommendations:
            recommendations.append(
                "✅ All monitoring checks passed. System operating within normal parameters."
            )

        return recommendations
