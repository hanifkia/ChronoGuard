"""
Alert domain entity.
Alerts are first-class citizens in the monitoring domain.
They carry full context about what triggered them.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class AlertLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertCategory(str, Enum):
    DATA_QUALITY = "DATA_QUALITY"
    STATISTICAL_DRIFT = "STATISTICAL_DRIFT"
    CONCEPT_DRIFT = "CONCEPT_DRIFT"
    FORECAST_DEGRADATION = "FORECAST_DEGRADATION"
    SYSTEM = "SYSTEM"


@dataclass
class Alert:
    """
    Immutable alert raised by any monitoring detector.

    Design decision: Alerts are value objects with identity (UUID).
    They are never mutated after creation — only created and queried.
    """

    level: AlertLevel
    category: AlertCategory
    title: str
    message: str
    series_name: str
    metric_name: Optional[str] = None
    metric_value: Optional[float] = None
    threshold: Optional[float] = None
    context: dict[str, Any] = field(default_factory=dict)
    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    raised_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged: bool = False

    @property
    def is_critical(self) -> bool:
        return self.level == AlertLevel.CRITICAL

    @property
    def summary(self) -> str:
        metric_info = ""
        if self.metric_value is not None and self.threshold is not None:
            metric_info = f" [{self.metric_name}={self.metric_value:.4f}, threshold={self.threshold:.4f}]"
        return f"[{self.level.value}] {self.category.value}: {self.title}{metric_info}"

    def to_dict(self) -> dict:
        return {
            "alert_id": self.alert_id,
            "level": self.level.value,
            "category": self.category.value,
            "title": self.title,
            "message": self.message,
            "series_name": self.series_name,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
            "context": self.context,
            "raised_at": self.raised_at.isoformat(),
            "acknowledged": self.acknowledged,
        }

    def __str__(self) -> str:
        return self.summary
