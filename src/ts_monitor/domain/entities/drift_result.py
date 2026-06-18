"""Drift detection result entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class DriftResult:
    """
    Encapsulates the output of a single drift detection test.

    Design decision: Each detector produces a DriftResult independently.
    The scoring engine then aggregates multiple DriftResults into a composite score.
    This keeps detectors decoupled from scoring logic.
    """

    detector_name: str
    series_name: str
    statistic: float
    p_value: Optional[float]
    drift_detected: bool
    severity: float  # 0.0 to 1.0
    reference_window_size: int
    current_window_size: int
    details: dict = field(default_factory=dict)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "detector_name": self.detector_name,
            "series_name": self.series_name,
            "statistic": round(self.statistic, 6),
            "p_value": round(self.p_value, 6) if self.p_value is not None else None,
            "drift_detected": self.drift_detected,
            "severity": round(self.severity, 4),
            "reference_window_size": self.reference_window_size,
            "current_window_size": self.current_window_size,
            "details": self.details,
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass
class ConceptDriftResult:
    """Result from online concept drift detectors (ADWIN, Page-Hinkley, etc.)."""

    detector_name: str
    series_name: str
    drift_detected: bool
    drift_point_index: Optional[int]
    n_samples_processed: int
    detector_state: dict = field(default_factory=dict)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "detector_name": self.detector_name,
            "series_name": self.series_name,
            "drift_detected": self.drift_detected,
            "drift_point_index": self.drift_point_index,
            "n_samples_processed": self.n_samples_processed,
            "detector_state": self.detector_state,
            "computed_at": self.computed_at.isoformat(),
        }
