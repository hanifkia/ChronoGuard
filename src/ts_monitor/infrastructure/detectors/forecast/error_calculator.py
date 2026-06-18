"""
Forecast error calculation and degradation detection.

Implements all standard forecasting error metrics used in production:
MAE, RMSE, MAPE, SMAPE, WAPE.

Design decision: We implement these from scratch rather than using sklearn
to maintain full control over edge case handling (zeros, NaN, infinities)
which are common in production forecasting pipelines.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from ts_monitor.domain.entities.forecast_result import (
    ForecastMetrics,
    ForecastHealthResult,
)


class ForecastErrorCalculator:
    """
    Computes forecast error metrics and detects performance degradation.

    Design decision: All metrics handle zero-values gracefully.
    MAPE with actual=0 is undefined; we use SMAPE as the primary
    scale-independent metric for such series.
    """

    def __init__(
        self,
        degradation_threshold: float = 0.3,  # 30% degradation triggers alert
        smape_alert_threshold: float = 0.15,
    ) -> None:
        self.degradation_threshold = degradation_threshold
        self.smape_alert_threshold = smape_alert_threshold

    def compute_metrics(
        self,
        series_name: str,
        actual: np.ndarray,
        forecast: np.ndarray,
        timestamps: pd.DatetimeIndex | None = None,
    ) -> ForecastMetrics:
        """Compute all error metrics for a single window."""
        actual = np.array(actual, dtype=float)
        forecast = np.array(forecast, dtype=float)

        # Align lengths
        n = min(len(actual), len(forecast))
        actual = actual[:n]
        forecast = forecast[:n]

        # Remove paired NaN
        valid_mask = ~(np.isnan(actual) | np.isnan(forecast))
        actual_clean = actual[valid_mask]
        forecast_clean = forecast[valid_mask]

        if len(actual_clean) == 0:
            raise ValueError(f"No valid (non-NaN) forecast pairs for '{series_name}'")

        mae = self._mae(actual_clean, forecast_clean)
        rmse = self._rmse(actual_clean, forecast_clean)
        mape = self._mape(actual_clean, forecast_clean)
        smape = self._smape(actual_clean, forecast_clean)
        wape = self._wape(actual_clean, forecast_clean)

        window_start = datetime.utcnow()
        window_end = datetime.utcnow()
        if timestamps is not None and len(timestamps) >= 2:
            window_start = timestamps[0].to_pydatetime()
            window_end = timestamps[-1].to_pydatetime()

        return ForecastMetrics(
            series_name=series_name,
            n_samples=len(actual_clean),
            mae=mae,
            rmse=rmse,
            mape=mape,
            smape=smape,
            wape=wape,
            window_start=window_start,
            window_end=window_end,
        )

    def assess_health(
        self,
        current_metrics: ForecastMetrics,
        baseline_metrics: ForecastMetrics | None,
    ) -> ForecastHealthResult:
        """
        Compare current forecast performance against baseline.
        Generates a health score and detects degradation.
        """
        alerts_raised = []

        # Baseline comparison
        degradation_detected = False
        degradation_factor = 1.0

        if baseline_metrics is not None:
            degradation_factor = current_metrics.smape / max(
                baseline_metrics.smape, 1e-8
            )

            if degradation_factor > (1 + self.degradation_threshold):
                degradation_detected = True
                alerts_raised.append(
                    f"CRITICAL: SMAPE degraded by {(degradation_factor - 1) * 100:.1f}% "
                    f"(current={current_metrics.smape:.4f}, "
                    f"baseline={baseline_metrics.smape:.4f})"
                )

        # Absolute threshold check
        if current_metrics.smape > self.smape_alert_threshold:
            alerts_raised.append(
                f"WARNING: SMAPE={current_metrics.smape:.4f} exceeds "
                f"threshold={self.smape_alert_threshold:.4f}"
            )

        # Health score: penalize high error rates and degradation
        health_score = self._compute_health_score(current_metrics, degradation_factor)

        return ForecastHealthResult(
            series_name=current_metrics.series_name,
            current_metrics=current_metrics,
            baseline_metrics=baseline_metrics,
            degradation_detected=degradation_detected,
            degradation_factor=degradation_factor,
            health_score=health_score,
            alerts_raised=alerts_raised,
        )

    # --- Error metric implementations ---

    @staticmethod
    def _mae(actual: np.ndarray, forecast: np.ndarray) -> float:
        """Mean Absolute Error — intuitive, same unit as the target."""
        return float(np.mean(np.abs(actual - forecast)))

    @staticmethod
    def _rmse(actual: np.ndarray, forecast: np.ndarray) -> float:
        """Root Mean Squared Error — penalizes large errors more heavily."""
        return float(np.sqrt(np.mean((actual - forecast) ** 2)))

    @staticmethod
    def _mape(actual: np.ndarray, forecast: np.ndarray) -> float:
        """
        Mean Absolute Percentage Error.
        Undefined when actual=0; we skip those pairs.
        """
        nonzero = actual != 0
        if not nonzero.any():
            return float("nan")
        return float(
            np.mean(np.abs((actual[nonzero] - forecast[nonzero]) / actual[nonzero]))
        )

    @staticmethod
    def _smape(actual: np.ndarray, forecast: np.ndarray) -> float:
        """
        Symmetric MAPE — bounded [0, 2], handles zeros better than MAPE.
        Formula: 2 * |A - F| / (|A| + |F|)
        """
        denominator = np.abs(actual) + np.abs(forecast)
        nonzero = denominator != 0
        if not nonzero.any():
            return 0.0
        return float(
            np.mean(
                2 * np.abs(actual[nonzero] - forecast[nonzero]) / denominator[nonzero]
            )
        )

    @staticmethod
    def _wape(actual: np.ndarray, forecast: np.ndarray) -> float:
        """
        Weighted Absolute Percentage Error — robust for demand forecasting.
        Formula: Σ|A - F| / Σ|A|
        """
        total_actual = np.sum(np.abs(actual))
        if total_actual == 0:
            return float("nan")
        return float(np.sum(np.abs(actual - forecast)) / total_actual)

    def _compute_health_score(
        self,
        metrics: ForecastMetrics,
        degradation_factor: float,
    ) -> float:
        """
        Compute a 0-100 health score.
        100 = perfect forecast, 0 = completely broken.
        """
        smape_score = max(0.0, 1.0 - metrics.smape / 0.5) * 50
        degradation_score = max(0.0, 1.0 - (degradation_factor - 1.0)) * 50
        return round(min(100.0, smape_score + degradation_score), 2)
