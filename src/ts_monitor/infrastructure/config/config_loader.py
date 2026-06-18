"""
YAML-based configuration system.

Design decision: Configuration is loaded once at startup and passed
via dependency injection to all components. This avoids global state
and makes components easily testable with custom configs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml


@dataclass
class QualityConfig:
    missing_threshold: float = 0.05
    outlier_method: str = "iqr"  # iqr, zscore, isolation_forest
    iqr_k: float = 1.5
    zscore_threshold: float = 3.0
    isolation_forest_contamination: float = 0.05
    check_frequency: bool = True
    duplicate_check: bool = True


@dataclass
class DriftConfig:
    reference_window_days: int = 30
    current_window_days: int = 7
    psi_threshold: float = 0.2
    psi_bins: int = 10
    js_threshold: float = 0.1
    wasserstein_threshold: float = 0.1
    ks_statistic_threshold: float = 0.1
    ks_p_value_threshold: float = 0.05
    run_psi: bool = True
    run_js: bool = True
    run_wasserstein: bool = True
    run_ks: bool = True


@dataclass
class ConceptDriftConfig:
    run_adwin: bool = True
    run_page_hinkley: bool = True
    run_ddm: bool = True
    adwin_delta: float = 0.002
    ph_threshold: float = 50.0
    ph_delta: float = 0.005
    ddm_warning_level: float = 2.0
    ddm_drift_level: float = 3.0


@dataclass
class ForecastConfig:
    smape_threshold: float = 0.15
    mape_threshold: float = 0.15
    degradation_threshold: float = 0.30
    baseline_window_days: int = 30


@dataclass
class ProfilingConfig:
    seasonal_period: int = 24
    run_stationarity: bool = True
    run_decomposition: bool = True


@dataclass
class AlertingConfig:
    storage_dir: str = "./reports"
    log_to_console: bool = True


@dataclass
class MonitoringConfig:
    quality: QualityConfig = field(default_factory=QualityConfig)
    drift: DriftConfig = field(default_factory=DriftConfig)
    concept_drift: ConceptDriftConfig = field(default_factory=ConceptDriftConfig)
    forecast: ForecastConfig = field(default_factory=ForecastConfig)
    profiling: ProfilingConfig = field(default_factory=ProfilingConfig)
    alerting: AlertingConfig = field(default_factory=AlertingConfig)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "MonitoringConfig":
        """Load configuration from a YAML file."""
        with open(path) as f:
            raw = yaml.safe_load(f) or {}

        return cls(
            quality=QualityConfig(**raw.get("quality", {})),
            drift=DriftConfig(**raw.get("drift", {})),
            concept_drift=ConceptDriftConfig(**raw.get("concept_drift", {})),
            forecast=ForecastConfig(**raw.get("forecast", {})),
            profiling=ProfilingConfig(**raw.get("profiling", {})),
            alerting=AlertingConfig(**raw.get("alerting", {})),
        )

    @classmethod
    def default(cls) -> "MonitoringConfig":
        return cls()

    def to_yaml(self, path: str | Path) -> None:
        """Export current config to YAML for inspection."""
        config_dict = {
            "quality": self.quality.__dict__,
            "drift": self.drift.__dict__,
            "concept_drift": self.concept_drift.__dict__,
            "forecast": self.forecast.__dict__,
            "profiling": self.profiling.__dict__,
            "alerting": self.alerting.__dict__,
        }
        with open(path, "w") as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)
