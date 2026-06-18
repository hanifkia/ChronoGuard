"""Forecast performance metrics and rolling degradation detection."""

from __future__ import annotations

import numpy as np

from tsmonitor.domain.models import ForecastReport


def _safe(arr: np.ndarray) -> np.ndarray:
    return np.asarray(arr, dtype=float)


def mae(y: np.ndarray, yhat: np.ndarray) -> float:
    return float(np.mean(np.abs(y - yhat)))


def rmse(y: np.ndarray, yhat: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


def smape(y: np.ndarray, yhat: np.ndarray) -> float:
    denom = np.abs(y) + np.abs(yhat)
    denom[denom == 0] = 1e-9
    return float(np.mean(2.0 * np.abs(y - yhat) / denom) * 100)


def mape(y: np.ndarray, yhat: np.ndarray) -> float:
    y = y.copy()
    y[y == 0] = 1e-9
    return float(np.mean(np.abs((y - yhat) / y)) * 100)


def wape(y: np.ndarray, yhat: np.ndarray) -> float:
    s = np.sum(np.abs(y))
    return float(np.sum(np.abs(y - yhat)) / s * 100) if s else 0.0


def evaluate_forecast(y_true, y_pred) -> ForecastReport:
    y, yhat = _safe(y_true), _safe(y_pred)
    return ForecastReport(
        mae=mae(y, yhat),
        rmse=rmse(y, yhat),
        smape=smape(y, yhat),
        mape=mape(y, yhat),
        wape=wape(y, yhat),
    )


def rolling_smape(y, yhat, window: int = 24) -> list[float]:
    y, yhat = _safe(y), _safe(yhat)
    out: list[float] = []
    for i in range(window, len(y) + 1):
        out.append(smape(y[i - window : i], yhat[i - window : i]))
    return out


def detect_degradation(
    y, yhat, window: int = 24, threshold_pct: float = 20.0
) -> tuple[bool, float]:
    """Compare recent vs. baseline SMAPE; return (degraded, change_pct)."""
    rolls = rolling_smape(y, yhat, window)
    if len(rolls) < 2:
        return False, 0.0
    baseline, recent = rolls[0], rolls[-1]
    change = (recent - baseline) / baseline * 100 if baseline else 0.0
    return change > threshold_pct, float(change)
