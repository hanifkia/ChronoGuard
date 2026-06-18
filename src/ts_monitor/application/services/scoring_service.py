"""
Drift Severity and Reliability Scoring Engine.

Aggregates signals from quality, drift, and forecast monitors
into four composite scores (0-100 each) and one overall reliability score.

Design decision: Weighted scoring with configurable weights per domain.
The weights reflect that for production forecasting systems, forecast
health and data quality are more operationally critical than statistical
drift scores alone.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ReliabilityScores:
    """Complete scoring output for one monitoring cycle."""

    series_name: str

    # Component scores (0 = perfect, 100 = critical problems)
    data_quality_score: float  # 0-100 (100 = excellent quality)
    drift_risk_score: float  # 0-100 (0 = no drift, 100 = severe drift)
    forecast_health_score: float  # 0-100 (100 = healthy forecasts)
    overall_reliability_score: float  # 0-100 (100 = fully reliable)

    # Sub-components for transparency
    missing_rate: float
    outlier_rate: float
    max_drift_severity: float
    forecast_smape: float
    degradation_factor: float

    def to_dict(self) -> dict:
        return {
            k: round(v, 2) if isinstance(v, float) else v
            for k, v in self.__dict__.items()
        }

    @property
    def reliability_band(self) -> str:
        s = self.overall_reliability_score
        if s >= 80:
            return "GREEN"
        elif s >= 60:
            return "YELLOW"
        elif s >= 40:
            return "ORANGE"
        else:
            return "RED"


class ScoringService:
    """
    Aggregates monitoring signals into reliability scores.

    Scoring philosophy:
    - Data Quality Score: Based on missing rate, outlier rate, frequency violations
    - Drift Risk Score: Max severity across all drift detectors
    - Forecast Health Score: Based on SMAPE and degradation factor
    - Overall Reliability: Weighted harmonic mean of above scores
    """

    def __init__(
        self,
        quality_weight: float = 0.35,
        drift_weight: float = 0.25,
        forecast_weight: float = 0.40,
    ) -> None:
        total = quality_weight + drift_weight + forecast_weight
        self.quality_weight = quality_weight / total
        self.drift_weight = drift_weight / total
        self.forecast_weight = forecast_weight / total

    def compute(
        self,
        series_name: str,
        missing_rate: float = 0.0,
        outlier_rate: float = 0.0,
        frequency_consistent: bool = True,
        duplicate_rate: float = 0.0,
        drift_severities: list[float] | None = None,
        forecast_smape: float = 0.0,
        degradation_factor: float = 1.0,
    ) -> ReliabilityScores:

        drift_severities = drift_severities or []

        # --- Data Quality Score (100 = perfect) ---
        missing_penalty = min(missing_rate / 0.10, 1.0) * 40
        outlier_penalty = min(outlier_rate / 0.10, 1.0) * 30
        freq_penalty = 20 if not frequency_consistent else 0
        dup_penalty = min(duplicate_rate / 0.05, 1.0) * 10

        quality_raw_penalty = (
            missing_penalty + outlier_penalty + freq_penalty + dup_penalty
        )
        data_quality_score = max(0.0, 100.0 - quality_raw_penalty)

        # --- Drift Risk Score (0 = no drift, 100 = maximum drift) ---
        max_severity = max(drift_severities) if drift_severities else 0.0
        mean_severity = sum(drift_severities) / max(len(drift_severities), 1)
        drift_risk_score = min(100.0, (max_severity * 0.7 + mean_severity * 0.3) * 100)

        # --- Forecast Health Score (100 = healthy) ---
        smape_penalty = min(forecast_smape / 0.5, 1.0) * 60
        degradation_penalty = min((degradation_factor - 1.0) / 1.0, 1.0) * 40
        forecast_penalty = smape_penalty + degradation_penalty
        forecast_health_score = max(0.0, 100.0 - forecast_penalty)

        # --- Overall Reliability Score (100 = fully reliable) ---
        # Penalizes quality problems and high drift risk, rewards forecast health
        drift_reliability = max(0.0, 100.0 - drift_risk_score)

        overall = (
            self.quality_weight * data_quality_score
            + self.drift_weight * drift_reliability
            + self.forecast_weight * forecast_health_score
        )

        return ReliabilityScores(
            series_name=series_name,
            data_quality_score=round(data_quality_score, 2),
            drift_risk_score=round(drift_risk_score, 2),
            forecast_health_score=round(forecast_health_score, 2),
            overall_reliability_score=round(overall, 2),
            missing_rate=missing_rate,
            outlier_rate=outlier_rate,
            max_drift_severity=max_severity,
            forecast_smape=forecast_smape,
            degradation_factor=degradation_factor,
        )
