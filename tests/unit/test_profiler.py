"""Unit tests for the StatisticalProfiler."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ts_monitor.infrastructure.profiling.statistical_profiler import StatisticalProfiler


@pytest.fixture
def profiler():
    return StatisticalProfiler(seasonal_period=24)


@pytest.fixture
def timestamps():
    return pd.date_range("2024-01-01", periods=240, freq="1H")


@pytest.fixture
def stationary_values():
    rng = np.random.default_rng(42)
    return rng.normal(loc=50.0, scale=5.0, size=240)


@pytest.fixture
def trending_values():
    """Linear uptrend + noise."""
    rng = np.random.default_rng(42)
    t = np.arange(240, dtype=float)
    return t * 0.5 + rng.normal(0, 2, 240)


@pytest.fixture
def seasonal_values():
    """Clear daily seasonality."""
    t = np.arange(240, dtype=float)
    return (
        50
        + 10 * np.sin(2 * np.pi * t / 24)
        + np.random.default_rng(0).normal(0, 1, 240)
    )


class TestStatisticalProfilerBasics:

    def test_profile_returns_correct_series_name(
        self, profiler, timestamps, stationary_values
    ):
        profile = profiler.profile("my_series", stationary_values, timestamps)
        assert profile.series_name == "my_series"

    def test_n_samples_correct(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert profile.n_samples == 240

    def test_window_start_end_correct(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert profile.window_start is not None
        assert profile.window_end is not None
        # Start should be before end
        assert profile.window_start <= profile.window_end

    def test_mean_close_to_true_mean(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert abs(profile.mean - 50.0) < 2.0

    def test_std_close_to_true_std(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert abs(profile.std - 5.0) < 1.0

    def test_skewness_near_zero_for_normal(
        self, profiler, timestamps, stationary_values
    ):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert abs(profile.skewness) < 0.5

    def test_kurtosis_near_zero_for_normal(
        self, profiler, timestamps, stationary_values
    ):
        """Fisher's excess kurtosis for a normal is ~0."""
        profile = profiler.profile("s", stationary_values, timestamps)
        assert abs(profile.kurtosis) < 1.5

    def test_entropy_positive(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert profile.entropy > 0.0

    def test_snr_non_negative(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert profile.snr >= 0.0


class TestStationarityTests:

    def test_stationary_series_flagged_stationary(
        self, profiler, timestamps, stationary_values
    ):
        profile = profiler.profile("s", stationary_values, timestamps)
        # A pure normal series should pass ADF at p < 0.05
        assert profile.adf_is_stationary is True

    def test_random_walk_may_be_non_stationary(self, profiler, timestamps):
        rng = np.random.default_rng(0)
        random_walk = np.cumsum(rng.normal(0, 1, 240))
        profile = profiler.profile("s", random_walk, timestamps)
        # Random walk typically fails stationarity — not guaranteed but very likely
        # We just check that the field is a bool and doesn't raise
        assert isinstance(profile.adf_is_stationary, bool)
        assert isinstance(profile.kpss_is_stationary, bool)

    def test_returns_none_p_value_when_insufficient_data(self, profiler):
        """With fewer than 20 samples, tests may not run."""
        ts = pd.date_range("2024-01-01", periods=5, freq="1H")
        values = np.array([1.0, 2.0, 3.0, 2.0, 1.0])
        profile = profiler.profile("s", values, ts)
        # Should not raise; p_values may be None
        assert profile is not None


class TestTrendAndSeasonality:

    def test_high_trend_strength_for_trending_series(
        self, profiler, timestamps, trending_values
    ):
        profile = profiler.profile("s", trending_values, timestamps)
        assert profile.trend_strength > 0.5

    def test_high_seasonality_for_seasonal_series(
        self, profiler, timestamps, seasonal_values
    ):
        profile = profiler.profile("s", seasonal_values, timestamps)
        assert profile.seasonality_strength > 0.3

    def test_trend_strength_in_range(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert 0.0 <= profile.trend_strength <= 1.0

    def test_seasonality_strength_in_range(
        self, profiler, timestamps, stationary_values
    ):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert 0.0 <= profile.seasonality_strength <= 1.0


class TestAutocorrelation:

    def test_acf_lag1_in_range(self, profiler, timestamps, stationary_values):
        profile = profiler.profile("s", stationary_values, timestamps)
        assert -1.0 <= profile.autocorrelation_lag1 <= 1.0

    def test_acf_lag24_in_range(self, profiler, timestamps, seasonal_values):
        profile = profiler.profile("s", seasonal_values, timestamps)
        assert -1.0 <= profile.autocorrelation_lag24 <= 1.0

    def test_seasonal_series_high_acf_at_seasonal_lag(
        self, profiler, timestamps, seasonal_values
    ):
        """Daily seasonal series should have high ACF at lag 24."""
        profile = profiler.profile("s", seasonal_values, timestamps)
        assert profile.autocorrelation_lag24 > 0.5

    def test_iid_noise_low_acf(self, profiler, timestamps):
        rng = np.random.default_rng(99)
        iid_noise = rng.normal(0, 1, 240)
        profile = profiler.profile("s", iid_noise, timestamps)
        assert abs(profile.autocorrelation_lag1) < 0.3


class TestProfileToDict:

    def test_to_dict_contains_required_keys(
        self, profiler, timestamps, stationary_values
    ):
        profile = profiler.profile("s", stationary_values, timestamps)
        d = profile.to_dict()

        required_keys = [
            "series_name",
            "n_samples",
            "window_start",
            "window_end",
            "mean",
            "std",
            "min",
            "max",
            "skewness",
            "kurtosis",
            "adf_is_stationary",
            "adf_p_value",
            "kpss_is_stationary",
            "kpss_p_value",
            "trend_strength",
            "seasonality_strength",
            "autocorrelation_lag1",
            "autocorrelation_lag24",
            "entropy",
            "snr",
        ]
        for key in required_keys:
            assert key in d, f"Missing key in profile dict: {key}"

    def test_to_dict_values_are_json_serialisable(
        self, profiler, timestamps, stationary_values
    ):
        import json

        profile = profiler.profile("s", stationary_values, timestamps)
        d = profile.to_dict()
        # Should not raise
        json.dumps(d)
