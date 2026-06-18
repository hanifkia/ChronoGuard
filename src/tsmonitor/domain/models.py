"""Domain entities — pure data structures, no external dependencies."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class QualityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass
class QualityReport:
    missing_ratio: float
    max_consecutive_missing: int
    outlier_ratio: float
    mean: float
    median: float
    std: float
    variance: float
    skewness: float
    kurtosis: float
    snr: float
    snr_quality: QualityLevel


@dataclass
class StationarityReport:
    adf_pvalue: float
    kpss_pvalue: float
    is_stationary: bool


@dataclass
class DriftReport:
    psi: float
    jensen_shannon: float
    wasserstein: float
    ks_pvalue: float
    mean_shift: float
    variance_shift: float
    drift_score: float
    drifted: bool


@dataclass
class SeasonalDriftReport:
    strength_ref: float
    strength_cur: float
    strength_change: float


@dataclass
class ForecastReport:
    mae: float
    rmse: float
    smape: float
    mape: float
    wape: float


@dataclass
class TimeSeriesProfile:
    seasonality_strength: float
    trend_strength: float
    stationarity: bool
    snr: float
    snr_quality: QualityLevel
    quality: QualityReport
    drift_score: float = 0.0


@dataclass
class Alert:
    name: str
    severity: Severity
    message: str
    value: float
    threshold: float


@dataclass
class MonitoringResult:
    series_id: str
    profile: TimeSeriesProfile | None = None
    drift: DriftReport | None = None
    forecast: ForecastReport | None = None
    alerts: list[Alert] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)
