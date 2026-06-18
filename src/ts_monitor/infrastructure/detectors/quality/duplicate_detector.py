"""Duplicate timestamp detection."""

from __future__ import annotations

import pandas as pd

from ts_monitor.domain.entities.time_series import TimeSeries


class DuplicateDetector:
    """
    Detects duplicate timestamps in the time series index.
    Duplicates corrupt aggregation, resampling, and forecasting.
    """

    def detect(self, series: TimeSeries) -> dict:
        index = series.timestamps
        duplicated_mask = index.duplicated(keep="first")
        duplicate_count = int(duplicated_mask.sum())

        duplicate_timestamps = [ts.isoformat() for ts in index[duplicated_mask][:20]]

        return {
            "series_name": series.name,
            "duplicate_count": duplicate_count,
            "duplicate_rate": round(duplicate_count / max(len(index), 1), 4),
            "duplicate_timestamps": duplicate_timestamps,
        }
