"""Unit tests for all quality detectors."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ts_monitor.infrastructure.detectors.quality.missing_data_detector import (
    MissingDataDetector,
)
from ts_monitor.infrastructure.detectors.quality.outlier_detector import (
    IQROutlierDetector,
    ZScoreOutlierDetector,
    IsolationForestDetector,
)
from ts_monitor.infrastructure.detectors.quality.frequency_validator import (
    FrequencyValidator,
)
from ts_monitor.infrastructure.detectors.quality.duplicate_detector import (
    DuplicateDetector,
)


class TestMissingDataDetector:

    def test_no_missing(self, clean_series):
        detector = MissingDataDetector()
        result = detector.detect_value_missingness(clean_series)

        assert result.missing_count == 0
        assert result.missing_rate == 0.0
        assert result.consecutive_blocks == []

    def test_detects_missing_values(self, series_with_missing):
        detector = MissingDataDetector()
        result = detector.detect_value_missingness(series_with_missing)

        assert result.missing_count > 0
        assert result.missing_rate > 0.0
        assert 0 < result.missing_rate < 1.0

    def test_detects_consecutive_block(self, series_with_missing):
        detector = MissingDataDetector()
        result = detector.detect_value_missingness(series_with_missing)

        # Should find the 15-point consecutive block
        assert len(result.consecutive_blocks) > 0
        largest = result.consecutive_blocks[0]
        assert largest["size"] >= 15

    def test_consecutive_blocks_sorted_by_size(self, series_with_missing):
        detector = MissingDataDetector()
        result = detector.detect_value_missingness(series_with_missing)

        sizes = [b["size"] for b in result.consecutive_blocks]
        assert sizes == sorted(sizes, reverse=True)

    def test_total_points_correct(self, clean_series):
        detector = MissingDataDetector()
        result = detector.detect_value_missingness(clean_series)
        assert result.total_points == len(clean_series.data)


class TestIQROutlierDetector:

    def test_no_outliers_clean_series(self, clean_series):
        detector = IQROutlierDetector(k=3.0)
        result = detector.detect(clean_series)
        assert result.outlier_rate < 0.02

    def test_detects_injected_outliers(self, series_with_outliers):
        detector = IQROutlierDetector(k=1.5)
        result = detector.detect(series_with_outliers)
        assert result.outlier_count >= 5  # Should catch most of the 10 injected

    def test_name_contains_k(self):
        detector = IQROutlierDetector(k=2.5)
        assert "2.5" in detector.name

    def test_result_series_name_matches(self, clean_series):
        detector = IQROutlierDetector()
        result = detector.detect(clean_series)
        assert result.series_name == clean_series.name

    def test_outlier_rate_in_range(self, clean_series):
        detector = IQROutlierDetector()
        result = detector.detect(clean_series)
        assert 0.0 <= result.outlier_rate <= 1.0

    def test_threshold_info_present(self, clean_series):
        detector = IQROutlierDetector()
        result = detector.detect(clean_series)
        assert "lower" in result.threshold_info
        assert "upper" in result.threshold_info
        assert result.threshold_info["lower"] < result.threshold_info["upper"]


class TestZScoreOutlierDetector:

    def test_detects_outliers(self, series_with_outliers):
        detector = ZScoreOutlierDetector(threshold=3.0)
        result = detector.detect(series_with_outliers)
        assert result.outlier_count > 0

    def test_zero_variance_series(self):
        """A constant series has zero std — should return 0 outliers gracefully."""
        import pandas as pd
        from ts_monitor.domain.entities.time_series import (
            TimeSeries,
            TimeSeriesMetadata,
        )

        idx = pd.date_range("2024-01-01", periods=100, freq="1H")
        series = TimeSeries(
            data=pd.Series(np.ones(100), index=idx),
            metadata=TimeSeriesMetadata(name="const", source="test"),
        )
        detector = ZScoreOutlierDetector(threshold=3.0)
        result = detector.detect(series)
        assert result.outlier_count == 0

    def test_higher_threshold_fewer_outliers(self, series_with_outliers):
        d1 = ZScoreOutlierDetector(threshold=2.0)
        d2 = ZScoreOutlierDetector(threshold=4.0)
        r1 = d1.detect(series_with_outliers)
        r2 = d2.detect(series_with_outliers)
        assert r1.outlier_count >= r2.outlier_count


class TestFrequencyValidator:

    def test_consistent_series(self, clean_series):
        validator = FrequencyValidator(tolerance_pct=0.01)
        result = validator.validate(clean_series, "1H")
        assert result.frequency_consistent

    def test_detects_gaps(self):
        """Introduce a gap by dropping some timestamps."""
        import pandas as pd
        from ts_monitor.domain.entities.time_series import (
            TimeSeries,
            TimeSeriesMetadata,
        )

        idx = pd.date_range("2024-01-01", periods=100, freq="1H")
        values = pd.Series(np.random.randn(100), index=idx)

        # Drop indices 30-35 to create a gap
        mask = ~idx.isin(idx[30:36])
        values_gapped = values[mask]

        series = TimeSeries(
            data=values_gapped,
            metadata=TimeSeriesMetadata(
                name="gapped", source="test", expected_frequency="1H"
            ),
        )
        validator = FrequencyValidator(tolerance_pct=0.01)
        result = validator.validate(series, "1H")

        assert result.gap_count > 0

    def test_invalid_frequency_string(self, clean_series):
        validator = FrequencyValidator()
        result = validator.validate(clean_series, "INVALID_FREQ")
        assert result.frequency_consistent is False


class TestDuplicateDetector:

    def test_no_duplicates(self, clean_series):
        detector = DuplicateDetector()
        result = detector.detect(clean_series)
        assert result["duplicate_count"] == 0

    def test_detects_duplicates(self):
        import pandas as pd
        from ts_monitor.domain.entities.time_series import (
            TimeSeries,
            TimeSeriesMetadata,
        )

        idx = pd.date_range("2024-01-01", periods=100, freq="1H")
        # Repeat first 5 timestamps
        idx_with_dups = idx.tolist() + idx[:5].tolist()
        values = pd.Series(np.random.randn(105), index=pd.DatetimeIndex(idx_with_dups))
        values = values.sort_index()

        series = TimeSeries(
            data=values,
            metadata=TimeSeriesMetadata(name="dup_series", source="test"),
        )
        detector = DuplicateDetector()
        result = detector.detect(series)
        assert result["duplicate_count"] >= 5
