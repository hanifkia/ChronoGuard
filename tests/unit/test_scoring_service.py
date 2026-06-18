"""Unit tests for the ScoringService."""

import pytest

from ts_monitor.application.services.scoring_service import ScoringService


class TestScoringService:

    @pytest.fixture
    def service(self):
        return ScoringService(
            quality_weight=0.35,
            drift_weight=0.25,
            forecast_weight=0.40,
        )

    def test_perfect_system_scores_high(self, service):
        scores = service.compute(
            series_name="test",
            missing_rate=0.0,
            outlier_rate=0.0,
            frequency_consistent=True,
            duplicate_rate=0.0,
            drift_severities=[0.0, 0.0],
            forecast_smape=0.01,
            degradation_factor=1.0,
        )
        assert scores.overall_reliability_score >= 90
        assert scores.data_quality_score >= 95
        assert scores.drift_risk_score <= 5
        assert scores.forecast_health_score >= 90

    def test_degraded_system_scores_low(self, service):
        scores = service.compute(
            series_name="test",
            missing_rate=0.30,
            outlier_rate=0.20,
            frequency_consistent=False,
            duplicate_rate=0.10,
            drift_severities=[0.9, 0.85, 0.8],
            forecast_smape=0.50,
            degradation_factor=3.0,
        )
        assert scores.overall_reliability_score < 40
        assert scores.reliability_band in ("ORANGE", "RED")

    def test_reliability_band_green(self, service):
        scores = service.compute(
            series_name="test",
            missing_rate=0.001,
            drift_severities=[0.0],
            forecast_smape=0.02,
        )
        assert scores.reliability_band == "GREEN"

    def test_reliability_band_red(self, service):
        scores = service.compute(
            series_name="test",
            missing_rate=0.40,
            frequency_consistent=False,
            drift_severities=[1.0, 1.0],
            forecast_smape=0.80,
            degradation_factor=5.0,
        )
        assert scores.reliability_band == "RED"

    def test_all_scores_in_valid_range(self, service):
        import random

        rng = random.Random(42)

        for _ in range(50):
            scores = service.compute(
                series_name="test",
                missing_rate=rng.uniform(0, 0.5),
                outlier_rate=rng.uniform(0, 0.3),
                frequency_consistent=rng.choice([True, False]),
                duplicate_rate=rng.uniform(0, 0.2),
                drift_severities=[rng.uniform(0, 1) for _ in range(3)],
                forecast_smape=rng.uniform(0, 0.8),
                degradation_factor=rng.uniform(0.8, 4.0),
            )
            assert 0 <= scores.data_quality_score <= 100
            assert 0 <= scores.drift_risk_score <= 100
            assert 0 <= scores.forecast_health_score <= 100
            assert 0 <= scores.overall_reliability_score <= 100

    def test_no_drift_severities_handled(self, service):
        scores = service.compute(series_name="test")
        assert scores.drift_risk_score == 0.0

    def test_to_dict_contains_all_fields(self, service):
        scores = service.compute(series_name="test")
        d = scores.to_dict()
        required_keys = [
            "series_name",
            "data_quality_score",
            "drift_risk_score",
            "forecast_health_score",
            "overall_reliability_score",
            "missing_rate",
            "outlier_rate",
        ]
        for key in required_keys:
            assert key in d
