"""
Missing data detection for time series.

Detects:
- Missing values (NaN)
- Missing timestamps (gaps in DatetimeIndex)
- Consecutive missing blocks (imputation-unfriendly gaps)
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from ts_monitor.domain.entities.quality_result import MissingDataResult
from ts_monitor.domain.entities.time_series import TimeSeries


class MissingDataDetector:
    """
    Design decision: This detector operates at two levels:
    1. Value-level: NaN values in the series
    2. Timestamp-level: Gaps in the index compared to expected frequency

    Both levels matter in production time-series monitoring.
    A sensor that stops transmitting leaves timestamp gaps, not NaN values.
    """

    def detect_value_missingness(self, series: TimeSeries) -> MissingDataResult:
        """Detect NaN values and consecutive missing blocks."""
        data = series.data
        missing_mask = data.isna()
        missing_count = int(missing_mask.sum())
        missing_rate = float(missing_mask.mean())

        # Find consecutive missing blocks
        consecutive_blocks = self._find_consecutive_blocks(data, missing_mask)

        missing_timestamps = [
            ts.isoformat() for ts in data.index[missing_mask][:50]  # Cap at 50
        ]

        return MissingDataResult(
            series_name=series.name,
            total_points=series.length,
            missing_count=missing_count,
            missing_rate=missing_rate,
            missing_timestamps=missing_timestamps,
            consecutive_blocks=consecutive_blocks,
        )

    def detect_timestamp_gaps(
        self,
        series: TimeSeries,
        expected_frequency: str,
    ) -> list[dict]:
        """
        Detect gaps in the timestamp index.

        Example:
            Expected: 00:00, 01:00, 02:00
            Observed: 00:00, 03:15
            → Gap detected: [01:00 → 03:15]
        """
        try:
            expected_index = pd.date_range(
                start=series.start,
                end=series.end,
                freq=expected_frequency,
            )
        except Exception:
            return []

        actual_set = set(series.timestamps)
        gaps = []

        for ts in expected_index:
            if ts not in actual_set:
                gaps.append(
                    {
                        "missing_timestamp": ts.isoformat(),
                        "expected_frequency": expected_frequency,
                    }
                )

        return gaps

    def _find_consecutive_blocks(
        self,
        data: pd.Series,
        missing_mask: pd.Series,
    ) -> list[dict]:
        """
        Identify contiguous blocks of missing values.
        A block of size > threshold is especially dangerous for forecasting.
        """
        blocks = []
        in_block = False
        block_start = None
        block_size = 0

        for i, (ts, is_missing) in enumerate(zip(data.index, missing_mask)):
            if is_missing:
                if not in_block:
                    in_block = True
                    block_start = ts
                    block_size = 1
                else:
                    block_size += 1
            else:
                if in_block:
                    blocks.append(
                        {
                            "start": block_start.isoformat(),
                            "end": data.index[i - 1].isoformat(),
                            "size": block_size,
                        }
                    )
                    in_block = False

        if in_block:
            blocks.append(
                {
                    "start": block_start.isoformat(),
                    "end": data.index[-1].isoformat(),
                    "size": block_size,
                }
            )

        return sorted(blocks, key=lambda x: -x["size"])
