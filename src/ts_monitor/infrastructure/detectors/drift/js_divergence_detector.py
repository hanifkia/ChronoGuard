"""
Jensen-Shannon Divergence drift detector.

JS divergence is a symmetrized, bounded version of KL divergence.
Bounded in [0, 1] (using log base 2), which makes it more interpretable
than KL divergence for monitoring dashboards.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial.distance import jensenshannon
from scipy.stats import gaussian_kde

from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.interfaces.detectors import DriftDetector


class JSDivergenceDetector(DriftDetector):
    """
    Jensen-Shannon Divergence detector.

    Design decision: We use Gaussian KDE rather than histogram binning
    to avoid bin-edge sensitivity. KDE gives a smoother estimate of
    the continuous distribution, especially important for small samples.
    """

    def __init__(self, threshold: float = 0.1, n_points: int = 200) -> None:
        self.threshold = threshold
        self.n_points = n_points

    @property
    def name(self) -> str:
        return "JensenShannon"

    def detect(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        series_name: str,
    ) -> DriftResult:
        reference = reference[~np.isnan(reference)]
        current = current[~np.isnan(current)]

        # Build shared evaluation grid
        combined_min = min(reference.min(), current.min())
        combined_max = max(reference.max(), current.max())
        x_grid = np.linspace(combined_min, combined_max, self.n_points)

        try:
            ref_kde = gaussian_kde(reference)
            cur_kde = gaussian_kde(current)
            ref_density = ref_kde(x_grid)
            cur_density = cur_kde(x_grid)
        except Exception:
            # Fallback to histogram if KDE fails (e.g., zero variance)
            ref_density, _ = np.histogram(reference, bins=self.n_points, density=True)
            cur_density, _ = np.histogram(current, bins=self.n_points, density=True)

        js_distance = float(jensenshannon(ref_density, cur_density))
        js_divergence = js_distance**2  # Convert distance to divergence

        drift_detected = js_divergence > self.threshold
        severity = min(js_divergence / (self.threshold * 3), 1.0)

        return DriftResult(
            detector_name=self.name,
            series_name=series_name,
            statistic=js_divergence,
            p_value=None,
            drift_detected=drift_detected,
            severity=severity,
            reference_window_size=len(reference),
            current_window_size=len(current),
            details={
                "threshold": self.threshold,
                "js_distance": js_distance,
                "js_divergence": js_divergence,
            },
        )
