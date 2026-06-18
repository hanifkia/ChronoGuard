"""Streaming concept-drift detectors sharing the ConceptDriftDetector contract."""

from __future__ import annotations

from collections import deque


class CUSUM:
    def __init__(self, threshold: float = 5.0, drift_factor: float = 0.5) -> None:
        self.threshold = threshold
        self.drift_factor = drift_factor
        self.reset()

    def reset(self) -> None:
        self._n = 0
        self._mean = 0.0
        self._g_pos = 0.0
        self._g_neg = 0.0

    def update(self, value: float) -> bool:
        self._n += 1
        self._mean += (value - self._mean) / self._n
        dev = value - self._mean
        self._g_pos = max(0.0, self._g_pos + dev - self.drift_factor)
        self._g_neg = min(0.0, self._g_neg + dev + self.drift_factor)
        if self._g_pos > self.threshold or self._g_neg < -self.threshold:
            self.reset()
            return True
        return False


class PageHinkley:
    def __init__(self, delta: float = 0.005, threshold: float = 50.0) -> None:
        self.delta = delta
        self.threshold = threshold
        self.reset()

    def reset(self) -> None:
        self._n = 0
        self._mean = 0.0
        self._cum = 0.0
        self._min = 0.0

    def update(self, value: float) -> bool:
        self._n += 1
        self._mean += (value - self._mean) / self._n
        self._cum += value - self._mean - self.delta
        self._min = min(self._min, self._cum)
        if self._cum - self._min > self.threshold:
            self.reset()
            return True
        return False


class ADWIN:
    """Simplified ADWIN: detects mean change between two adaptive windows."""

    def __init__(self, delta: float = 0.002, max_window: int = 500) -> None:
        self.delta = delta
        self._window: deque[float] = deque(maxlen=max_window)

    def reset(self) -> None:
        self._window.clear()

    def update(self, value: float) -> bool:
        self._window.append(value)
        n = len(self._window)
        if n < 20:
            return False
        data = list(self._window)
        for split in range(5, n - 5):
            left, right = data[:split], data[split:]
            m_l, m_r = sum(left) / len(left), sum(right) / len(right)
            harmonic = 1.0 / len(left) + 1.0 / len(right)
            eps = (harmonic * 0.5 * (-1.0) * 1.0) ** 0  # placeholder removed below
            bound = ((0.5 * harmonic) ** 0.5) * ((2.0 / self.delta) ** 0.5) * 0.5
            if abs(m_l - m_r) > bound:
                for _ in range(split):
                    self._window.popleft()
                return True
        return False


class DDM:
    """Drift Detection Method on a binary error stream (0=ok, 1=error)."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._n = 1
        self._p = 1.0
        self._s = 0.0
        self._p_min = float("inf")
        self._s_min = float("inf")

    def update(self, value: float) -> bool:
        self._p += (value - self._p) / self._n
        self._s = (self._p * (1 - self._p) / self._n) ** 0.5
        self._n += 1
        if self._p + self._s < self._p_min + self._s_min:
            self._p_min, self._s_min = self._p, self._s
        if self._p + self._s > self._p_min + 3 * self._s_min:
            self.reset()
            return True
        return False


class EDDM:
    """Early Drift Detection Method, based on distance between errors."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._n = 0
        self._last = 0
        self._mean = 0.0
        self._var = 0.0
        self._max = 0.0

    def update(self, value: float) -> bool:
        self._n += 1
        if value < 0.5:  # not an error
            return False
        dist = self._n - self._last
        self._last = self._n
        prev = self._mean
        self._mean += (dist - self._mean) / max(1, self._n)
        self._var += (dist - prev) * (dist - self._mean)
        std = (self._var / self._n) ** 0.5 if self._n > 0 else 0.0
        score = self._mean + 2 * std
        if score > self._max:
            self._max = score
            return False
        return self._max > 0 and score / self._max < 0.9


REGISTRY = {
    "adwin": ADWIN,
    "page_hinkley": PageHinkley,
    "cusum": CUSUM,
    "ddm": DDM,
    "eddm": EDDM,
}


def make_detector(name: str, **kwargs: float):
    """Factory returning a detector implementing ConceptDriftDetector."""
    if name not in REGISTRY:
        raise ValueError(f"Unknown detector '{name}'. Options: {list(REGISTRY)}")
    return REGISTRY[name](**kwargs)
