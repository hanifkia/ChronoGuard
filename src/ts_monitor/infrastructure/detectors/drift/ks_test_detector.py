"""
Kolmogorov-Smirnov Test drift detector.

KS test is a non-parametric test comparing two empirical distributions.
It is based on the maximum distance between CDFs, making it sensitive
to differences in location, scale, or shape.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import ks_2samp

from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.interfaces.detectors import DriftDetector


class KSTestDetector(DriftDetector):
    """
    Two-sample Kolmogorov-Smirnov test detector.

    Design decision: We use the KS statistic (max CDF deviation)
    as the drift score, and the p-value for statistical significance testing.
    Both the statistic threshold AND p-value threshold must be violated
    to reduce false positives in production.
    """

    def __init__(
        self,
        statistic_threshold: float = 0.1,
        p_value_threshold: float = 0.05,
    ) -> None:
        self.statistic_threshold = statistic_threshold
        self.p_value_threshold = p_value_threshold

    @property
    def name(self) -> str:
        return "KolmogorovSmirnov"

    def detect(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        series_name: str,
    ) -> DriftResult:
        reference = reference[~np.isnan(reference)]
        current = current[~np.isnan(current)]

        statistic, p_value = ks_2samp(reference, current)

        drift_detected = (
            statistic > self.statistic_threshold and p_value < self.p_value_threshold
        )
        severity = min(statistic / (self.statistic_threshold * 3), 1.0)

        return DriftResult(
            detector_name=self.name,
            series_name=series_name,
            statistic=float(statistic),
            p_value=float(p_value),
            drift_detected=drift_detected,
            severity=severity,
            reference_window_size=len(reference),
            current_window_size=len(current),
            details={
                "statistic_threshold": self.statistic_threshold,
                "p_value_threshold": self.p_value_threshold,
                "significant": p_value < self.p_value_threshold,
            },
        )
