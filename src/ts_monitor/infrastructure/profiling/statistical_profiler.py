"""
Statistical profiler for time series.

Computes a comprehensive statistical fingerprint of a time series,
capturing stationarity, seasonality, trend, autocorrelation,
entropy, and noise characteristics.

These metrics are stored as historical snapshots and compared over time
to detect gradual distributional shifts that single-point tests might miss.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd
from scipy.stats import entropy as scipy_entropy


@dataclass
class StatisticalProfile:
    """
    Complete statistical profile for one observation window.
    All float values are rounded to 6 decimal places for storage efficiency.
    """

    series_name: str
    n_samples: int
    window_start: str
    window_end: str

    # Central tendency
    mean: float
    median: float
    std: float
    variance: float
    cv: float  # Coefficient of variation

    # Distribution shape
    skewness: float
    kurtosis: float
    min_value: float
    max_value: float
    p5: float
    p25: float
    p75: float
    p95: float

    # Time series specific
    autocorrelation_lag1: float
    autocorrelation_lag7: float
    autocorrelation_lag24: float

    # Stationarity
    adf_statistic: Optional[float]
    adf_p_value: Optional[float]
    adf_is_stationary: Optional[bool]
    kpss_statistic: Optional[float]
    kpss_p_value: Optional[float]
    kpss_is_stationary: Optional[bool]

    # Signal characteristics
    snr: float  # Signal-to-Noise Ratio
    entropy: float  # Shannon entropy (on binned values)
    trend_strength: float  # 0 = no trend, 1 = pure trend
    seasonality_strength: float  # 0 = no seasonality, 1 = pure seasonality

    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items()}
        d["computed_at"] = self.computed_at.isoformat()
        return d


class StatisticalProfiler:
    """
    Computes the full statistical profile of a time series window.

    Design decision: This class is intentionally stateless (pure function design).
    Each call to profile() is independent, enabling parallel profiling
    of multiple series without shared state issues.
    """

    def __init__(
        self,
        run_stationarity: bool = True,
        run_decomposition: bool = True,
        seasonal_period: int = 24,
    ) -> None:
        self.run_stationarity = run_stationarity
        self.run_decomposition = run_decomposition
        self.seasonal_period = seasonal_period

    def profile(
        self,
        series_name: str,
        values: np.ndarray,
        timestamps: Optional[pd.DatetimeIndex] = None,
    ) -> StatisticalProfile:
        """Generate a complete statistical profile."""

        clean = values[~np.isnan(values)]

        if len(clean) < 10:
            raise ValueError(
                f"Too few non-NaN values ({len(clean)}) to profile series '{series_name}'"
            )

        # --- Basic statistics ---
        mean = float(np.mean(clean))
        std = float(np.std(clean))
        variance = float(np.var(clean))
        cv = float(std / abs(mean)) if abs(mean) > 1e-8 else 0.0

        percentiles = np.percentile(clean, [5, 25, 75, 95])

        # --- Autocorrelation ---
        def safe_acf(lag: int) -> float:
            if len(clean) <= lag:
                return 0.0
            s = pd.Series(clean)
            return float(s.autocorr(lag=lag))

        # --- Stationarity ---
        adf_stat = adf_p = adf_stationary = None
        kpss_stat = kpss_p = kpss_stationary = None

        if self.run_stationarity and len(clean) >= 20:
            adf_stat, adf_p, adf_stationary, kpss_stat, kpss_p, kpss_stationary = (
                self._run_stationarity_tests(clean)
            )

        # --- Signal-to-Noise Ratio ---
        snr = self._compute_snr(clean)

        # --- Shannon Entropy ---
        ent = self._compute_entropy(clean)

        # --- Trend and Seasonality Strength via STL decomposition ---
        trend_strength = seasonality_strength = 0.0
        if self.run_decomposition and len(clean) >= self.seasonal_period * 2:
            trend_strength, seasonality_strength = self._compute_stl_strengths(
                clean, self.seasonal_period
            )

        window_start = timestamps[0].isoformat() if timestamps is not None else ""
        window_end = timestamps[-1].isoformat() if timestamps is not None else ""

        return StatisticalProfile(
            series_name=series_name,
            n_samples=len(clean),
            window_start=window_start,
            window_end=window_end,
            mean=round(mean, 6),
            median=round(float(np.median(clean)), 6),
            std=round(std, 6),
            variance=round(variance, 6),
            cv=round(cv, 6),
            skewness=round(float(pd.Series(clean).skew()), 6),
            kurtosis=round(float(pd.Series(clean).kurtosis()), 6),
            min_value=round(float(clean.min()), 6),
            max_value=round(float(clean.max()), 6),
            p5=round(float(percentiles[0]), 6),
            p25=round(float(percentiles[1]), 6),
            p75=round(float(percentiles[2]), 6),
            p95=round(float(percentiles[3]), 6),
            autocorrelation_lag1=round(safe_acf(1), 6),
            autocorrelation_lag7=round(safe_acf(7), 6),
            autocorrelation_lag24=round(safe_acf(24), 6),
            adf_statistic=adf_stat,
            adf_p_value=adf_p,
            adf_is_stationary=adf_stationary,
            kpss_statistic=kpss_stat,
            kpss_p_value=kpss_p,
            kpss_is_stationary=kpss_stationary,
            snr=round(snr, 6),
            entropy=round(ent, 6),
            trend_strength=round(trend_strength, 6),
            seasonality_strength=round(seasonality_strength, 6),
        )

    def _run_stationarity_tests(self, values: np.ndarray) -> tuple:
        """Run ADF and KPSS tests with graceful error handling."""
        from statsmodels.tsa.stattools import adfuller, kpss

        adf_stat = adf_p = adf_stationary = None
        kpss_stat = kpss_p = kpss_stationary = None

        try:
            adf_result = adfuller(values, autolag="AIC")
            adf_stat = float(adf_result[0])
            adf_p = float(adf_result[1])
            adf_stationary = adf_p < 0.05  # Reject null of unit root → stationary
        except Exception:
            pass

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                kpss_result = kpss(values, regression="c", nlags="auto")
            kpss_stat = float(kpss_result[0])
            kpss_p = float(kpss_result[1])
            kpss_stationary = kpss_p > 0.05  # Fail to reject null of stationarity
        except Exception:
            pass

        return adf_stat, adf_p, adf_stationary, kpss_stat, kpss_p, kpss_stationary

    def _compute_snr(self, values: np.ndarray) -> float:
        """
        Signal-to-Noise Ratio using the mean/std ratio.
        Higher SNR = cleaner signal, easier to forecast.
        """
        std = float(np.std(values))
        if std == 0:
            return float("inf")
        return float(abs(np.mean(values)) / std)

    def _compute_entropy(self, values: np.ndarray, n_bins: int = 20) -> float:
        """
        Shannon entropy on histogram of values.
        High entropy = more uniform distribution = more unpredictable signal.
        """
        counts, _ = np.histogram(values, bins=n_bins)
        probabilities = counts / counts.sum()
        probabilities = probabilities[probabilities > 0]
        return float(scipy_entropy(probabilities))

    def _compute_stl_strengths(
        self, values: np.ndarray, period: int
    ) -> tuple[float, float]:
        """
        Compute trend and seasonality strengths using STL decomposition.

        Strength metric from Hyndman & Athanasopoulos "Forecasting: P&P":
        - Trend strength = max(0, 1 - Var(Remainder) / Var(Trend + Remainder))
        - Seasonality strength = max(0, 1 - Var(Remainder) / Var(Seasonal + Remainder))
        """
        try:
            from statsmodels.tsa.seasonal import STL

            stl = STL(values, period=period, robust=True)
            result = stl.fit()

            var_remainder = float(np.var(result.resid))
            var_trend_resid = float(np.var(result.trend + result.resid))
            var_season_resid = float(np.var(result.seasonal + result.resid))

            trend_strength = max(0.0, 1 - var_remainder / (var_trend_resid + 1e-8))
            season_strength = max(0.0, 1 - var_remainder / (var_season_resid + 1e-8))

            return trend_strength, season_strength
        except Exception:
            return 0.0, 0.0
