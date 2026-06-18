"""
Abstract detector interfaces.
Every concrete detector must implement one of these interfaces.
This enforces a uniform API across all detection algorithms.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np

from ts_monitor.domain.entities.drift_result import ConceptDriftResult, DriftResult
from ts_monitor.domain.entities.quality_result import (
    FrequencyResult,
    MissingDataResult,
    OutlierResult,
)
from ts_monitor.domain.entities.time_series import TimeSeries


class OutlierDetector(ABC):
    """Strategy interface for outlier detection algorithms."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def detect(self, series: TimeSeries) -> OutlierResult: ...


class DriftDetector(ABC):
    """Strategy interface for statistical drift detectors."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def detect(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        series_name: str,
    ) -> DriftResult: ...


class ConceptDriftDetector(ABC):
    """Strategy interface for online concept drift detectors."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    @abstractmethod
    def update(self, value: float) -> bool:
        """Process a new value. Returns True if drift is detected."""
        ...

    @abstractmethod
    def reset(self) -> None: ...

    @abstractmethod
    def get_result(self, series_name: str) -> ConceptDriftResult: ...
