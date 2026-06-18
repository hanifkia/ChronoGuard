# CLI Reference

All commands follow the pattern:

```bash  
ts-monitor <command> [OPTIONS]  
```

Run `ts-monitor --help` or `ts-monitor <command> --help` for inline help.

---

## `profile`

Compute and display a statistical profile of a time series.

```bash  
ts-monitor profile DATA_FILE [OPTIONS]  
```

| Option | Type | Default | Description |
|---|---|---|---|
| `--value-col` | str | `value` | Column containing the values |
| `--ts-col` | str | `timestamp` | Column containing timestamps |
| `--name` | str | filename stem | Series name |
| `--config` | path | built-in defaults | Path to YAML config |
| `--output` | path | none | Save JSON profile to this path |
| `--no-print` | flag | false | Suppress console output |

### Example

```bash  
ts-monitor profile data/sample.csv \
  --value-col value \
  --ts-col    timestamp \
  --name      sensor_A \
  --output    reports/profile.json  
```

### Output fields

```json  
{  
  "series_name": "sensor_A",  
  "n_samples": 720,  
  "window_start": "2024-01-01T00:00:00",  
  "window_end":   "2024-01-30T23:00:00",  
  "mean": 100.12,  
  "std":  10.03,  
  "skewness": 0.04,  
  "kurtosis": -0.12,  
  "adf_is_stationary": true,  
  "adf_p_value": 0.0001,  
  "kpss_is_stationary": true,  
  "kpss_p_value": 0.10,  
  "trend_strength": 0.08,  
  "seasonality_strength": 0.61,  
  "autocorrelation_lag1": 0.72,  
  "autocorrelation_lag24": 0.89,  
  "entropy": 3.42,  
  "snr": 18.7  
}  
```

---

## `detect-drift`

Compare a current window against a reference window using all
configured drift detectors.

```bash  
ts-monitor detect-drift CURRENT_FILE REFERENCE_FILE [OPTIONS]  
```

| Option | Type | Default | Description |
|---|---|---|---|
| `--value-col` | str | `value` | Value column |
| `--ts-col` | str | `timestamp` | Timestamp column |
| `--name` | str | filename stem | Series name |
| `--config` | path | built-in defaults | YAML config path |
| `--output` | path | none | Save JSON results |
| `--no-print` | flag | false | Suppress table output |

### Example

```bash  
ts-monitor detect-drift \
  data/sample_drifted.csv \
  data/sample_reference.csv \
  --value-col value \
  --output    reports/drift.json  
```

### Output fields (list of detector results)

```json  
[
  {
    "detector_name": "PSIDetector",
    "drift_detected": true,
    "statistic": 0.847,
    "p_value": null,
    "severity": 0.92,
    "reference_window_size": 720,
    "current_window_size": 720,
    "computed_at": "2024-01-15T10:23:45",
    "details": {
      "interpretation": "PSI > 0.20 — significant distribution shift",
      "psi_per_bin": [0.12, 0.08, 0.19, 0.24, 0.11, 0.07, 0.06, 0.05, 0.03, 0.02]
    }
  },
  {
    "detector_name": "KSTestDetector",
    "drift_detected": true,
    "statistic": 0.71,
    "p_value": 0.00001,
    "severity": 0.88,
    "reference_window_size": 720,
    "current_window_size": 720,
    "computed_at": "2024-01-15T10:23:45",
    "details": {
      "interpretation": "KS statistic > 0.10 and p-value < 0.05"
    }
  }
]
```