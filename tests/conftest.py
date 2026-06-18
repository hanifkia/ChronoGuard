"""
Shared test fixtures for all test modules.

Design decision: All fixtures create clean, deterministic synthetic data.
No external files or network calls required for the test suite.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig


@pytest.fixture
def rng() -> np.random.Generator:
    return np.random.default_rng(seed=42)


@pytest.fixture
def clean_series(rng) -> TimeSeries:
    """A clean, stationary time series with no anomalies."""
    n = 500
    index = pd.date_range("2024-01-01", periods=n, freq="1H")
    values = pd.Series(
        rng.normal(loc=100.0, scale=10.0, size=n),
        index=index,
        dtype=float,
    )
    metadata = TimeSeriesMetadata(
        name="clean_series",
        source="test",
        expected_frequency="1H",
    )
    return TimeSeries(data=values, metadata=metadata)


@pytest.fixture
def series_with_missing(rng) -> TimeSeries:
    """Series with 10% randomly missing values and one large gap."""
    n = 500
    index = pd.date_range("2024-01-01", periods=n, freq="1H")
    values = rng.normal(loc=100.0, scale=10.0, size=n)

    # Random missings
    missing_mask = rng.random(n) < 0.10
    values[missing_mask] = np.nan

    # Consecutive block of 15 NaNs
    values[200:215] = np.nan

    series = pd.Series(values, index=index)
    metadata = TimeSeriesMetadata(
        name="missing_series", source="test", expected_frequency="1H"
    )
    return TimeSeries(data=series, metadata=metadata)


@pytest.fixture
def series_with_outliers(rng) -> TimeSeries:
    """Series with injected point outliers."""
    n = 500
    index = pd.date_range("2024-01-01", periods=n, freq="1H")
    values = rng.normal(loc=100.0, scale=10.0, size=n)

    # Inject 10 extreme outliers
    outlier_idx = rng.choice(n, size=10, replace=False)
    values[outlier_idx] = rng.choice([500.0, -300.0], size=10)

    series = pd.Series(values, index=index)
    metadata = TimeSeriesMetadata(name="outlier_series", source="test")
    return TimeSeries(data=series, metadata=metadata)


@pytest.fixture
def drifted_series(rng) -> tuple[TimeSeries, TimeSeries]:
    """Reference and current series where current has shifted mean (+50)."""
    n = 300
    ref_index = pd.date_range("2024-01-01", periods=n, freq="1H")
    cur_index = pd.date_range("2024-02-01", periods=n, freq="1H")

    ref_values = pd.Series(rng.normal(100, 10, n), index=ref_index)
    cur_values = pd.Series(rng.normal(150, 10, n), index=cur_index)  # +50 shift

    meta_ref = TimeSeriesMetadata(name="ref", source="test")
    meta_cur = TimeSeriesMetadata(name="cur", source="test")

    return (
        TimeSeries(data=ref_values, metadata=meta_ref),
        TimeSeries(data=cur_values, metadata=meta_cur),
    )


@pytest.fixture
def stable_series_pair(rng) -> tuple[TimeSeries, TimeSeries]:
    """Reference and current from the same distribution (no drift)."""
    n = 300
    ref_index = pd.date_range("2024-01-01", periods=n, freq="1H")
    cur_index = pd.date_range("2024-02-01", periods=n, freq="1H")

    ref_values = pd.Series(rng.normal(100, 10, n), index=ref_index)
    cur_values = pd.Series(rng.normal(100, 10, n), index=cur_index)

    meta = TimeSeriesMetadata(name="stable", source="test")
    return (
        TimeSeries(data=ref_values, metadata=meta),
        TimeSeries(data=cur_values, metadata=meta),
    )


@pytest.fixture
def default_config() -> MonitoringConfig:
    return MonitoringConfig.default()
