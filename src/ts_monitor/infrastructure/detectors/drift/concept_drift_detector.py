"""
Online concept drift detectors: ADWIN, Page-Hinkley, DDM, EDDM.

These detectors process data point-by-point, making them suitable for
streaming pipelines (Kafka, IoT edge, real-time forecasting systems).
"""

from __future__ import annotations

import numpy as np

from ts_monitor.domain.entities.drift_result import ConceptDriftResult
from ts_monitor.domain.interfaces.detectors import ConceptDriftDetector


class ADWINDetector(ConceptDriftDetector):
    """
    Adaptive Windowing (ADWIN) algorithm.

    ADWIN maintains a variable-length window and detects drift by testing
    whether two sub-windows have significantly different means.

    Design decision: We implement a simplified ADWIN variant here.
    For production River-based ADWIN, see the river integration below.
    This standalone implementation avoids the River dependency for users
    who only need basic concept drift without the full River ecosystem.
    """

    def __init__(self, delta: float = 0.002) -> None:
        self.delta = delta
        self._window: list[float] = []
        self._drift_detected = False
        self._drift_point: int | None = None
        self._n_processed = 0

    @property
    def name(self) -> str:
        return f"ADWIN(delta={self.delta})"

    def update(self, value: float) -> bool:
        self._window.append(value)
        self._n_processed += 1

        if len(self._window) < 30:
            return False

        drift = self._check_drift()
        if drift:
            self._drift_detected = True
            self._drift_point = self._n_processed
        return drift

    def _check_drift(self) -> bool:
        """
        Check if any split of the window has significantly different means.
        Uses Hoeffding bound for the significance test.
        """
        window = np.array(self._window)
        n = len(window)

        for split in range(10, n - 10, 5):
            w0 = window[:split]
            w1 = window[split:]
            n0, n1 = len(w0), len(w1)

            mean_diff = abs(w0.mean() - w1.mean())
            variance = float(np.var(window)) + 1e-8

            # Hoeffding bound
            epsilon_cut = np.sqrt(
                variance * np.log(4 * n / self.delta) / (2 * n0 * n1 / n)
            )

            if mean_diff >= epsilon_cut:
                # Reset window to more recent half
                self._window = list(window[split:])
                return True

        return False

    def reset(self) -> None:
        self._window = []
        self._drift_detected = False
        self._drift_point = None
        self._n_processed = 0

    def get_result(self, series_name: str) -> ConceptDriftResult:
        return ConceptDriftResult(
            detector_name=self.name,
            series_name=series_name,
            drift_detected=self._drift_detected,
            drift_point_index=self._drift_point,
            n_samples_processed=self._n_processed,
            detector_state={
                "window_size": len(self._window),
                "delta": self.delta,
            },
        )


class PageHinkleyDetector(ConceptDriftDetector):
    """
    Page-Hinkley test for detecting changes in the mean of a signal.

    Works by accumulating the difference between observed values and
    a running mean, and detecting when this sum decreases significantly.

    Well-suited for: network latency monitoring, IoT sensor drift.
    """

    def __init__(
        self,
        delta: float = 0.005,
        threshold: float = 50.0,
        alpha: float = 0.9999,
    ) -> None:
        self.delta = delta  # Minimum acceptable change magnitude
        self.threshold = threshold  # Detection threshold
        self.alpha = alpha  # Forgetting factor for running mean

        self._running_mean: float = 0.0
        self._ph_sum: float = 0.0
        self._ph_min: float = float("inf")
        self._n_processed: int = 0
        self._drift_detected: bool = False
        self._drift_point: int | None = None

    @property
    def name(self) -> str:
        return f"PageHinkley(threshold={self.threshold})"

    def update(self, value: float) -> bool:
        self._n_processed += 1

        # Update running mean with forgetting factor
        self._running_mean = self.alpha * self._running_mean + (1 - self.alpha) * value

        # Accumulate sum
        self._ph_sum += value - self._running_mean - self.delta
        self._ph_min = min(self._ph_min, self._ph_sum)

        ph_statistic = self._ph_sum - self._ph_min
        drift = ph_statistic > self.threshold

        if drift and not self._drift_detected:
            self._drift_detected = True
            self._drift_point = self._n_processed

        return drift

    def reset(self) -> None:
        self._running_mean = 0.0
        self._ph_sum = 0.0
        self._ph_min = float("inf")
        self._n_processed = 0
        self._drift_detected = False
        self._drift_point = None

    def get_result(self, series_name: str) -> ConceptDriftResult:
        return ConceptDriftResult(
            detector_name=self.name,
            series_name=series_name,
            drift_detected=self._drift_detected,
            drift_point_index=self._drift_point,
            n_samples_processed=self._n_processed,
            detector_state={
                "running_mean": self._running_mean,
                "ph_sum": self._ph_sum,
                "threshold": self.threshold,
            },
        )


class DDMDetector(ConceptDriftDetector):
    """
    Drift Detection Method (DDM) by Gama et al.

    Tracks the error rate of a binary classifier (or discretized regression).
    Raises warning when error increases, raises drift when it increases further.

    Design decision: For regression tasks, we convert to binary errors
    (above/below threshold) before feeding to DDM.
    """

    def __init__(
        self,
        warning_level: float = 2.0,
        drift_level: float = 3.0,
        min_n_samples: int = 30,
    ) -> None:
        self.warning_level = warning_level
        self.drift_level = drift_level
        self.min_n_samples = min_n_samples

        self._n: int = 0
        self._p: float = 1.0  # error rate
        self._s: float = 0.0  # std dev
        self._p_min: float = float("inf")
        self._s_min: float = float("inf")
        self._drift_detected: bool = False
        self._in_warning: bool = False
        self._drift_point: int | None = None

    @property
    def name(self) -> str:
        return "DDM"

    def update(self, error: float) -> bool:
        """
        Args:
            error: Binary error indicator (0 or 1) or normalized error value.
        """
        self._n += 1
        self._p += (error - self._p) / self._n
        self._s = np.sqrt(self._p * (1 - self._p) / self._n)

        if self._n >= self.min_n_samples:
            if self._p + self._s < self._p_min + self._s_min:
                self._p_min = self._p
                self._s_min = self._s

            drift_condition = (
                self._p + self._s > self._p_min + self.drift_level * self._s_min
            )
            warning_condition = (
                self._p + self._s > self._p_min + self.warning_level * self._s_min
            )

            self._in_warning = warning_condition and not drift_condition

            if drift_condition and not self._drift_detected:
                self._drift_detected = True
                self._drift_point = self._n

            return drift_condition

        return False

    def reset(self) -> None:
        self._n = 0
        self._p = 1.0
        self._s = 0.0
        self._p_min = float("inf")
        self._s_min = float("inf")
        self._drift_detected = False
        self._in_warning = False
        self._drift_point = None

    def get_result(self, series_name: str) -> ConceptDriftResult:
        return ConceptDriftResult(
            detector_name=self.name,
            series_name=series_name,
            drift_detected=self._drift_detected,
            drift_point_index=self._drift_point,
            n_samples_processed=self._n,
            detector_state={
                "error_rate": self._p,
                "std_dev": self._s,
                "in_warning": self._in_warning,
            },
        )
