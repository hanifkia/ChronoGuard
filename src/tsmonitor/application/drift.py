"""Distribution, feature and seasonal drift detection."""

from __future__ import annotations

import numpy as np
from scipy import stats
from scipy.spatial.distance import jensenshannon

from tsmonitor.domain.models import DriftReport, SeasonalDriftReport


def _histograms(ref: np.ndarray, cur: np.ndarray, bins: int = 10):
    edges = np.histogram_bin_edges(np.concatenate([ref, cur]), bins=bins)
    p, _ = np.histogram(ref, bins=edges)
    q, _ = np.histogram(cur, bins=edges)
    eps = 1e-6
    p = p / p.sum() + eps
    q = q / q.sum() + eps
    return p, q


def psi(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    p, q = _histograms(ref, cur, bins)
    return float(np.sum((p - q) * np.log(p / q)))


def js_divergence(ref: np.ndarray, cur: np.ndarray, bins: int = 10) -> float:
    p, q = _histograms(ref, cur, bins)
    return float(jensenshannon(p, q) ** 2)


def wasserstein(ref: np.ndarray, cur: np.ndarray) -> float:
    return float(stats.wasserstein_distance(ref, cur))


def ks_test(ref: np.ndarray, cur: np.ndarray) -> float:
    return float(stats.ks_2samp(ref, cur).pvalue)


def detect_drift(ref: np.ndarray, cur: np.ndarray, psi_threshold: float = 0.2) -> DriftReport:
    """Aggregate distribution + feature drift into a single report."""
    ref = np.asarray(ref, dtype=float)
    cur = np.asarray(cur, dtype=float)
    psi_v = psi(ref, cur)
    js_v = js_divergence(ref, cur)
    w_v = wasserstein(ref, cur)
    ks_p = ks_test(ref, cur)

    mean_shift = float(abs(np.mean(cur) - np.mean(ref)))
    var_shift = float(abs(np.var(cur) - np.var(ref)))

    # Normalised composite drift score in [0, 1].
    drift_score = float(min(1.0, 0.5 * min(psi_v / 0.5, 1.0) + 0.5 * js_v))

    return DriftReport(
        psi=psi_v,
        jensen_shannon=js_v,
        wasserstein=w_v,
        ks_pvalue=ks_p,
        mean_shift=mean_shift,
        variance_shift=var_shift,
        drift_score=drift_score,
        drifted=psi_v > psi_threshold or ks_p < 0.05,
    )


def seasonal_strength(values: np.ndarray, period: int) -> float:
    """STL-based seasonal strength in [0, 1]."""
    from statsmodels.tsa.seasonal import STL

    if len(values) < 2 * period:
        return 0.0
    res = STL(values, period=period, robust=True).fit()
    var_resid = np.var(res.resid)
    var_sr = np.var(res.seasonal + res.resid)
    return float(max(0.0, 1.0 - var_resid / var_sr)) if var_sr > 0 else 0.0


def detect_seasonal_drift(ref: np.ndarray, cur: np.ndarray, period: int) -> SeasonalDriftReport:
    s_ref = seasonal_strength(np.asarray(ref, dtype=float), period)
    s_cur = seasonal_strength(np.asarray(cur, dtype=float), period)
    return SeasonalDriftReport(
        strength_ref=s_ref,
        strength_cur=s_cur,
        strength_change=abs(s_cur - s_ref),
    )
