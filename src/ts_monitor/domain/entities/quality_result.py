"""Data Quality result entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class MissingDataResult:
    series_name: str
    total_points: int
    missing_count: int
    missing_rate: float
    missing_timestamps: list[str] = field(default_factory=list)
    consecutive_blocks: list[dict] = field(default_factory=list)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "total_points": self.total_points,
            "missing_count": self.missing_count,
            "missing_rate": round(self.missing_rate, 4),
            "consecutive_blocks": self.consecutive_blocks,
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass
class OutlierResult:
    series_name: str
    method: str
    outlier_count: int
    outlier_rate: float
    outlier_indices: list[int] = field(default_factory=list)
    outlier_values: list[float] = field(default_factory=list)
    threshold_info: dict[str, Any] = field(default_factory=dict)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "method": self.method,
            "outlier_count": self.outlier_count,
            "outlier_rate": round(self.outlier_rate, 4),
            "threshold_info": self.threshold_info,
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass
class FrequencyResult:
    series_name: str
    expected_frequency: str
    inferred_frequency: str | None
    frequency_consistent: bool
    gap_count: int
    gaps: list[dict] = field(default_factory=list)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "expected_frequency": self.expected_frequency,
            "inferred_frequency": self.inferred_frequency,
            "frequency_consistent": self.frequency_consistent,
            "gap_count": self.gap_count,
            "gaps": self.gaps[:10],  # Truncate for storage
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass
class QualityReport:
    """Aggregated quality report for a single time series."""

    series_name: str
    missing: MissingDataResult
    outliers: dict[str, OutlierResult]
    frequency: FrequencyResult | None
    duplicate_count: int
    quality_score: float  # 0-100
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "missing": self.missing.to_dict(),
            "outliers": {k: v.to_dict() for k, v in self.outliers.items()},
            "frequency": self.frequency.to_dict() if self.frequency else None,
            "duplicate_count": self.duplicate_count,
            "quality_score": round(self.quality_score, 2),
            "computed_at": self.computed_at.isoformat(),
        }
