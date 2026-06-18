"""
Core Time Series entity - the central domain object.
All monitoring operations are performed on TimeSeries instances.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class TimeSeriesMetadata:
    """Immutable metadata describing a time series."""

    name: str
    source: str
    expected_frequency: Optional[str] = None  # pandas freq string: '1H', '15min', etc.
    unit: Optional[str] = None
    description: Optional[str] = None
    tags: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "source": self.source,
            "expected_frequency": self.expected_frequency,
            "unit": self.unit,
            "description": self.description,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class TimeSeries:
    """
    Core domain entity representing a univariate time series.

    Design decision: We wrap a pandas Series rather than subclassing it
    to keep the domain layer free from infrastructure concerns.
    The entity enforces invariants and provides domain-relevant operations.
    """

    data: pd.Series
    metadata: TimeSeriesMetadata

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        if not isinstance(self.data.index, pd.DatetimeIndex):
            raise ValueError(
                f"TimeSeries '{self.metadata.name}' must have a DatetimeIndex. "
                f"Got: {type(self.data.index)}"
            )
        if self.data.empty:
            raise ValueError(f"TimeSeries '{self.metadata.name}' cannot be empty.")

    @property
    def name(self) -> str:
        return self.metadata.name

    @property
    def length(self) -> int:
        return len(self.data)

    @property
    def start(self) -> pd.Timestamp:
        return self.data.index.min()

    @property
    def end(self) -> pd.Timestamp:
        return self.data.index.max()

    @property
    def values(self) -> np.ndarray:
        return self.data.values.astype(float)

    @property
    def timestamps(self) -> pd.DatetimeIndex:
        return self.data.index

    @property
    def missing_rate(self) -> float:
        return float(self.data.isna().mean())

    @property
    def fingerprint(self) -> str:
        """Deterministic hash for caching and deduplication."""
        content = f"{self.name}{self.start}{self.end}{self.length}"
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def slice_window(self, start: datetime, end: datetime) -> TimeSeries:
        """Return a new TimeSeries sliced to the given window."""
        sliced = self.data.loc[start:end]
        return TimeSeries(data=sliced, metadata=self.metadata)

    def to_dataframe(self) -> pd.DataFrame:
        return self.data.to_frame(name=self.name)

    @classmethod
    def from_dataframe(
        cls,
        df: pd.DataFrame,
        value_column: str,
        timestamp_column: Optional[str] = None,
        name: str = "series",
        source: str = "unknown",
        expected_frequency: Optional[str] = None,
    ) -> TimeSeries:
        """
        Factory method: construct a TimeSeries from a DataFrame.
        Handles timestamp parsing and index setting automatically.
        """
        df = df.copy()

        if timestamp_column:
            df[timestamp_column] = pd.to_datetime(df[timestamp_column])
            df = df.set_index(timestamp_column)
        elif not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

        df = df.sort_index()
        series = df[value_column].astype(float)

        metadata = TimeSeriesMetadata(
            name=name,
            source=source,
            expected_frequency=expected_frequency,
        )
        return cls(data=series, metadata=metadata)

    def __repr__(self) -> str:
        return (
            f"TimeSeries(name='{self.name}', "
            f"length={self.length}, "
            f"range=[{self.start} → {self.end}], "
            f"missing={self.missing_rate:.1%})"
        )
