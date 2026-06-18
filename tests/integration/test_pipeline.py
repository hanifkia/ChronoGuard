"""
Integration tests: run the full monitoring pipeline end-to-end
and verify all outputs are structurally correct.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ts_monitor.application.services.orchestrator import MonitoringOrchestrator
from ts_monitor.domain.entities.monitoring_result import MonitoringResult
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig


@pytest.fixture
def config():
    return MonitoringConfig.default()


@pytest.fixture
def orchestrator(config):
    return MonitoringOrchestrator.build(config)


@pytest.fixture
def clean_pair(rng=np.random.default_rng(42)):
    """Reference and current series — same distribution, no drift."""
    from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata

    n = 400
    ref_idx = pd.date_range("2024-01-01", periods=n, freq="1H")
    cur_idx = pd.date_range("2024-03-01", periods=n, freq="1H")

    ref = TimeSeries(
        data=pd.Series(rng.normal(100, 10, n), index=ref_idx),
        metadata=TimeSeriesMetadata(
            name="sensor_A", source="test", expected_frequency="1H"
        ),
    )
    cur = TimeSeries(
        data=pd.Series(rng.normal(100, 10, n), index=cur_idx),
        metadata=TimeSeriesMetadata(
            name="sensor_A", source="test", expected_frequency="1H"
        ),
    )
    return ref, cur


@pytest.fixture
def drifted_pair(rng=np.random.default_rng(7)):
    """Reference and current with strong distribution shift."""
    from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata

    n = 400
    ref_idx = pd.date_range("2024-01-01", periods=n, freq="1H")
    cur_idx = pd.date_range("2024-03-01", periods=n, freq="1H")

    ref = TimeSeries(
        data=pd.Series(rng.normal(100, 10, n), index=ref_idx),
        metadata=TimeSeriesMetadata(
            name="sensor_B", source="test", expected_frequency="1H"
        ),
    )
    cur = TimeSeries(
        data=pd.Series(rng.normal(200, 10, n), index=cur_idx),
        metadata=TimeSeriesMetadata(
            name="sensor_B", source="test", expected_frequency="1H"
        ),
    )
    return ref, cur


# ── Basic pipeline execution ──────────────────────────────────────────────────


class TestPipelineExecution:

    def test_returns_monitoring_result(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert isinstance(result, MonitoringResult)

    def test_series_name_preserved(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.series_name == "sensor_A"

    def test_quality_report_present(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.quality_report is not None

    def test_profile_present(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.profile is not None
        assert result.profile.n_samples == 400

    def test_drift_results_populated_with_reference(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert len(result.drift_results) > 0

    def test_drift_results_empty_without_reference(self, orchestrator, clean_pair):
        _, cur = clean_pair
        result = orchestrator.run(current=cur, reference=None)
        assert result.drift_results == []

    def test_concept_drift_results_populated(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert isinstance(result.concept_drift_results, list)

    def test_reliability_scores_present(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.reliability_scores is not None
        assert 0 <= result.reliability_scores.overall_reliability_score <= 100

    def test_alerts_is_list(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert isinstance(result.alerts, list)


# ── Quality output correctness ────────────────────────────────────────────────


class TestQualityOutput:

    def test_clean_series_has_low_missing_rate(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        qr = result.quality_report
        assert qr.missing.missing_rate == 0.0

    def test_clean_series_has_high_quality_score(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.quality_report.quality_score >= 80

    def test_series_with_missings_detected(self, orchestrator):
        """Inject missings and verify quality score penalised."""
        from ts_monitor.domain.entities.time_series import (
            TimeSeries,
            TimeSeriesMetadata,
        )

        rng = np.random.default_rng(0)
        n = 400
        idx = pd.date_range("2024-01-01", periods=n, freq="1H")
        values = rng.normal(100, 10, n).astype(float)
        values[::5] = np.nan  # 20% missing

        cur = TimeSeries(
            data=pd.Series(values, index=idx),
            metadata=TimeSeriesMetadata(name="bad_series", source="test"),
        )
        result = orchestrator.run(current=cur)
        assert result.quality_report.missing.missing_rate > 0.15
        assert result.quality_report.quality_score < 80


# ── Drift output correctness ──────────────────────────────────────────────────


class TestDriftOutput:

    def test_no_drift_detected_for_stable_pair(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        # Most detectors should NOT trigger for same distribution
        n_drifted = sum(1 for r in result.drift_results if r.drift_detected)
        assert n_drifted <= 1  # Allow at most 1 false positive

    def test_drift_detected_for_drifted_pair(self, orchestrator, drifted_pair):
        ref, cur = drifted_pair
        result = orchestrator.run(current=cur, reference=ref)
        n_drifted = sum(1 for r in result.drift_results if r.drift_detected)
        # At least 3 out of 4 detectors should fire for a +100 mean shift
        assert n_drifted >= 3

    def test_drift_triggers_alerts(self, orchestrator, drifted_pair):
        ref, cur = drifted_pair
        result = orchestrator.run(current=cur, reference=ref)
        drift_alerts = [a for a in result.alerts if a.category == "DRIFT"]
        assert len(drift_alerts) >= 1

    def test_drift_lowers_reliability_score(
        self, orchestrator, clean_pair, drifted_pair
    ):
        ref_c, cur_c = clean_pair
        ref_d, cur_d = drifted_pair

        result_clean = orchestrator.run(current=cur_c, reference=ref_c)
        result_drifted = orchestrator.run(current=cur_d, reference=ref_d)

        clean_score = result_clean.reliability_scores.overall_reliability_score
        drifted_score = result_drifted.reliability_scores.overall_reliability_score
        assert drifted_score < clean_score


# ── Forecast health integration ───────────────────────────────────────────────


class TestForecastHealthIntegration:

    def test_no_forecast_health_when_not_supplied(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        assert result.forecast_health is None

    def test_forecast_health_present_when_supplied(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        rng = np.random.default_rng(5)
        actual = np.abs(rng.normal(100, 10, 400)) + 1.0
        forecast = np.abs(actual + rng.normal(0, 5, 400))
        result = orchestrator.run(
            current=cur,
            reference=ref,
            actuals=actual,
            forecasts=forecast,
        )
        assert result.forecast_health is not None
        assert 0 <= result.forecast_health.health_score <= 100

    def test_bad_forecast_lowers_reliability(self, orchestrator, clean_pair):
        ref, cur = clean_pair
        rng = np.random.default_rng(3)
        actual = np.abs(rng.normal(100, 10, 400)) + 1.0
        bad_fcst = np.abs(rng.normal(500, 100, 400)) + 1.0

        result = orchestrator.run(
            current=cur,
            reference=ref,
            actuals=actual,
            forecasts=bad_fcst,
        )
        assert result.reliability_scores.forecast_health_score < 50


# ── Serialisation ─────────────────────────────────────────────────────────────


class TestResultSerialisation:

    def test_quality_report_to_dict(self, orchestrator, clean_pair):
        import json

        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        d = result.quality_report.to_dict()
        json.dumps(d)  # Must be JSON-serialisable without raising

    def test_profile_to_dict(self, orchestrator, clean_pair):
        import json

        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        d = result.profile.to_dict()
        json.dumps(d, default=str)

    def test_drift_results_to_dict(self, orchestrator, clean_pair):
        import json

        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        for r in result.drift_results:
            json.dumps(r.to_dict(), default=str)

    def test_reliability_scores_to_dict(self, orchestrator, clean_pair):
        import json

        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        d = result.reliability_scores.to_dict()
        json.dumps(d, default=str)

    def test_alerts_to_dict(self, orchestrator, clean_pair):
        import json

        ref, cur = clean_pair
        result = orchestrator.run(current=cur, reference=ref)
        for alert in result.alerts:
            json.dumps(alert.to_dict(), default=str)
