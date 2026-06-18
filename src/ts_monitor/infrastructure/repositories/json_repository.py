"""
JSON file-based repository implementation.

Stores all monitoring results as JSON files in a specified directory.
Zero external dependencies — suitable for development and edge deployments.

Design decision: Each entity type has its own JSON file per series.
This keeps files small and enables quick series-specific queries.
For high-throughput production use, swap in SQLiteRepository.
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from ts_monitor.domain.entities.alert import Alert, AlertLevel
from ts_monitor.domain.entities.drift_result import DriftResult
from ts_monitor.domain.entities.forecast_result import ForecastMetrics
from ts_monitor.domain.entities.quality_result import QualityReport
from ts_monitor.domain.interfaces.repositories import (
    AlertRepository,
    DriftRepository,
    ForecastRepository,
    QualityRepository,
)


def _load_json(path: Path) -> list[dict]:
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return []


def _save_json(path: Path, data: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


class JSONAlertRepository(AlertRepository):
    def __init__(self, storage_dir: str = "./reports") -> None:
        self.path = Path(storage_dir) / "alerts.json"

    def save(self, alert: Alert) -> None:
        records = _load_json(self.path)
        records.append(alert.to_dict())
        _save_json(self.path, records)

    def get_by_series(self, series_name: str) -> list[Alert]:
        return [
            self._from_dict(r)
            for r in _load_json(self.path)
            if r["series_name"] == series_name
        ]

    def get_by_level(self, level: str) -> list[Alert]:
        return [
            self._from_dict(r) for r in _load_json(self.path) if r["level"] == level
        ]

    def get_recent(self, limit: int = 100) -> list[Alert]:
        records = _load_json(self.path)
        records_sorted = sorted(records, key=lambda x: x["raised_at"], reverse=True)
        return [self._from_dict(r) for r in records_sorted[:limit]]

    def acknowledge(self, alert_id: str) -> None:
        records = _load_json(self.path)
        for r in records:
            if r["alert_id"] == alert_id:
                r["acknowledged"] = True
        _save_json(self.path, records)

    @staticmethod
    def _from_dict(d: dict) -> Alert:
        from ts_monitor.domain.entities.alert import AlertCategory, AlertLevel

        return Alert(
            level=AlertLevel(d["level"]),
            category=AlertCategory(d["category"]),
            title=d["title"],
            message=d["message"],
            series_name=d["series_name"],
            metric_name=d.get("metric_name"),
            metric_value=d.get("metric_value"),
            threshold=d.get("threshold"),
            context=d.get("context", {}),
            alert_id=d["alert_id"],
            raised_at=datetime.fromisoformat(d["raised_at"]),
            acknowledged=d.get("acknowledged", False),
        )


class JSONDriftRepository(DriftRepository):
    def __init__(self, storage_dir: str = "./reports") -> None:
        self.storage_dir = Path(storage_dir)

    def _path_for(self, series_name: str) -> Path:
        safe_name = series_name.replace("/", "_").replace(" ", "_")
        return self.storage_dir / "drift" / f"{safe_name}.json"

    def save(self, result: DriftResult) -> None:
        path = self._path_for(result.series_name)
        records = _load_json(path)
        records.append(result.to_dict())
        _save_json(path, records)

    def get_history(
        self,
        series_name: str,
        detector_name: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> list[DriftResult]:
        records = _load_json(self._path_for(series_name))
        if detector_name:
            records = [r for r in records if r["detector_name"] == detector_name]
        if since:
            records = [
                r for r in records if datetime.fromisoformat(r["computed_at"]) >= since
            ]
        return records  # Return raw dicts for dashboard use


class JSONQualityRepository(QualityRepository):
    def __init__(self, storage_dir: str = "./reports") -> None:
        self.storage_dir = Path(storage_dir)

    def _path_for(self, series_name: str) -> Path:
        safe_name = series_name.replace("/", "_").replace(" ", "_")
        return self.storage_dir / "quality" / f"{safe_name}.json"

    def save(self, report: QualityReport) -> None:
        path = self._path_for(report.series_name)
        records = _load_json(path)
        records.append(report.to_dict())
        _save_json(path, records)

    def get_latest(self, series_name: str) -> Optional[dict]:
        records = _load_json(self._path_for(series_name))
        if not records:
            return None
        return sorted(records, key=lambda x: x["computed_at"])[-1]

    def get_history(self, series_name: str) -> list[dict]:
        return _load_json(self._path_for(series_name))


class JSONForecastRepository(ForecastRepository):
    def __init__(self, storage_dir: str = "./reports") -> None:
        self.storage_dir = Path(storage_dir)

    def _path_for(self, series_name: str) -> Path:
        safe_name = series_name.replace("/", "_").replace(" ", "_")
        return self.storage_dir / "forecast" / f"{safe_name}.json"

    def save(self, metrics: ForecastMetrics) -> None:
        path = self._path_for(metrics.series_name)
        records = _load_json(path)
        records.append(metrics.to_dict())
        _save_json(path, records)

    def get_baseline(self, series_name: str) -> Optional[dict]:
        records = _load_json(self._path_for(series_name))
        if not records:
            return None
        return sorted(records, key=lambda x: x["computed_at"])[0]

    def get_history(self, series_name: str) -> list[dict]:
        return _load_json(self._path_for(series_name))
