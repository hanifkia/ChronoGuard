# Drift Detection

The toolkit distinguishes three kinds of drift.

## 1. Distribution drift (`application/drift.py`)

Compares a **reference** window vs. a **current** window.

| Metric | Meaning | Typical threshold |
|--------|---------|-------------------|
| **PSI** | Population Stability Index | `>0.1` minor, `>0.2` significant |
| **Jensen–Shannon** | symmetric, bounded `[0,1]` divergence | `>0.1` notable |
| **Wasserstein** | earth-mover distance (scale-dependent) | domain-specific |
| **KS test** | two-sample distribution test | `p<0.05` ⇒ drift |

A composite **drift score** ∈ `[0,1]` combines PSI and JS for alerting.

```python  
from tsmonitor.application.drift import detect_drift  
report = detect_drift(reference, current, psi_threshold=0.2)  
# report.psi, report.jensen_shannon, report.drift_score, report.drifted  
```

## 2. Feature drift

Tracks first/second-moment shifts: `mean_shift`, `variance_shift`,
plus the metrics above for quantile behaviour.

## 3. Seasonal drift

Uses **STL decomposition** to estimate seasonal strength on each window
and reports the absolute change:

```python  
from tsmonitor.application.drift import detect_seasonal_drift  
r = detect_seasonal_drift(reference, current, period=24)  
# r.strength_ref, r.strength_cur, r.strength_change  
```

## 4. Concept drift (streaming) — `application/concept_drift.py`

Online detectors with a unified `update(value) -> bool` interface:

| Detector | Use case |
|----------|----------|
| **ADWIN** | adaptive windowing on the value stream |
| **Page-Hinkley** | sudden mean shifts |
| **CUSUM** | cumulative-sum change detection |
| **DDM** | error-rate based (classification) |
| **EDDM** | early detection via inter-error distance |

```python  
from tsmonitor.application.concept_drift import make_detector  
det = make_detector("cusum", threshold=5.0)  
drift = any(det.update(x) for x in stream)  
```

Add a new detector by registering it in `REGISTRY` (Open/Closed principle).