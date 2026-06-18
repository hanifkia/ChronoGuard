"""
Time series frequency validation.

Validates that the observed sampling frequency matches the expected frequency.
Critical for IoT and telecom pipelines where irregular gaps indicate sensor faults.
"""

from __future__ import annotations

import pandas as pd

from ts_monitor.domain.entities.quality_result import FrequencyResult
from ts_monitor.domain.entities.time_series import TimeSeries


class FrequencyValidator:
    """
    Validates temporal regularity of a time series.

    Design decision: We use pandas infer_freq as a first pass,
    then fall back to gap analysis for irregular but mostly-consistent series.
    This handles real-world sensor data that is almost-regular with occasional gaps.
    """

    def __init__(self, tolerance_pct: float = 0.01) -> None:
        """
        Args:
            tolerance_pct: Allow up to this fraction of intervals to deviate
                           from expected frequency before raising alert.
        """
        self.tolerance_pct = tolerance_pct

    def validate(self, series: TimeSeries, expected_frequency: str) -> FrequencyResult:
        index = series.timestamps.sort_values()

        # Attempt automatic frequency inference
        try:
            inferred_freq = pd.infer_freq(index)
        except Exception:
            inferred_freq = None

        # Calculate all consecutive time deltas
        deltas = pd.Series(index).diff().dropna()

        try:
            expected_delta = pd.tseries.frequencies.to_offset(expected_frequency)
            expected_ns = expected_delta.nanos
        except Exception:
            return FrequencyResult(
                series_name=series.name,
                expected_frequency=expected_frequency,
                inferred_frequency=inferred_freq,
                frequency_consistent=False,
                gap_count=0,
                gaps=[{"error": f"Cannot parse frequency: {expected_frequency}"}],
            )

        gaps = []
        for i, delta in enumerate(deltas):
            delta_ns = delta.value  # nanoseconds
            ratio = delta_ns / expected_ns

            # A gap is a delta significantly larger than expected
            if ratio > (1 + self.tolerance_pct * 100):
                gap_start = index[i]
                gap_end = index[i + 1]
                gaps.append(
                    {
                        "gap_start": gap_start.isoformat(),
                        "gap_end": gap_end.isoformat(),
                        "gap_duration_seconds": delta.total_seconds(),
                        "expected_duration_seconds": expected_ns / 1e9,
                        "ratio": round(float(ratio), 2),
                    }
                )

        frequency_consistent = len(gaps) / max(len(deltas), 1) <= self.tolerance_pct

        return FrequencyResult(
            series_name=series.name,
            expected_frequency=expected_frequency,
            inferred_frequency=inferred_freq,
            frequency_consistent=frequency_consistent,
            gap_count=len(gaps),
            gaps=gaps[:50],
        )
