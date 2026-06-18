"""Unit tests for all statistical drift detectors."""

from __future__ import annotations

import numpy as np
import pytest

from ts_monitor.infrastructure.detectors.drift.psi_detector import PSIDetector
from ts_monitor.infrastructure.detectors.drift.js_divergence_detector import (
    JSDivergenceDetector,
)
from ts_monitor.infrastructure.detectors.drift.wasserstein_detector import (
    WassersteinDetector,
)
from ts_monitor.infrastructure.detectors.drift.ks_test_detector import KSTestDetector
from ts_monitor.infrastructure.detectors.drift.concept_drift_detector import (
    ADWINDetector,
    PageHinkleyDetector,
    DDMDetector,
)


@pytest.fixture
def rng():
    return np.random.default_rng(42)


@pytest.fixture
def reference(rng):
    return rng.normal(loc=100, scale=10, size=500)


@pytest.fixture
def current_drifted(rng):
    """Current distribution shifted significantly."""
    return rng.normal(loc=160, scale=10, size=500)


@pytest.fixture
def current_stable(rng):
    """Current distribution same as reference."""
    return rng.normal(loc=100, scale=10, size=500)


class TestPSIDetector:

    def test_detects_drift(self, reference, current_drifted):
        detector = PSIDetector(threshold=0.2)
        result = detector.detect(reference, current_drifted, "test_series")
        assert result.drift_detected
        assert result.statistic > 0.2

    def test_no_drift_stable(self, reference, current_stable):
        detector = PSIDetector(threshold=0.2)
        result = detector.detect(reference, current_stable, "test_series")
        assert not result.drift_detected

    def test_severity_range(self, reference, current_drifted):
        detector = PSIDetector(threshold=0.2)
        result = detector.detect(reference, current_drifted, "test_series")
        assert 0.0 <= result.severity <= 1.0

    def test_no_p_value(self, reference, current_stable):
        detector = PSIDetector()
        result = detector.detect(reference, current_stable, "test")
        assert result.p_value is None

    def test_interpretation_in_details(self, reference, current_stable):
        detector = PSIDetector()
        result = detector.detect(reference, current_stable, "test")
        assert "interpretation" in result.details

    def test_handles_nan_values(self, rng):
        ref = rng.normal(100, 10, 500)
        cur = rng.normal(150, 10, 500)
        # Inject NaNs
        ref[::20] = np.nan
        cur[::20] = np.nan
        detector = PSIDetector(threshold=0.2)
        result = detector.detect(ref, cur, "test")  # Should not raise
        assert result is not None


class TestJSDivergenceDetector:

    def test_detects_drift(self, reference, current_drifted):
        detector = JSDivergenceDetector(threshold=0.1)
        result = detector.detect(reference, current_drifted, "test")
        assert result.drift_detected

    def test_no_drift_stable(self, reference, current_stable):
        detector = JSDivergenceDetector(threshold=0.1)
        result = detector.detect(reference, current_stable, "test")
        assert not result.drift_detected

    def test_statistic_bounded(self, reference, current_drifted):
        """JS divergence must be in [0, 1] (using log base 2)."""
        detector = JSDivergenceDetector()
        result = detector.detect(reference, current_drifted, "test")
        assert 0.0 <= result.statistic <= 1.0


class TestWassersteinDetector:

    def test_detects_drift(self, reference, current_drifted):
        detector = WassersteinDetector(threshold=0.1)
        result = detector.detect(reference, current_drifted, "test")
        assert result.drift_detected

    def test_no_drift_stable(self, reference, current_stable):
        detector = WassersteinDetector(threshold=0.1)
        result = detector.detect(reference, current_stable, "test")
        assert not result.drift_detected

    def test_normalized_distance_positive(self, reference, current_drifted):
        detector = WassersteinDetector()
        result = detector.detect(reference, current_drifted, "test")
        assert result.statistic >= 0.0

    def test_details_contain_raw_distance(self, reference, current_drifted):
        detector = WassersteinDetector()
        result = detector.detect(reference, current_drifted, "test")
        assert "raw_distance" in result.details
        assert result.details["raw_distance"] >= 0.0


class TestKSTestDetector:

    def test_detects_drift(self, reference, current_drifted):
        detector = KSTestDetector(statistic_threshold=0.1, p_value_threshold=0.05)
        result = detector.detect(reference, current_drifted, "test")
        assert result.drift_detected

    def test_no_drift_stable(self, reference, current_stable):
        detector = KSTestDetector(statistic_threshold=0.1, p_value_threshold=0.05)
        result = detector.detect(reference, current_stable, "test")
        assert not result.drift_detected

    def test_p_value_present(self, reference, current_stable):
        detector = KSTestDetector()
        result = detector.detect(reference, current_stable, "test")
        assert result.p_value is not None
        assert 0.0 <= result.p_value <= 1.0

    def test_statistic_in_range(self, reference, current_drifted):
        detector = KSTestDetector()
        result = detector.detect(reference, current_drifted, "test")
        assert 0.0 <= result.statistic <= 1.0


class TestADWINDetector:

    def test_detects_concept_drift(self, rng):
        """Feed stable data then a sudden shift."""
        detector = ADWINDetector(delta=0.002)
        # Stable phase
        for _ in range(200):
            detector.update(float(rng.normal(100, 5)))
        # Drift phase
        drift_detected = False
        for _ in range(200):
            if detector.update(float(rng.normal(200, 5))):
                drift_detected = True
                break
        assert drift_detected

    def test_no_drift_stable_stream(self, rng):
        detector = ADWINDetector(delta=0.002)
        detections = []
        for _ in range(500):
            detections.append(detector.update(float(rng.normal(100, 5))))
        # Should have very few or no detections on stable stream
        assert sum(detections) <= 3

    def test_reset_clears_state(self, rng):
        detector = ADWINDetector()
        for _ in range(100):
            detector.update(float(rng.normal(100, 5)))
        detector.reset()
        assert detector._n_processed == 0
        assert len(detector._window) == 0

    def test_get_result_returns_correct_type(self, rng):
        from ts_monitor.domain.entities.drift_result import ConceptDriftResult

        detector = ADWINDetector()
        for _ in range(50):
            detector.update(float(rng.normal(100, 5)))
        result = detector.get_result("test_series")
        assert isinstance(result, ConceptDriftResult)
        assert result.series_name == "test_series"


class TestPageHinkleyDetector:

    def test_detects_mean_shift(self, rng):
        detector = PageHinkleyDetector(threshold=50.0)
        for _ in range(200):
            detector.update(float(rng.normal(0, 1)))
        drift_found = False
        for _ in range(200):
            if detector.update(float(rng.normal(10, 1))):
                drift_found = True
                break
        assert drift_found

    def test_reset(self):
        detector = PageHinkleyDetector()
        for v in [1.0, 2.0, 3.0]:
            detector.update(v)
        detector.reset()
        assert detector._n_processed == 0
        assert detector._ph_sum == 0.0


class TestDDMDetector:

    def test_detects_increasing_error_rate(self, rng):
        """Simulate rising error rate by feeding increasing error values."""
        detector = DDMDetector(warning_level=2.0, drift_level=3.0, min_n_samples=30)
        # Low error phase
        for _ in range(100):
            detector.update(float(rng.random() < 0.05))  # 5% error
        # High error phase
        drift_found = False
        for _ in range(200):
            if detector.update(float(rng.random() < 0.50)):  # 50% error
                drift_found = True
                break
        assert drift_found

    def test_no_drift_constant_error(self, rng):
        detector = DDMDetector(min_n_samples=30)
        for _ in range(500):
            detector.update(float(rng.random() < 0.05))
        result = detector.get_result("test")
        # With constant low error rate, drift should not be flagged
        assert not result.drift_detected
