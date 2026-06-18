"""Pydantic request/response schemas for the API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SeriesRequest(BaseModel):
    series_id: str = "series"
    values: list[float] = Field(..., min_length=2)
    period: int = 24


class DriftRequest(BaseModel):
    series_id: str = "series"
    reference: list[float] = Field(..., min_length=2)
    current: list[float] = Field(..., min_length=2)


class ForecastRequest(BaseModel):
    series_id: str = "series"
    y_true: list[float] = Field(..., min_length=1)
    y_pred: list[float] = Field(..., min_length=1)
    window: int = 24
