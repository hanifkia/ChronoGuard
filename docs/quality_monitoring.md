# Quality Monitoring

Implemented in `application/quality.py` and `application/profiling.py`.

## Missing data
- **Missing ratio** — fraction of NaNs.
- **Max consecutive missing** — longest NaN run (gap detection for sensors).

```python  
from tsmonitor.application.quality import assess_quality  
q = assess_quality(series)  
q.missing_ratio, q.max_consecutive_missing  
```

## Outliers
Robust **modified Z-score** (median + MAD), threshold `3.5` by default —
resistant to the very outliers it detects, unlike plain Z-score.

## Statistical profile
`mean, median, std, variance, skewness, kurtosis` via NumPy/SciPy.

## Signal-to-Noise Ratio
`SNR = |mean| / std`, classified:

| SNR | Quality |
|-----|---------|
| `<1` | LOW |
| `1–4` | MEDIUM |
| `>4` | HIGH |

## Time-series characteristics (`profiling.py`)
- **Stationarity** — combined **ADF** (`p<0.05`) and **KPSS** (`p>0.05`).
- **Trend strength** — `1 − Var(resid)/Var(series)` from a linear fit.
- **Seasonality strength** — STL-based, ∈ `[0,1]`.

```python  
from tsmonitor.application.profiling import profile_series  
p = profile_series(series, period=24)  
TimeSeriesProfile(  
    seasonality_strength=p.seasonality_strength,  
    stationarity=p.stationarity,  
    trend_strength=p.trend_strength,  
    snr=p.snr,  
)  
```