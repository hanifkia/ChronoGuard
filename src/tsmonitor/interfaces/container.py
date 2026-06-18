"""Lightweight dependency-injection container."""

from __future__ import annotations

from functools import lru_cache

from tsmonitor.application.alerting import AlertEngine
from tsmonitor.infrastructure.config import Config, load_config


class Container:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.alert_engine = AlertEngine(config.alerts.rules)


@lru_cache
def get_container() -> Container:
    return Container(load_config())
