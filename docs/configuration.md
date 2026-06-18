# Configuration Reference

ts-monitor is configured via YAML files validated by Pydantic.

## Loading a config

```python  
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig  

# From YAML file  
config = MonitoringConfig.from_yaml("configs/production.yaml")  

# Default (no file needed)  
config = MonitoringConfig.default()  
```

## Passing config to CLI

```bash  
ts-monitor run --data data/sample.csv --config configs/production.yaml ...  
```

---

## Full Reference

### `monitoring`

```yaml  
monitoring:  
  series_name: "sensor_A"       # Name shown in reports and alerts  
  expected_frequency: "1H"      # pandas offset alias; null = auto-detect  
  seasonal_period: 24           # Used for STL decomposition  
```

---

### `quality.missing`

```yaml  
quality:  
  missing:  
    warning_threshold: 0.05     # Float [0, 1] — missing rate → WARNING  
    critical_threshold: 0.15    # Float [0, 1] — missing rate → CRITICAL  
    min_consecutive_block: 3    # Minimum gap length to report as a block  
```

---

### `quality.outlier`

```yaml  
quality:  
  outlier:  
    iqr:  
      enabled: true  
      k: 1.5                    # IQR multiplier (Tukey fence)  
      warning_rate: 0.03        # Outlier rate → WARNING  
      critical_rate: 0.10       # Outlier rate → CRITICAL  

    zscore:  
      enabled: true  
      threshold: 3.0            # |z| > threshold → outlier  

    isolation_forest:  
      enabled: true  
      contamination: 0.05       # Expected fraction of outliers  
      n_estimators: 100  
      random_state: 42  
```

---

### `quality.frequency`

```yaml  
quality:  
  frequency:  
    enabled: true  
    tolerance_pct: 0.01         # Allowed deviation from expected interval  
```

---

### `quality.duplicates`

```yaml  
quality:  
  duplicates:  
    enabled: true  
    warning_threshold: 0.01     # Duplicate rate → WARNING  
```

---

### `drift`

```yaml  
drift:  
  psi:  
    enabled: true  
    threshold: 0.20             # PSI score above this → drift detected  
    n_bins: 10                  # Histogram bins  

  js_divergence:  
    enabled: true  
    threshold: 0.10             # JSD above this → drift detected  

  wasserstein:  
    enabled: true  
    threshold: 0.10             # Normalised distance above this → drift  

  ks_test:  
    enabled: true  
    statistic_threshold: 0.10   # KS statistic above this  
    p_value_threshold: 0.05     # AND p-value below this → drift  

  concept_drift:  
    adwin:  
      enabled: true  
      delta: 0.002              # Confidence parameter (lower = more sensitive)  
    page_hinkley:  
      enabled: true  
      threshold: 50.0           # Cumulative sum threshold  
      alpha: 0.005              # Allowable mean increase per step  
    ddm:  
      enabled: true  
      warning_level: 2.0        # Warning zone multiplier  
      drift_level: 3.0          # Drift zone multiplier  
      min_n_samples: 30         # Minimum samples before detection starts  
```

---

### `forecast`

```yaml  
forecast:  
  smape_alert_threshold: 0.15   # SMAPE above this raises an alert  
  degradation_threshold: 0.30   # Relative worsening vs baseline → DEGRADED  
  min_samples: 10               # Minimum samples to compute metrics  
```

---

### `scoring`

```yaml  
scoring:  
  weights:  
    quality: 0.35               # Must sum to 1.0  
    drift: 0.25  
    forecast: 0.40  

  bands:  
    green: 80                   # Score >= 80 → GREEN  
    yellow: 60                  # Score >= 60 → YELLOW  
    orange: 40                  # Score >= 40 → ORANGE  
                                # Score <  40 → RED  
```

---

### `alerting`

```yaml  
alerting:  
  enabled: true  
  channels:                     # Future: slack, pagerduty, email  
    - slack  
  deduplicate_window_minutes: 60  
```

---

## Precedence

Config values are resolved in this order (highest wins):

```  
CLI flags  >  environment variables  >  YAML file  >  built-in defaults  
```