"""Unit tests for forecast error calculation."""

import numpy as np
import pytest

from ts_monitor.infrastructure.detectors.forecast.error_calculator import (
    ForecastErrorCalculator,
)


@pytest.fixture
def calc():
    return ForecastErrorCalculator(
        degradation_threshold=0.30,
        smape_alert_threshold=0.15,
    )


@pytest.fixture
def perfect_forecast():
    """Actual and forecast arrays that are identical — zero error."""
    actual = np.array([10.0, 20.0, 30.0, 40.0, 50.0] * 20, dtype=float)
    forecast = actual.copy()
    return actual, forecast


@pytest.fixture
def noisy_forecast(rng=np.random.default_rng(42)):
    """Forecast with ~10% typical error."""
    actual = np.abs(rng.normal(loc=100, scale=20, size=200)) + 1.0
    noise = rng.normal(loc=0, scale=10, size=200)
    forecast = np.clip(actual + noise, a_min=0.01, a_max=None)
    return actual, forecast


@pytest.fixture
def terrible_forecast(rng=np.random.default_rng(0)):
    """Forecast that is wildly off from actuals."""
    actual = np.abs(rng.normal(loc=100, scale=10, size=200)) + 1.0
    forecast = np.abs(rng.normal(loc=500, scale=50, size=200)) + 1.0
    return actual, forecast


# ── Metric correctness ────────────────────────────────────────────────────────


class TestForecastErrorMetrics:

    def test_perfect_forecast_zero_errors(self, calc, perfect_forecast):
        actual, forecast = perfect_forecast
        metrics = calc.compute_metrics("s", actual, forecast)

        assert metrics.mae == pytest.approx(0.0, abs=1e-9)
        assert metrics.rmse == pytest.approx(0.0, abs=1e-9)
        assert metrics.mape == pytest.approx(0.0, abs=1e-9)
        assert metrics.smape == pytest.approx(0.0, abs=1e-9)
        assert metrics.wape == pytest.approx(0.0, abs=1e-9)

    def test_mae_less_than_rmse_for_mixed_errors(self, calc, noisy_forecast):
        """RMSE penalises large errors more — so RMSE >= MAE always."""
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.rmse >= metrics.mae

    def test_smape_bounded(self, calc, terrible_forecast):
        """SMAPE should stay in [0, 2]."""
        actual, forecast = terrible_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        assert 0.0 <= metrics.smape <= 2.0

    def test_mape_non_negative(self, calc, noisy_forecast):
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.mape >= 0.0

    def test_wape_non_negative(self, calc, terrible_forecast):
        actual, forecast = terrible_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.wape >= 0.0

    def test_mae_manual_calculation(self, calc):
        actual = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        forecast = np.array([2.0, 2.0, 2.0, 4.0, 4.0])
        expected_mae = np.mean([1.0, 0.0, 1.0, 0.0, 1.0])
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.mae == pytest.approx(expected_mae, rel=1e-6)

    def test_rmse_manual_calculation(self, calc):
        actual = np.array([1.0, 2.0, 3.0])
        forecast = np.array([2.0, 2.0, 2.0])
        expected_rmse = np.sqrt(np.mean([1.0, 0.0, 1.0]))
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.rmse == pytest.approx(expected_rmse, rel=1e-6)

    def test_wape_manual_calculation(self, calc):
        actual = np.array([10.0, 20.0, 30.0])
        forecast = np.array([12.0, 18.0, 33.0])
        expected_wape = np.sum(np.abs(actual - forecast)) / np.sum(np.abs(actual))
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.wape == pytest.approx(expected_wape, rel=1e-6)

    def test_series_name_preserved(self, calc, noisy_forecast):
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("my_series", actual, forecast)
        assert metrics.series_name == "my_series"

    def test_n_samples_correct(self, calc, noisy_forecast):
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.n_samples == len(actual)

    def test_handles_nan_in_actuals(self, calc):
        """NaN pairs should be dropped before computing metrics."""
        actual = np.array([1.0, np.nan, 3.0, 4.0, 5.0])
        forecast = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.n_samples == 4
        assert metrics.mae == pytest.approx(0.0, abs=1e-9)

    def test_handles_nan_in_forecasts(self, calc):
        actual = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        forecast = np.array([1.0, np.nan, 3.0, 4.0, 5.0])
        metrics = calc.compute_metrics("s", actual, forecast)
        assert metrics.n_samples == 4

    def test_all_nan_raises(self, calc):
        actual = np.full(10, np.nan)
        forecast = np.full(10, np.nan)
        with pytest.raises(ValueError, match="No valid"):
            calc.compute_metrics("s", actual, forecast)

    def test_mismatched_lengths_raise(self, calc):
        with pytest.raises(ValueError, match="length"):
            calc.compute_metrics("s", np.ones(10), np.ones(12))

    def test_zero_actual_values_handled(self, calc):
        """MAPE is undefined when actual == 0; should not raise or return inf."""
        actual = np.array([0.0, 0.0, 1.0, 2.0, 3.0])
        forecast = np.array([1.0, 0.5, 1.0, 2.0, 3.0])
        metrics = calc.compute_metrics("s", actual, forecast)
        assert np.isfinite(metrics.mape)

    def test_empty_arrays_raise(self, calc):
        with pytest.raises(ValueError):
            calc.compute_metrics("s", np.array([]), np.array([]))


# ── Health assessment ─────────────────────────────────────────────────────────


class TestForecastHealthAssessment:

    def test_healthy_forecast_no_degradation(self, calc, perfect_forecast):
        actual, forecast = perfect_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        health = calc.assess_health(current_metrics=metrics, baseline_metrics=None)

        assert not health.degradation_detected
        assert health.health_score >= 90
        assert health.degradation_factor == pytest.approx(1.0)

    def test_terrible_forecast_triggers_alert(self, calc, terrible_forecast):
        actual, forecast = terrible_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        health = calc.assess_health(current_metrics=metrics, baseline_metrics=None)

        assert health.health_score < 50
        assert len(health.alerts_raised) > 0

    def test_degradation_detected_vs_baseline(
        self, calc, noisy_forecast, terrible_forecast
    ):
        """Current metrics much worse than baseline → degradation flag."""
        act_b, fc_b = noisy_forecast
        act_c, fc_c = terrible_forecast
        baseline = calc.compute_metrics("s", act_b, fc_b)
        current = calc.compute_metrics("s", act_c, fc_c)
        health = calc.assess_health(current_metrics=current, baseline_metrics=baseline)

        assert health.degradation_detected
        assert health.degradation_factor > 1.30

    def test_no_degradation_when_equal_baseline(self, calc, noisy_forecast):
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        health = calc.assess_health(current_metrics=metrics, baseline_metrics=metrics)

        assert not health.degradation_detected
        assert health.degradation_factor == pytest.approx(1.0, rel=1e-3)

    def test_health_score_in_range(self, calc):
        import random

        rng = random.Random(7)
        for _ in range(20):
            actual = np.abs(np.random.normal(100, 20, 100)) + 1
            forecast = np.abs(
                actual * (1 + np.random.normal(0, rng.uniform(0, 0.5), 100))
            )
            metrics = calc.compute_metrics("s", actual, forecast)
            health = calc.assess_health(current_metrics=metrics, baseline_metrics=None)
            assert 0.0 <= health.health_score <= 100.0

    def test_smape_alert_raised_above_threshold(self, calc, terrible_forecast):
        actual, forecast = terrible_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        health = calc.assess_health(current_metrics=metrics, baseline_metrics=None)

        alert_messages = " ".join(health.alerts_raised).upper()
        assert "SMAPE" in alert_messages or "ERROR" in alert_messages

    def test_health_to_dict_structure(self, calc, noisy_forecast):
        actual, forecast = noisy_forecast
        metrics = calc.compute_metrics("s", actual, forecast)
        health = calc.assess_health(current_metrics=metrics, baseline_metrics=None)
        d = health.to_dict()

        required = [
            "health_score",
            "degradation_detected",
            "degradation_factor",
            "alerts_raised",
            "current_metrics",
        ]
        for key in required:
            assert key in d, f"Missing key: {key}"

    def test_degradation_factor_minimum_is_one_when_better(
        self, calc, terrible_forecast, noisy_forecast
    ):
        """If current is BETTER than baseline, factor should be <= 1 (not clamped to 1)."""
        act_b, fc_b = terrible_forecast
        act_c, fc_c = noisy_forecast
        baseline = calc.compute_metrics("s", act_b, fc_b)
        current = calc.compute_metrics("s", act_c, fc_c)
        health = calc.assess_health(current_metrics=current, baseline_metrics=baseline)

        assert health.degradation_factor <= 1.0
        assert not health.degradation_detected
