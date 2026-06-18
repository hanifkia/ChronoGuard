# Getting Started

## Requirements

- Python **3.10** or newer
- pip

## Installation

### From PyPI

```bash  
pip install ts-monitor  
```

### From Source

```bash  
git clone https://github.com/ts-monitor/ts-monitor.git  
cd ts-monitor  
pip install -e ".[dev]"  
```

---

## First Run in 60 Seconds

### Step 1 — Generate sample data

```bash  
python scripts/generate_sample_data.py  
```

This writes several CSV files to `data/`:

| File | Contents |
|---|---|
| `sample.csv` | Clean stationary series |
| `sample_reference.csv` | Reference window |
| `sample_current.csv` | Current window (no drift) |
| `sample_drifted.csv` | Current window (+60 mean shift) |
| `sample_missing.csv` | 10% missing values |
| `sample_outliers.csv` | 20 injected outliers |
| `sample_forecast_good.csv` | Actual + accurate forecast |
| `sample_forecast_bad.csv` | Actual + degraded forecast |

### Step 2 — Run the full monitoring pipeline

```bash  
ts-monitor run \
  --data      data/sample.csv \
  --reference data/sample_reference.csv \
  --value-col value \
  --ts-col    timestamp \
  --name      sensor_A \
  --output    reports/result.json  
```

Example output:

```  
╔══════════════════════════════════════════════╗  
║       ts-monitor  |  sensor_A                ║  
╚══════════════════════════════════════════════╝  

Data Quality  
  Missing rate    :  0.00%       ✅ OK  
  Outlier rate    :  1.20%       ✅ OK  
  Frequency gaps  :  0            ✅ OK  

Drift Detection  
  PSI             :  0.031        ✅ No drift  
  JS Divergence   :  0.008        ✅ No drift  
  Wasserstein     :  0.041        ✅ No drift  
  KS Test         :  p=0.412      ✅ No drift  

Reliability Score  
  Data Quality    :  96.4 / 100  
  Drift Risk      :   4.2 / 100  
  Overall         :  89.3 / 100  🟢 GREEN  
```

### Step 3 — Generate an HTML report

```bash  
ts-monitor report reports/result.json --output-dir reports/  
```

Opens `reports/sensor_A_report.html` in your browser.

### Step 4 — Launch the dashboard

```bash  
streamlit run dashboard/app.py  
```

Go to [http://localhost:8501](http://localhost:8501) and upload
`reports/result.json`.

---

## Python API Quick Start

```python  
import pandas as pd  
from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata  
from ts_monitor.application.services.orchestrator import MonitoringOrchestrator  
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig  

df     = pd.read_csv("data/sample.csv",     parse_dates=["timestamp"])  
df_ref = pd.read_csv("data/sample_reference.csv", parse_dates=["timestamp"])  

current   = TimeSeries.from_dataframe(df,     "value", "timestamp", name="sensor_A")  
reference = TimeSeries.from_dataframe(df_ref, "value", "timestamp", name="sensor_A")  

config       = MonitoringConfig.from_yaml("configs/default.yaml")  
orchestrator = MonitoringOrchestrator.build(config)  

result = orchestrator.run(current=current, reference=reference)  

print(f"Score : {result.reliability_scores.overall_reliability_score:.1f}/100")  
print(f"Band  : {result.reliability_scores.reliability_band}")  
print(f"Alerts: {len(result.alerts)}")  
```