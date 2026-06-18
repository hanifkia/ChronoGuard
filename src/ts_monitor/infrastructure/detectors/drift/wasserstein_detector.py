"""
Wasserstein Distance (Earth Mover's Distance) drift detector.

Wasserstein distance measures the minimum "work" needed to transform
one distribution into another. It respects the geometry of the metric space,
making it especially sensitive to distribution shifts in the tails.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import wasserstein_distance

from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.interfaces.detectors import DriftDetector


class WassersteinDetector(DriftDetector):
    """
    Wasserstein distance drift detector.

    Design decision: Raw Wasserstein distance depends on the scale of the data.
    We normalize by the reference standard deviation to get a scale-invariant
    drift score (similar to effect size metrics like Cohen's d).
    """

    def __init__(self, threshold: float = 0.1) -> None:
        self.threshold = threshold

    @property
    def name(self) -> str:
        return "Wasserstein"

    def detect(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        series_name: str,
    ) -> DriftResult:
        reference = reference[~np.isnan(reference)]
        current = current[~np.isnan(current)]

        raw_distance = float(wasserstein_distance(reference, current))

        # Normalize by reference std for scale invariance
        ref_std = float(np.std(reference))
        normalized_distance = raw_distance / (ref_std + 1e-8)

        drift_detected = normalized_distance > self.threshold
        severity = min(normalized_distance / (self.threshold * 3), 1.0)

        return DriftResult(
            detector_name=self.name,
            series_name=series_name,
            statistic=normalized_distance,
            p_value=None,
            drift_detected=drift_detected,
            severity=severity,
            reference_window_size=len(reference),
            current_window_size=len(current),
            details={
                "threshold": self.threshold,
                "raw_distance": raw_distance,
                "normalized_distance": normalized_distance,
                "reference_std": ref_std,
            },
        )
