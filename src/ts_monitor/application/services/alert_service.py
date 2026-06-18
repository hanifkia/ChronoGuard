"""
Alert generation service.

Centralizes all alert generation logic, ensuring consistent
formatting and threshold checking across all detectors.
"""

from __future__ import annotations

import logging

from ts_monitor.domain.entities.alert import Alert, AlertCategory, AlertLevel
from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.entities.forecast_result import ForecastHealthResult
from ts_monitor.domain.entities.quality_result import QualityReport
from ts_monitor.domain.interfaces.repositories import AlertRepository
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig

logger = logging.getLogger(__name__)


class AlertService:
    """
    Generates and persists alerts from monitoring results.

    Design decision: The alert service is the single point where
    monitoring results are translated into human-readable alerts.
    It decouples detection logic from alerting/notification concerns.
    """

    def __init__(
        self,
        alert_repo: AlertRepository,
        config: MonitoringConfig,
    ) -> None:
        self.alert_repo = alert_repo
        self.config = config

    def process_quality_report(self, report: QualityReport) -> list[Alert]:
        alerts: list[Alert] = []

        # Missing data alert
        if report.missing.missing_rate > self.config.quality.missing_threshold:
            level = (
                AlertLevel.CRITICAL
                if report.missing.missing_rate
                > self.config.quality.missing_threshold * 3
                else AlertLevel.WARNING
            )
            alert = Alert(
                level=level,
                category=AlertCategory.DATA_QUALITY,
                title="High missing data rate",
                message=(
                    f"Series '{report.series_name}' has "
                    f"{report.missing.missing_rate:.1%} missing values "
                    f"({report.missing.missing_count} of {report.missing.total_points} points). "
                    f"Threshold: {self.config.quality.missing_threshold:.1%}"
                ),
                series_name=report.series_name,
                metric_name="missing_rate",
                metric_value=report.missing.missing_rate,
                threshold=self.config.quality.missing_threshold,
            )
            alerts.append(alert)
            self.alert_repo.save(alert)
            self._log_alert(alert)

        # Frequency violation alert
        if report.frequency and not report.frequency.frequency_consistent:
            alert = Alert(
                level=AlertLevel.WARNING,
                category=AlertCategory.DATA_QUALITY,
                title="Unexpected sampling frequency",
                message=(
                    f"Series '{report.series_name}' has {report.frequency.gap_count} "
                    f"gaps in expected frequency '{report.frequency.expected_frequency}'. "
                    f"Example gap: {report.frequency.gaps[0] if report.frequency.gaps else 'N/A'}"
                ),
                series_name=report.series_name,
                metric_name="gap_count",
                metric_value=float(report.frequency.gap_count),
                context={"gaps": report.frequency.gaps[:3]},
            )
            alerts.append(alert)
            self.alert_repo.save(alert)
            self._log_alert(alert)

        # Large consecutive missing blocks
        if report.missing.consecutive_blocks:
            largest_block = report.missing.consecutive_blocks[0]
            if largest_block["size"] > 10:
                alert = Alert(
                    level=AlertLevel.CRITICAL,
                    category=AlertCategory.DATA_QUALITY,
                    title="Large consecutive missing block",
                    message=(
                        f"Series '{report.series_name}' has a consecutive missing block "
                        f"of {largest_block['size']} points "
                        f"({largest_block['start']} → {largest_block['end']}). "
                        f"Forecasting accuracy may be severely impacted."
                    ),
                    series_name=report.series_name,
                    metric_name="consecutive_missing_block",
                    metric_value=float(largest_block["size"]),
                    context={"block": largest_block},
                )
                alerts.append(alert)
                self.alert_repo.save(alert)
                self._log_alert(alert)

        return alerts

    def process_drift_result(self, result: DriftResult) -> list[Alert]:
        alerts: list[Alert] = []

        if not result.drift_detected:
            return alerts

        level = AlertLevel.CRITICAL if result.severity > 0.7 else AlertLevel.WARNING

        # Map detector names to threshold attribute names
        threshold_map = {
            "PSI": self.config.drift.psi_threshold,
            "JensenShannon": self.config.drift.js_threshold,
            "Wasserstein": self.config.drift.wasserstein_threshold,
            "KolmogorovSmirnov": self.config.drift.ks_statistic_threshold,
        }
        threshold = threshold_map.get(result.detector_name, 0.0)

        alert = Alert(
            level=level,
            category=AlertCategory.STATISTICAL_DRIFT,
            title=f"Statistical drift detected ({result.detector_name})",
            message=(
                f"Series '{result.series_name}' shows {result.detector_name} drift "
                f"(statistic={result.statistic:.4f}, severity={result.severity:.2f}). "
                f"Reference window: {result.reference_window_size} samples. "
                f"Current window: {result.current_window_size} samples."
            ),
            series_name=result.series_name,
            metric_name=f"{result.detector_name}_statistic",
            metric_value=result.statistic,
            threshold=threshold,
            context=result.details,
        )
        alerts.append(alert)
        self.alert_repo.save(alert)
        self._log_alert(alert)

        return alerts

    def process_forecast_health(self, result: ForecastHealthResult) -> list[Alert]:
        alerts: list[Alert] = []

        for alert_msg in result.alerts_raised:
            level = (
                AlertLevel.CRITICAL if "CRITICAL" in alert_msg else AlertLevel.WARNING
            )
            alert = Alert(
                level=level,
                category=AlertCategory.FORECAST_DEGRADATION,
                title="Forecast performance degradation",
                message=alert_msg,
                series_name=result.series_name,
                metric_name="smape",
                metric_value=result.current_metrics.smape,
                threshold=self.config.forecast.smape_threshold,
                context={
                    "degradation_factor": result.degradation_factor,
                    "health_score": result.health_score,
                },
            )
            alerts.append(alert)
            self.alert_repo.save(alert)
            self._log_alert(alert)

        return alerts

    def _log_alert(self, alert: Alert) -> None:
        if self.config.alerting.log_to_console:
            log_fn = (
                logger.warning if alert.level == AlertLevel.WARNING else logger.error
            )
            log_fn(alert.summary)
