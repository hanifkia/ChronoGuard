"""Abstract contracts (Protocols) for SOLID dependency inversion."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np


@runtime_checkable
class ConceptDriftDetector(Protocol):
    """Streaming concept-drift detector with a unified interface."""

    def update(self, value: float) -> bool:
        """Feed one observation; return True if drift is detected."""
        ...

    def reset(self) -> None:
        """Reset internal state."""
        ...


@runtime_checkable
class DistributionMetric(Protocol):
    """Compares a reference vs. current sample, returns a scalar score."""

    name: str

    def compute(self, reference: np.ndarray, current: np.ndarray) -> float: ...
