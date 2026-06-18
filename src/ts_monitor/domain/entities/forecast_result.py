"""Forecast monitoring result entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ForecastMetrics:
    """Point-in-time snapshot of forecast performance metrics."""

    series_name: str
    n_samples: int
    mae: float
    rmse: float
    mape: float
    smape: float
    wape: float
    window_start: datetime
    window_end: datetime
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "n_samples": self.n_samples,
            "mae": round(self.mae, 6),
            "rmse": round(self.rmse, 6),
            "mape": round(self.mape, 6),
            "smape": round(self.smape, 6),
            "wape": round(self.wape, 6),
            "window_start": self.window_start.isoformat(),
            "window_end": self.window_end.isoformat(),
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass
class ForecastHealthResult:
    """Comparison of current vs baseline forecast performance."""

    series_name: str
    current_metrics: ForecastMetrics
    baseline_metrics: ForecastMetrics | None
    degradation_detected: bool
    degradation_factor: float  # current/baseline ratio, 1.0 = no change
    health_score: float  # 0-100
    alerts_raised: list[str] = field(default_factory=list)
    computed_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "series_name": self.series_name,
            "current_metrics": self.current_metrics.to_dict(),
            "baseline_metrics": (
                self.baseline_metrics.to_dict() if self.baseline_metrics else None
            ),
            "degradation_detected": self.degradation_detected,
            "degradation_factor": round(self.degradation_factor, 4),
            "health_score": round(self.health_score, 2),
            "alerts_raised": self.alerts_raised,
            "computed_at": self.computed_at.isoformat(),
        }
