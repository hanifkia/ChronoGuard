"""YAML-backed configuration with Pydantic validation."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class QualityConfig(BaseModel):
    missing_threshold: float = 0.1
    outlier_z: float = 3.5


class DriftConfig(BaseModel):
    psi_threshold: float = 0.2
    seasonal_period: int = 24


class AlertConfig(BaseModel):
    rules: dict[str, dict[str, float]] = Field(
        default_factory=lambda: {
            "drift_score": {"warning": 0.2, "critical": 0.4},
            "missing_ratio": {"warning": 0.1, "critical": 0.3},
            "smape_change": {"warning": 20.0, "critical": 40.0},
        }
    )


class Config(BaseModel):
    quality: QualityConfig = QualityConfig()
    drift: DriftConfig = DriftConfig()
    alerts: AlertConfig = AlertConfig()


def load_config(path: str | Path | None = None) -> Config:
    if path is None:
        return Config()
    data = yaml.safe_load(Path(path).read_text()) or {}
    return Config(**data)
