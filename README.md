# ⏱ ChronoGuard
Production-grade Time Series Quality, Drift, and Forecast Monitoring Toolkit

A production-grade library for monitoring time series data pipelines:
detect missing data, outliers, statistical drift, concept drift,
and forecast degradation — with a full CLI, Streamlit dashboard,
and HTML report generation.

---

## ✨ Features

| Category | Capability |
|---|---|
| **Data Quality** | Missing value analysis, consecutive gap detection, outlier detection (IQR, Z-Score, Isolation Forest), frequency validation, duplicate detection |
| **Statistical Drift** | PSI, Jensen-Shannon divergence, Wasserstein distance, KS test |
| **Concept Drift** | ADWIN, Page-Hinkley, DDM (online, sample-by-sample) |
| **Forecast Health** | MAE, RMSE, MAPE, SMAPE, WAPE; degradation detection vs. baseline |
| **Reliability Score** | Composite 0–100 score with GREEN/YELLOW/ORANGE/RED band |
| **Alerting** | Typed alerts with severity levels, context, and acknowledgement |
| **CLI** | `profile`, `detect-drift`, `forecast-health`, `report`, `run` |
| **Dashboard** | Streamlit multi-page interactive dashboard |
| **Reports** | Self-contained HTML reports with embedded Plotly charts |

---

## 🏗️ Architecture

```  
ts_monitor/  
├── domain/                     # Pure entities — no I/O, no framework  
│   ├── entities/               # TimeSeries, DriftResult, Alert, …  
│   └── interfaces/             # Abstract detector contracts  
├── application/  
│   └── services/               # Orchestrator, ScoringService  
├── infrastructure/  
│   ├── config/                 # YAML config loader (Pydantic)  
│   ├── detectors/  
│   │   ├── quality/            # Missing, Outlier, Frequency, Duplicate  
│   │   ├── drift/              # PSI, JS, Wasserstein, KS, ADWIN, PH, DDM  
│   │   └── forecast/           # ForecastErrorCalculator  
│   └── profiling/              # StatisticalProfiler  
└── presentation/  
    ├── cli/                    # Typer CLI commands  
    └── reporting/              # HTML reporter + Jinja2 templates  
dashboard/                      # Streamlit multi-page app  
tests/  
├── unit/                       # Isolated unit tests  
└── integration/                # End-to-end pipeline tests  
configs/                        # default.yaml, production.yaml, dev.yaml  
scripts/                        # Data generation utilities  
```

---

## 🚀 Quick Start

### Install

```bash  
pip install ts-monitor  
```

### Generate sample data

```bash  
python scripts/generate_sample_data.py  
```

### Run the full monitoring pipeline

```bash  
ts-monitor run \
  --data      data/sample.csv \
  --reference data/sample_reference.csv \
  --value-col value \
  --ts-col    timestamp \
  --name      my_sensor \
  --config    configs/default.yaml \
  --output    reports/result.json  
```

### Profile a series

```bash  
ts-monitor profile data/sample.csv \
  --value-col value \
  --ts-col    timestamp \
  --name      my_sensor  
```

### Detect drift between two windows

```bash  
ts-monitor detect-drift \
  data/sample_current.csv \
  data/sample_reference.csv \
  --value-col value  
```

### Check forecast health

```bash  
ts-monitor forecast-health \
  data/sample_forecast_good.csv \
  data/sample_forecast_good.csv \
  --actual-col   actual \
  --forecast-col forecast  
```

### Generate an HTML report

```bash  
ts-monitor report reports/result.json --output-dir reports/  
```

### Launch the dashboard

```bash  
streamlit run dashboard/app.py  
```
Then open [http://localhost:8501](http://localhost:8501) and upload `reports/result.json`.

---

## 🐍 Python API

```python  
import pandas as pd  
import numpy as np  

from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata  
from ts_monitor.application.services.orchestrator import MonitoringOrchestrator  
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig  

# ── Load your data ────────────────────────────────────────────────────────────  
df = pd.read_csv("data/sample.csv", parse_dates=["timestamp"])  
df_ref = pd.read_csv("data/sample_reference.csv", parse_dates=["timestamp"])  

current = TimeSeries.from_dataframe(  
    df=df,  
    value_column="value",  
    timestamp_column="timestamp",  
    name="sensor_A",  
    expected_frequency="1H",  
)  
reference = TimeSeries.from_dataframe(  
    df=df_ref,  
    value_column="value",  
    timestamp_column="timestamp",  
    name="sensor_A",  
)  

# ── Build and run orchestrator ────────────────────────────────────────────────  
config      = MonitoringConfig.from_yaml("configs/default.yaml")  
orchestrator = MonitoringOrchestrator.build(config)  

result = orchestrator.run(current=current, reference=reference)  

# ── Inspect results ───────────────────────────────────────────────────────────  
print(f"Quality Score:   {result.quality_report.quality_score:.1f}/100")  
print(f"Drift detected:  {any(r.drift_detected for r in result.drift_results)}")  
print(f"Reliability:     {result.reliability_scores.overall_reliability_score:.1f}/100")  
print(f"Band:            {result.reliability_scores.reliability_band}")  
print(f"Alerts raised:   {len(result.alerts)}")  
```

---

## 🧪 Running Tests

```bash  
# All tests  
make test  

# Unit tests only (fast)  
make test-unit  

# Integration tests  
make test-integration  

# With coverage  
make test-cov  

# Full CI pipeline  
make ci  
```

---

## ⚙️ Configuration

| File | Purpose |
|---|---|
| `configs/default.yaml` | Sensible production-ready defaults |
| `configs/production.yaml` | Stricter thresholds for production |
| `configs/dev.yaml` | Permissive thresholds for development/CI |

Key configuration sections:

```yaml  
quality:  
  missing:  
    warning_threshold: 0.05    # 5%  missing → WARNING  
    critical_threshold: 0.15   # 15% missing → CRITICAL  

drift:  
  psi:  
    threshold: 0.20            # PSI > 0.20 → drift detected  

forecast:  
  smape_alert_threshold: 0.15  # SMAPE > 15% → alert  

scoring:  
  weights:  
    quality:  0.35  
    drift:    0.25  
    forecast: 0.40  
```

---

## 📊 Reliability Bands

| Band | Score Range | Meaning |
|---|---|---|
| 🟢 **GREEN** | 80 – 100 | System healthy, no action needed |
| 🟡 **YELLOW** | 60 – 79 | Minor issues, investigate |
| 🟠 **ORANGE** | 40 – 59 | Significant issues, action recommended |
| 🔴 **RED** | 0 – 39 | Critical issues, immediate attention required |

---

## 📄 License

Apache — see [LICENSE](LICENSE).