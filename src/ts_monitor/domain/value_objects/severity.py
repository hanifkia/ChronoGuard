"""Severity value object with ordered comparison support."""

from enum import IntEnum


class Severity(IntEnum):
    """
    Ordered severity levels.
    IntEnum allows direct comparison: Severity.HIGH > Severity.LOW
    """

    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def from_score(cls, score: float) -> "Severity":
        """
        Map a normalized score [0, 1] to a severity level.
        Higher score = more severe.
        """
        if score < 0.1:
            return cls.NONE
        elif score < 0.3:
            return cls.LOW
        elif score < 0.6:
            return cls.MEDIUM
        elif score < 0.85:
            return cls.HIGH
        else:
            return cls.CRITICAL

    def to_alert_level_str(self) -> str:
        mapping = {
            Severity.NONE: "INFO",
            Severity.LOW: "INFO",
            Severity.MEDIUM: "WARNING",
            Severity.HIGH: "WARNING",
            Severity.CRITICAL: "CRITICAL",
        }
        return mapping[self]
