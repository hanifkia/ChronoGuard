"""FastAPI service exposing profiling, drift, quality and forecast endpoints."""

from __future__ import annotations

from dataclasses import asdict

import pandas as pd
from fastapi import Depends, FastAPI

from tsmonitor.application.drift import detect_drift
from tsmonitor.application.forecast import detect_degradation, evaluate_forecast
from tsmonitor.application.profiling import profile_series
from tsmonitor.application.quality import assess_quality
from tsmonitor.interfaces.container import Container, get_container
from tsmonitor.interfaces.schemas import DriftRequest, ForecastRequest, SeriesRequest

app = FastAPI(
    title="Time Series Quality & Drift Monitoring Toolkit",
    version="0.1.0",
    description="Monitor data quality, distribution/concept drift and forecast degradation.",
)

_LAST_ALERTS: list[dict] = []


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/profile", tags=["profiling"])
def profile(req: SeriesRequest) -> dict:
    s = pd.Series(req.values)
    return asdict(profile_series(s, period=req.period))


@app.post("/quality", tags=["quality"])
def quality(req: SeriesRequest, container: Container = Depends(get_container)) -> dict:
    s = pd.Series(req.values)
    report = assess_quality(s)
    alerts = container.alert_engine.evaluate(
        {"missing_ratio": report.missing_ratio, "outlier_ratio": report.outlier_ratio}
    )
    _record(alerts)
    return {"quality": asdict(report), "alerts": [asdict(a) for a in alerts]}


@app.post("/drift", tags=["drift"])
def drift(req: DriftRequest, container: Container = Depends(get_container)) -> dict:
    report = detect_drift(req.reference, req.current, container.config.drift.psi_threshold)
    alerts = container.alert_engine.evaluate({"drift_score": report.drift_score})
    _record(alerts)
    return {"drift": asdict(report), "alerts": [asdict(a) for a in alerts]}


@app.post("/forecast-monitor", tags=["forecast"])
def forecast_monitor(req: ForecastRequest, container: Container = Depends(get_container)) -> dict:
    report = evaluate_forecast(req.y_true, req.y_pred)
    degraded, change = detect_degradation(req.y_true, req.y_pred, req.window)
    alerts = container.alert_engine.evaluate({"smape_change": change})
    _record(alerts)
    return {
        "forecast": asdict(report),
        "degraded": degraded,
        "smape_change_pct": change,
        "alerts": [asdict(a) for a in alerts],
    }


@app.get("/alerts", tags=["alerts"])
def alerts() -> dict:
    return {"active": _LAST_ALERTS}


def _record(alerts: list) -> None:
    for a in alerts:
        _LAST_ALERTS.append(asdict(a))
    del _LAST_ALERTS[:-100]  # keep last 100


def run() -> None:
    import uvicorn

    uvicorn.run("tsmonitor.interfaces.api:app", host="0.0.0.0", port=8000, reload=False)
