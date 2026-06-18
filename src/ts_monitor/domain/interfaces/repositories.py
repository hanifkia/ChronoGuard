"""
Abstract repository interfaces (ports in hexagonal architecture).
The domain layer defines WHAT it needs. Infrastructure implements HOW.
This enables swapping storage backends (SQLite, JSON, PostgreSQL)
without touching business logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from ts_monitor.domain.entities.alert import Alert
from ts_monitor.domain.entities.drift_result import DriftResult, ConceptDriftResult
from ts_monitor.domain.entities.forecast_result import ForecastMetrics
from ts_monitor.domain.entities.quality_result import QualityReport


class AlertRepository(ABC):
    @abstractmethod
    def save(self, alert: Alert) -> None: ...

    @abstractmethod
    def get_by_series(self, series_name: str) -> list[Alert]: ...

    @abstractmethod
    def get_by_level(self, level: str) -> list[Alert]: ...

    @abstractmethod
    def get_recent(self, limit: int = 100) -> list[Alert]: ...

    @abstractmethod
    def acknowledge(self, alert_id: str) -> None: ...


class DriftRepository(ABC):
    @abstractmethod
    def save(self, result: DriftResult) -> None: ...

    @abstractmethod
    def get_history(
        self,
        series_name: str,
        detector_name: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> list[DriftResult]: ...


class QualityRepository(ABC):
    @abstractmethod
    def save(self, report: QualityReport) -> None: ...

    @abstractmethod
    def get_latest(self, series_name: str) -> Optional[QualityReport]: ...

    @abstractmethod
    def get_history(self, series_name: str) -> list[QualityReport]: ...


class ForecastRepository(ABC):
    @abstractmethod
    def save(self, metrics: ForecastMetrics) -> None: ...

    @abstractmethod
    def get_baseline(self, series_name: str) -> Optional[ForecastMetrics]: ...

    @abstractmethod
    def get_history(self, series_name: str) -> list[ForecastMetrics]: ...
