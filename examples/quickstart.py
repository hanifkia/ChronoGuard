"""End-to-end example producing an HTML report."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from tsmonitor.application.alerting import AlertEngine
from tsmonitor.application.drift import detect_drift
from tsmonitor.application.forecast import evaluate_forecast
from tsmonitor.application.profiling import profile_series
from tsmonitor.domain.models import MonitoringResult
from tsmonitor.infrastructure.config import load_config
from tsmonitor.infrastructure.data_gen import network_traffic
from tsmonitor.infrastructure.report import to_html, to_json


def main() -> None:
    config = load_config()
    df = network_traffic()
    series = df["value"]

    reference = series.iloc[:500].to_numpy()
    current = series.iloc[500:].to_numpy()

    profile = profile_series(series, period=config.drift.seasonal_period)
    drift = detect_drift(reference, current, config.drift.psi_threshold)

    rng = np.random.default_rng(0)
    y_true = current
    y_pred = current + rng.normal(0, 30, len(current))
    forecast = evaluate_forecast(y_true, y_pred)

    engine = AlertEngine(config.alerts.rules)
    alerts = engine.evaluate(
        {
            "drift_score": drift.drift_score,
            "missing_ratio": profile.quality.missing_ratio,
        }
    )

    result = MonitoringResult(
        series_id="network_traffic",
        profile=profile,
        drift=drift,
        forecast=forecast,
        alerts=alerts,
    )

    out = Path("report.html")
    to_html(result, out)
    print(to_json(result))
    print(f"\nHTML report -> {out.resolve()}")


if __name__ == "__main__":
    main()
