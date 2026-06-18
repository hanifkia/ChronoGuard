"""
Population Stability Index (PSI) detector.

PSI is the gold standard in financial and telecom industries for
detecting distribution shift between a reference and current window.

PSI interpretation:
  < 0.10 : No significant change (green)
  0.10–0.20 : Moderate change (yellow) → investigate
  > 0.20 : Significant change (red) → model likely needs retraining
"""

from __future__ import annotations

import numpy as np

from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.interfaces.detectors import DriftDetector


class PSIDetector(DriftDetector):
    """
    Population Stability Index detector.

    Design decision: PSI requires binning. We default to 10 bins with
    equal-width strategy based on reference data range.
    A small epsilon prevents log(0) undefined behavior.
    """

    def __init__(
        self,
        n_bins: int = 10,
        threshold: float = 0.2,
        epsilon: float = 1e-6,
    ) -> None:
        self.n_bins = n_bins
        self.threshold = threshold
        self.epsilon = epsilon

    @property
    def name(self) -> str:
        return "PSI"

    def detect(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        series_name: str,
    ) -> DriftResult:
        reference = reference[~np.isnan(reference)]
        current = current[~np.isnan(current)]

        # Build bins from reference distribution
        bin_edges = np.linspace(
            min(reference.min(), current.min()),
            max(reference.max(), current.max()),
            self.n_bins + 1,
        )

        ref_counts, _ = np.histogram(reference, bins=bin_edges)
        cur_counts, _ = np.histogram(current, bins=bin_edges)

        # Convert to proportions with epsilon smoothing
        ref_pct = ref_counts / len(reference) + self.epsilon
        cur_pct = cur_counts / len(current) + self.epsilon

        # Normalize after epsilon addition
        ref_pct /= ref_pct.sum()
        cur_pct /= cur_pct.sum()

        # PSI formula: Σ (Current% - Reference%) × ln(Current% / Reference%)
        psi_per_bin = (cur_pct - ref_pct) * np.log(cur_pct / ref_pct)
        psi = float(psi_per_bin.sum())

        drift_detected = psi > self.threshold
        severity = min(psi / (self.threshold * 3), 1.0)  # Normalize to [0, 1]

        return DriftResult(
            detector_name=self.name,
            series_name=series_name,
            statistic=psi,
            p_value=None,  # PSI has no p-value
            drift_detected=drift_detected,
            severity=severity,
            reference_window_size=len(reference),
            current_window_size=len(current),
            details={
                "threshold": self.threshold,
                "n_bins": self.n_bins,
                "psi_per_bin": psi_per_bin.tolist(),
                "interpretation": self._interpret(psi),
            },
        )

    def _interpret(self, psi: float) -> str:
        if psi < 0.1:
            return "No significant change"
        elif psi < 0.2:
            return "Moderate change — investigate"
        else:
            return "Significant change — retraining likely needed"
