"""Automatic time-series profiling."""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

from tsmonitor.application.drift import seasonal_strength
from tsmonitor.application.quality import assess_quality
from tsmonitor.domain.models import StationarityReport, TimeSeriesProfile


def check_stationarity(values: np.ndarray) -> StationarityReport:
    adf_p, kpss_p = 1.0, 0.0
    try:
        adf_p = float(adfuller(values, autolag="AIC")[1])
    except Exception:
        pass
    try:
        kpss_p = float(kpss(values, regression="c", nlags="auto")[1])
    except Exception:
        pass
    is_stationary = adf_p < 0.05 and kpss_p > 0.05
    return StationarityReport(adf_pvalue=adf_p, kpss_pvalue=kpss_p, is_stationary=is_stationary)


def trend_strength(values: np.ndarray) -> float:
    n = len(values)
    if n < 3:
        return 0.0
    x = np.arange(n)
    slope, *_ = np.polyfit(x, values, 1)
    fitted = np.polyval([slope, np.mean(values)], x)
    resid = values - fitted
    var_resid, var_total = np.var(resid), np.var(values)
    return float(max(0.0, 1.0 - var_resid / var_total)) if var_total > 0 else 0.0


def profile_series(series: pd.Series, period: int = 24) -> TimeSeriesProfile:
    """Build a full TimeSeriesProfile from a raw series."""
    quality = assess_quality(series)
    clean = series.dropna().to_numpy(dtype=float)

    stationarity = check_stationarity(clean).is_stationary if clean.size > 10 else False
    seas = seasonal_strength(clean, period) if clean.size >= 2 * period else 0.0
    trend = trend_strength(clean)

    return TimeSeriesProfile(
        seasonality_strength=seas,
        trend_strength=trend,
        stationarity=stationarity,
        snr=quality.snr,
        snr_quality=quality.snr_quality,
        quality=quality,
    )
