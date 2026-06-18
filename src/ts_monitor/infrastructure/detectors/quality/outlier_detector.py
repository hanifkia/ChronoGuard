"""
Multi-strategy outlier detection.

Implements IQR, Z-Score, and Isolation Forest strategies
following the Strategy design pattern via the OutlierDetector interface.
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from ts_monitor.domain.entities.quality_result import OutlierResult
from ts_monitor.domain.entities.time_series import TimeSeries
from ts_monitor.domain.interfaces.detectors import OutlierDetector


class IQROutlierDetector(OutlierDetector):
    """
    Interquartile Range method.
    Robust to skewed distributions. Works well for IoT sensor data.

    Outlier condition: value < Q1 - k*IQR or value > Q3 + k*IQR
    Default k=1.5 (Tukey's fence). k=3.0 for extreme outliers only.
    """

    def __init__(self, k: float = 1.5) -> None:
        self.k = k

    @property
    def name(self) -> str:
        return f"IQR(k={self.k})"

    def detect(self, series: TimeSeries) -> OutlierResult:
        values = series.data.dropna().values
        q1, q3 = np.percentile(values, [25, 75])
        iqr = q3 - q1
        lower = q1 - self.k * iqr
        upper = q3 + self.k * iqr

        outlier_mask = (series.data < lower) | (series.data > upper)
        outlier_indices = list(np.where(outlier_mask.values)[0])
        outlier_values = list(series.data.iloc[outlier_indices].values)

        return OutlierResult(
            series_name=series.name,
            method=self.name,
            outlier_count=int(outlier_mask.sum()),
            outlier_rate=float(outlier_mask.mean()),
            outlier_indices=outlier_indices[:100],
            outlier_values=[float(v) for v in outlier_values[:100]],
            threshold_info={
                "lower": float(lower),
                "upper": float(upper),
                "iqr": float(iqr),
            },
        )


class ZScoreOutlierDetector(OutlierDetector):
    """
    Z-Score method.
    Assumes approximate normality. Good for telecoms KPIs.

    Outlier condition: |z| > threshold
    Default threshold=3 (covers 99.7% of normal distribution).
    """

    def __init__(self, threshold: float = 3.0) -> None:
        self.threshold = threshold

    @property
    def name(self) -> str:
        return f"ZScore(threshold={self.threshold})"

    def detect(self, series: TimeSeries) -> OutlierResult:
        values = series.data.dropna()
        mean = float(values.mean())
        std = float(values.std())

        if std == 0:
            return OutlierResult(
                series_name=series.name,
                method=self.name,
                outlier_count=0,
                outlier_rate=0.0,
                threshold_info={"mean": mean, "std": std, "threshold": self.threshold},
            )

        z_scores = np.abs((series.data - mean) / std)
        outlier_mask = z_scores > self.threshold
        outlier_indices = list(np.where(outlier_mask.values)[0])
        outlier_values = list(series.data.iloc[outlier_indices].values)

        return OutlierResult(
            series_name=series.name,
            method=self.name,
            outlier_count=int(outlier_mask.sum()),
            outlier_rate=float(outlier_mask.mean()),
            outlier_indices=outlier_indices[:100],
            outlier_values=[float(v) for v in outlier_values[:100]],
            threshold_info={"mean": mean, "std": std, "threshold": self.threshold},
        )


class IsolationForestDetector(OutlierDetector):
    """
    Isolation Forest: tree-based anomaly detection.
    Best for complex, multimodal distributions.
    Handles non-Gaussian IoT sensor readings effectively.

    Design decision: contamination is the expected proportion of anomalies.
    This should be tuned per use case in the YAML config.
    """

    def __init__(
        self,
        contamination: float = 0.05,
        n_estimators: int = 100,
        random_state: int = 42,
    ) -> None:
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state

    @property
    def name(self) -> str:
        return f"IsolationForest(contamination={self.contamination})"

    def detect(self, series: TimeSeries) -> OutlierResult:
        clean_data = series.data.dropna()
        X = clean_data.values.reshape(-1, 1)

        model = IsolationForest(
            contamination=self.contamination,
            n_estimators=self.n_estimators,
            random_state=self.random_state,
        )
        predictions = model.fit_predict(X)
        # -1 = outlier, 1 = inlier
        outlier_mask_clean = predictions == -1

        # Map back to original series index (accounting for NaN positions)
        full_mask = series.data.isna().copy()
        full_mask[clean_data.index] = outlier_mask_clean

        outlier_indices = list(np.where(full_mask.values)[0])
        outlier_values = list(series.data.iloc[outlier_indices].values)

        return OutlierResult(
            series_name=series.name,
            method=self.name,
            outlier_count=int(outlier_mask_clean.sum()),
            outlier_rate=float(outlier_mask_clean.mean()),
            outlier_indices=outlier_indices[:100],
            outlier_values=[float(v) for v in outlier_values[:100] if not np.isnan(v)],
            threshold_info={"contamination": self.contamination},
        )
