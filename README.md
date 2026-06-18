# ⏱ ChronoGuard

## 🕒 Time Series Quality & Drift Monitoring Toolkit

A modular, production-ready Python toolkit that continuously monitors **data quality**,
**distribution & concept drift**, and **forecast degradation** for thousands of
time series in production.

Designed for: **Telecom KPIs · Network anomaly detection · Industrial IoT ·
Predictive maintenance · Demand forecasting · Healthcare monitoring**.

[![CI](https://github.com/you/ts-monitor/actions/workflows/ci.yml/badge.svg)](#)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ Features

| Domain | Capabilities |
|--------|--------------|
| **Data Quality** | missing ratio, consecutive-missing runs, modified-Z outliers, statistical profiling (mean/median/var/std/skew/kurtosis), SNR classification |
| **Drift Detection** | PSI, Jensen–Shannon, Wasserstein, KS-test, mean/variance shift, seasonal-strength drift |
| **Concept Drift** | ADWIN, Page-Hinkley, CUSUM, DDM, EDDM (unified `update()` interface) |
| **Forecast Monitoring** | MAE, RMSE, SMAPE, MAPE, WAPE, rolling degradation alerts |
| **Profiling** | automatic `TimeSeriesProfile` (seasonality / trend / stationarity / SNR) |
| **Alerting** | YAML rules engine with INFO / WARNING / CRITICAL severities |
| **Reporting** | HTML (Jinja2) + JSON reports |
| **API** | FastAPI service with full OpenAPI docs |

---

## 🏛️ Architecture (Clean Architecture)

```  
┌──────────────────────────────────────────────┐  
│                 Interfaces                     │  FastAPI, DI container, schemas  
│  ┌──────────────────────────────────────────┐ │  
│  │              Application                   │ │  use-cases: quality, drift,  
│  │  ┌──────────────────────────────────────┐ │ │  concept_drift, forecast,  
│  │  │              Domain                   │ │ │  profiling, alerting  
│  │  │   entities + Protocol contracts       │ │ │  
│  │  └──────────────────────────────────────┘ │ │  
│  └──────────────────────────────────────────┘ │  
└──────────────────────────────────────────────┘  
            ▲ depends inward (DIP)  
   Infrastructure: config (YAML), data_gen, report (Jinja2)  
```

- **Domain** has zero external dependencies.
- **Application** depends only on Domain abstractions.
- **Infrastructure** & **Interfaces** depend inward — never the reverse.
- SOLID + dependency injection via a lightweight `Container`.

See [`docs/architecture.md`](docs/architecture.md) for details.

---

## 🚀 Installation

```bash  
git clone https://github.com/you/ts-monitor.git  
cd ts-monitor  
make install        # editable install + pre-commit hooks  
```

Requires **Python 3.12+**.

---

## ⚡ Quickstart

```bash  
make data       # generate synthetic datasets into data/  
make example    # run end-to-end demo -> report.html  
```

Programmatic use:

```python  
import pandas as pd  
from tsmonitor.application.profiling import profile_series  
from tsmonitor.application.drift import detect_drift  

series = pd.Series([...])  
profile = profile_series(series, period=24)  
print(profile.seasonality_strength, profile.stationarity, profile.snr)  

drift = detect_drift(reference, current)  
print(drift.drift_score, drift.drifted)  
```

Concept drift (streaming):

```python  
from tsmonitor.application.concept_drift import make_detector  

det = make_detector("page_hinkley")  
for x in stream:  
    if det.update(x):  
        print("⚠️ concept drift detected")  
```

---

## 🌐 API

```bash  
make run        # uvicorn on http://localhost:8000  
```

Open **http://localhost:8000/docs** for interactive OpenAPI docs.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/profile` | Full time-series profile |
| POST | `/quality` | Data-quality report |
| POST | `/drift` | Distribution-drift report |
| POST | `/forecast-monitor` | Forecast metrics + degradation |
| GET  | `/alerts` | Recent active alerts |
| GET  | `/health` | Liveness probe |

Example:

```bash  
curl -X POST http://localhost:8000/drift \
  -H "Content-Type: application/json" \
  -d '{"reference":[1,2,3,4,5],"current":[5,6,7,8,9]}'  
```

---

## ⚙️ Configuration

All thresholds live in `configs/default.yaml`:

```yaml  
quality:  
  missing_threshold: 0.1  
drift:  
  psi_threshold: 0.2  
alerts:  
  rules:  
    drift_score: { warning: 0.2, critical: 0.4 }  
```

---

## 🐳 Docker

```bash  
make docker     # docker compose up --build  
```

---

## 📚 Documentation

- [Architecture](docs/architecture.md)
- [Drift Detection](docs/drift_detection.md)
- [Quality Monitoring](docs/quality_monitoring.md)
- [Deployment](docs/deployment.md)

---

## 🗂️ Project Structure

```  
src/tsmonitor/{domain,application,infrastructure,interfaces}  
templates/report.html.j2  
configs/  examples/  docs/  docker/  .github/  
```

---

## 📄 License

Apache — see [LICENSE](LICENSE).
