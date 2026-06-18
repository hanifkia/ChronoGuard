"""Data-quality monitoring use-cases."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from tsmonitor.domain.models import QualityLevel, QualityReport


def max_consecutive_missing(series: pd.Series) -> int:
    is_na = series.isna().astype(int)
    if is_na.sum() == 0:
        return 0
    groups = (is_na != is_na.shift()).cumsum()
    runs = is_na.groupby(groups).sum()
    return int(runs.max())


def outlier_ratio(values: np.ndarray, z_thresh: float = 3.5) -> float:
    """Outlier ratio via modified z-score (robust to outliers)."""
    if values.size == 0:
        return 0.0
    median = np.median(values)
    mad = np.median(np.abs(values - median))
    if mad == 0:
        return 0.0
    modified_z = 0.6745 * (values - median) / mad
    return float(np.mean(np.abs(modified_z) > z_thresh))


def signal_to_noise(values: np.ndarray) -> float:
    if values.size == 0 or np.std(values) == 0:
        return 0.0
    return float(np.abs(np.mean(values)) / np.std(values))


def classify_snr(snr: float) -> QualityLevel:
    if snr < 1.0:
        return QualityLevel.LOW
    if snr < 4.0:
        return QualityLevel.MEDIUM
    return QualityLevel.HIGH


def assess_quality(series: pd.Series) -> QualityReport:
    """Full data-quality report for a single time series."""
    total = len(series)
    missing_ratio = float(series.isna().mean()) if total else 0.0
    clean = series.dropna().to_numpy(dtype=float)
    snr = signal_to_noise(clean)

    return QualityReport(
        missing_ratio=missing_ratio,
        max_consecutive_missing=max_consecutive_missing(series),
        outlier_ratio=outlier_ratio(clean),
        mean=float(np.mean(clean)) if clean.size else 0.0,
        median=float(np.median(clean)) if clean.size else 0.0,
        std=float(np.std(clean)) if clean.size else 0.0,
        variance=float(np.var(clean)) if clean.size else 0.0,
        skewness=float(stats.skew(clean)) if clean.size > 2 else 0.0,
        kurtosis=float(stats.kurtosis(clean)) if clean.size > 3 else 0.0,
        snr=snr,
        snr_quality=classify_snr(snr),
    )
