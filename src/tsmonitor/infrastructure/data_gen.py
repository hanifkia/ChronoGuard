"""Synthetic dataset generators for the supported business domains."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _index(n: int, freq: str = "h") -> pd.DatetimeIndex:
    return pd.date_range("2024-01-01", periods=n, freq=freq)


def telecom_kpi(n: int = 1000, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    daily = 50 * np.sin(2 * np.pi * t / 24)
    trend = 0.01 * t
    noise = rng.normal(0, 5, n)
    value = 200 + daily + trend + noise
    value[500:520] += 100  # injected anomaly
    return pd.DataFrame({"value": value}, index=_index(n))


def network_traffic(n: int = 1000, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    value = 1000 + 300 * np.sin(2 * np.pi * t / 168) + rng.normal(0, 50, n)
    value[600:] += 400  # distribution drift
    return pd.DataFrame({"value": value}, index=_index(n))


def industrial_sensor(n: int = 1000, seed: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    value = 75 + rng.normal(0, 2, n)
    value[800:] += np.linspace(0, 15, n - 800)  # gradual degradation
    s = pd.Series(value, index=_index(n))
    s.iloc[300:310] = np.nan  # missing block
    return pd.DataFrame({"value": s})


def demand_forecast(n: int = 1000, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    value = 500 + 100 * np.sin(2 * np.pi * t / 24) + 0.05 * t + rng.normal(0, 20, n)
    return pd.DataFrame({"value": value}, index=_index(n))


GENERATORS = {
    "telecom_kpi": telecom_kpi,
    "network_traffic": network_traffic,
    "industrial_sensor": industrial_sensor,
    "demand_forecast": demand_forecast,
}
