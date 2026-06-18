"""
Monitoring Orchestrator — the main application entry point.

Coordinates all monitoring components and executes the full pipeline:
1. Data Quality Check
2. Statistical Profiling
3. Drift Detection (Statistical + Concept)
4. Forecast Monitoring
5. Scoring
6. Alerting

Design decision: The orchestrator is the composition root for the application layer.
It receives all dependencies via constructor injection, making it
fully testable without any infrastructure setup.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from ts_monitor.application.services.alert_service import AlertService
from ts_monitor.application.services.scoring_service import (
    ReliabilityScores,
    ScoringService,
)
from ts_monitor.domain.entities.alert import Alert
from ts_monitor.domain.entities.drift_result import ConceptDriftResult, DriftResult
from ts_monitor.domain.entities.forecast_result import (
    ForecastHealthResult,
    ForecastMetrics,
)
from ts_monitor.domain.entities.quality_result import QualityReport
from ts_monitor.domain.entities.time_series import TimeSeries
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig
from ts_monitor.infrastructure.detectors.drift.concept_drift_detector import (
    ADWINDetector,
    DDMDetector,
    PageHinkleyDetector,
)
from ts_monitor.infrastructure.detectors.drift.js_divergence_detector import (
    JSDivergenceDetector,
)
from ts_monitor.infrastructure.detectors.drift.ks_test_detector import KSTestDetector
from ts_monitor.infrastructure.detectors.drift.psi_detector import PSIDetector
from ts_monitor.infrastructure.detectors.drift.wasserstein_detector import (
    WassersteinDetector,
)
from ts_monitor.infrastructure.detectors.forecast.error_calculator import (
    ForecastErrorCalculator,
)
from ts_monitor.infrastructure.detectors.quality.duplicate_detector import (
    DuplicateDetector,
)
from ts_monitor.infrastructure.detectors.quality.frequency_validator import (
    FrequencyValidator,
)
from ts_monitor.infrastructure.detectors.quality.missing_data_detector import (
    MissingDataDetector,
)
from ts_monitor.infrastructure.detectors.quality.outlier_detector import (
    IQROutlierDetector,
    IsolationForestDetector,
    ZScoreOutlierDetector,
)
from ts_monitor.infrastructure.profiling.statistical_profiler import (
    StatisticalProfile,
    StatisticalProfiler,
)

logger = logging.getLogger(__name__)


@dataclass
class MonitoringResult:
    """Complete result from one monitoring cycle."""

    series_name: str
    quality_report: QualityReport
    profile: StatisticalProfile
    drift_results: list[DriftResult]
    concept_drift_results: list[ConceptDriftResult]
    forecast_health: Optional[ForecastHealthResult]
    reliability_scores: ReliabilityScores
    alerts: list[Alert]


class MonitoringOrchestrator:
    """
    Orchestrates the full monitoring pipeline.

    Usage:
        config = MonitoringConfig.from_yaml("configs/default.yaml")
        orchestrator = MonitoringOrchestrator.build(config)

        result = orchestrator.run(
            current=current_series,
            reference=reference_series,
            actuals=actual_values,
            forecasts=forecast_values,
        )
    """

    def __init__(
        self,
        config: MonitoringConfig,
        missing_detector: MissingDataDetector,
        outlier_detectors: list,
        freq_validator: FrequencyValidator,
        dup_detector: DuplicateDetector,
        drift_detectors: list,
        concept_drift_detectors: list,
        profiler: StatisticalProfiler,
        forecast_calculator: ForecastErrorCalculator,
        scoring_service: ScoringService,
        alert_service: AlertService,
    ) -> None:
        self.config = config
        self.missing_detector = missing_detector
        self.outlier_detectors = outlier_detectors
        self.freq_validator = freq_validator
        self.dup_detector = dup_detector
        self.drift_detectors = drift_detectors
        self.concept_drift_detectors = concept_drift_detectors
        self.profiler = profiler
        self.forecast_calculator = forecast_calculator
        self.scoring_service = scoring_service
        self.alert_service = alert_service

    @classmethod
    def build(cls, config: MonitoringConfig) -> "MonitoringOrchestrator":
        """
        Factory method: construct a fully wired orchestrator from config.
        This is the composition root.
        """
        from ts_monitor.infrastructure.repositories.json_repository import (
            JSONAlertRepository,
        )

        alert_repo = JSONAlertRepository(config.alerting.storage_dir)

        # --- Quality detectors ---
        outlier_method = config.quality.outlier_method
        if outlier_method == "iqr":
            outlier_detectors = [IQROutlierDetector(k=config.quality.iqr_k)]
        elif outlier_method == "zscore":
            outlier_detectors = [
                ZScoreOutlierDetector(threshold=config.quality.zscore_threshold)
            ]
        else:
            outlier_detectors = [
                IQROutlierDetector(k=config.quality.iqr_k),
                ZScoreOutlierDetector(threshold=config.quality.zscore_threshold),
                IsolationForestDetector(
                    contamination=config.quality.isolation_forest_contamination
                ),
            ]

        # --- Drift detectors ---
        drift_detectors = []
        cfg = config.drift
        if cfg.run_psi:
            drift_detectors.append(
                PSIDetector(n_bins=cfg.psi_bins, threshold=cfg.psi_threshold)
            )
        if cfg.run_js:
            drift_detectors.append(JSDivergenceDetector(threshold=cfg.js_threshold))
        if cfg.run_wasserstein:
            drift_detectors.append(
                WassersteinDetector(threshold=cfg.wasserstein_threshold)
            )
        if cfg.run_ks:
            drift_detectors.append(
                KSTestDetector(
                    statistic_threshold=cfg.ks_statistic_threshold,
                    p_value_threshold=cfg.ks_p_value_threshold,
                )
            )

        # --- Concept drift detectors ---
        cdcfg = config.concept_drift
        concept_drift_detectors = []
        if cdcfg.run_adwin:
            concept_drift_detectors.append(ADWINDetector(delta=cdcfg.adwin_delta))
        if cdcfg.run_page_hinkley:
            concept_drift_detectors.append(
                PageHinkleyDetector(threshold=cdcfg.ph_threshold, delta=cdcfg.ph_delta)
            )
        if cdcfg.run_ddm:
            concept_drift_detectors.append(
                DDMDetector(
                    warning_level=cdcfg.ddm_warning_level,
                    drift_level=cdcfg.ddm_drift_level,
                )
            )

        scoring_service = ScoringService()
        alert_service = AlertService(alert_repo=alert_repo, config=config)

        return cls(
            config=config,
            missing_detector=MissingDataDetector(),
            outlier_detectors=outlier_detectors,
            freq_validator=FrequencyValidator(),
            dup_detector=DuplicateDetector(),
            drift_detectors=drift_detectors,
            concept_drift_detectors=concept_drift_detectors,
            profiler=StatisticalProfiler(
                seasonal_period=config.profiling.seasonal_period,
                run_stationarity=config.profiling.run_stationarity,
                run_decomposition=config.profiling.run_decomposition,
            ),
            forecast_calculator=ForecastErrorCalculator(
                degradation_threshold=config.forecast.degradation_threshold,
                smape_alert_threshold=config.forecast.smape_threshold,
            ),
            scoring_service=scoring_service,
            alert_service=alert_service,
        )

    def run(
        self,
        current: TimeSeries,
        reference: Optional[TimeSeries] = None,
        actuals: Optional[np.ndarray] = None,
        forecasts: Optional[np.ndarray] = None,
        baseline_metrics: Optional[ForecastMetrics] = None,
    ) -> MonitoringResult:
        """
        Execute the full monitoring pipeline for one series.

        Args:
            current: The current time window to monitor
            reference: Historical reference window for drift comparison
            actuals: Ground truth values for forecast evaluation
            forecasts: Predicted values for forecast evaluation
            baseline_metrics: Historical baseline for degradation comparison
        """
        logger.info(f"Starting monitoring for series: {current.name}")
        all_alerts: list[Alert] = []

        # ─── 1. Data Quality ────────────────────────────────────────────────
        logger.debug("Running quality checks...")
        missing_result = self.missing_detector.detect_value_missingness(current)
        outlier_results = {
            detector.name: detector.detect(current)
            for detector in self.outlier_detectors
        }
        dup_result = self.dup_detector.detect(current)
        freq_result = None
        if self.config.quality.check_frequency and current.metadata.expected_frequency:
            freq_result = self.freq_validator.validate(
                current, current.metadata.expected_frequency
            )

        # Compute primary outlier rate from first detector
        primary_outlier_rate = (
            list(outlier_results.values())[0].outlier_rate if outlier_results else 0.0
        )
        quality_score = self._compute_quality_score(
            missing_result.missing_rate,
            primary_outlier_rate,
            freq_result,
            dup_result["duplicate_count"],
            current.length,
        )

        quality_report = QualityReport(
            series_name=current.name,
            missing=missing_result,
            outliers=outlier_results,
            frequency=freq_result,
            duplicate_count=dup_result["duplicate_count"],
            quality_score=quality_score,
        )
        all_alerts.extend(self.alert_service.process_quality_report(quality_report))

        # ─── 2. Statistical Profiling ────────────────────────────────────────
        logger.debug("Running statistical profiling...")
        profile = self.profiler.profile(
            series_name=current.name,
            values=current.values,
            timestamps=current.timestamps,
        )

        # ─── 3. Drift Detection ──────────────────────────────────────────────
        drift_results: list[DriftResult] = []
        if reference is not None:
            logger.debug("Running drift detection...")
            ref_values = reference.values
            cur_values = current.values
            for detector in self.drift_detectors:
                try:
                    result = detector.detect(ref_values, cur_values, current.name)
                    drift_results.append(result)
                    all_alerts.extend(self.alert_service.process_drift_result(result))
                except Exception as e:
                    logger.warning(f"Drift detector {detector.name} failed: {e}")

        # ─── 4. Concept Drift Detection ──────────────────────────────────────
        concept_drift_results: list[ConceptDriftResult] = []
        logger.debug("Running concept drift detection...")
        for detector in self.concept_drift_detectors:
            detector.reset()
            for value in current.values:
                if not np.isnan(value):
                    detector.update(float(value))
            result = detector.get_result(current.name)
            concept_drift_results.append(result)

        # ─── 5. Forecast Monitoring ──────────────────────────────────────────
        forecast_health: Optional[ForecastHealthResult] = None
        if actuals is not None and forecasts is not None:
            logger.debug("Running forecast monitoring...")
            try:
                current_metrics = self.forecast_calculator.compute_metrics(
                    series_name=current.name,
                    actual=actuals,
                    forecast=forecasts,
                    timestamps=current.timestamps,
                )
                forecast_health = self.forecast_calculator.assess_health(
                    current_metrics=current_metrics,
                    baseline_metrics=baseline_metrics,
                )
                all_alerts.extend(
                    self.alert_service.process_forecast_health(forecast_health)
                )
            except Exception as e:
                logger.warning(f"Forecast monitoring failed: {e}")

        # ─── 6. Reliability Scoring ──────────────────────────────────────────
        logger.debug("Computing reliability scores...")
        drift_severities = [r.severity for r in drift_results]
        reliability_scores = self.scoring_service.compute(
            series_name=current.name,
            missing_rate=missing_result.missing_rate,
            outlier_rate=primary_outlier_rate,
            frequency_consistent=(
                freq_result.frequency_consistent if freq_result else True
            ),
            duplicate_rate=dup_result["duplicate_count"] / max(current.length, 1),
            drift_severities=drift_severities,
            forecast_smape=(
                forecast_health.current_metrics.smape if forecast_health else 0.0
            ),
            degradation_factor=(
                forecast_health.degradation_factor if forecast_health else 1.0
            ),
        )

        logger.info(
            f"Monitoring complete for '{current.name}' — "
            f"Reliability: {reliability_scores.overall_reliability_score:.1f}/100 "
            f"[{reliability_scores.reliability_band}]"
        )

        return MonitoringResult(
            series_name=current.name,
            quality_report=quality_report,
            profile=profile,
            drift_results=drift_results,
            concept_drift_results=concept_drift_results,
            forecast_health=forecast_health,
            reliability_scores=reliability_scores,
            alerts=all_alerts,
        )

    def _compute_quality_score(
        self,
        missing_rate: float,
        outlier_rate: float,
        freq_result,
        duplicate_count: int,
        total_points: int,
    ) -> float:
        """Compute a 0-100 quality score from individual quality signals."""
        penalty = 0.0
        penalty += min(missing_rate / 0.10, 1.0) * 40
        penalty += min(outlier_rate / 0.10, 1.0) * 30
        if freq_result and not freq_result.frequency_consistent:
            penalty += 20
        dup_rate = duplicate_count / max(total_points, 1)
        penalty += min(dup_rate / 0.05, 1.0) * 10
        return round(max(0.0, 100.0 - penalty), 2)
