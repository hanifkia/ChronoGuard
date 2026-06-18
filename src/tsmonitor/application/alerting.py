"""Rule-based alerting engine."""

from __future__ import annotations

from tsmonitor.domain.models import Alert, Severity


class AlertEngine:
    """Evaluates numeric metrics against configured thresholds.

    Config shape:
        {"drift_score": {"warning": 0.2, "critical": 0.4},
         "missing_ratio": {"warning": 0.1, "critical": 0.3}}
    """

    def __init__(self, rules: dict[str, dict[str, float]]) -> None:
        self.rules = rules

    def evaluate(self, metrics: dict[str, float]) -> list[Alert]:
        alerts: list[Alert] = []
        for name, value in metrics.items():
            rule = self.rules.get(name)
            if rule is None:
                continue
            crit = rule.get("critical")
            warn = rule.get("warning")
            if crit is not None and value >= crit:
                alerts.append(self._mk(name, Severity.CRITICAL, value, crit))
            elif warn is not None and value >= warn:
                alerts.append(self._mk(name, Severity.WARNING, value, warn))
        return alerts

    @staticmethod
    def _mk(name: str, sev: Severity, value: float, thr: float) -> Alert:
        return Alert(
            name=name,
            severity=sev,
            message=f"{name}={value:.4f} breached {sev.value} threshold {thr}",
            value=value,
            threshold=thr,
        )
