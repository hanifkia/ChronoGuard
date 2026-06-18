# Architecture

This toolkit follows **Clean Architecture** with four concentric layers.
The dependency rule is strict: **source code dependencies only point inward.**

## Layers

### 1. Domain (`src/tsmonitor/domain`)
Pure business entities and contracts. No third-party framework imports.

- `models.py` — dataclasses: `QualityReport`, `DriftReport`, `ForecastReport`,
  `TimeSeriesProfile`, `Alert`, `MonitoringResult`, enums `Severity`/`QualityLevel`.
- `interfaces.py` — `Protocol` contracts: `ConceptDriftDetector`, `DistributionMetric`.

### 2. Application (`src/tsmonitor/application`)
Use-cases / business logic. Depends only on the Domain.

| Module | Responsibility |
|--------|----------------|
| `quality.py` | missing, outliers, statistical profiling, SNR |
| `drift.py` | PSI, JS, Wasserstein, KS, seasonal drift |
| `concept_drift.py` | ADWIN, Page-Hinkley, CUSUM, DDM, EDDM + factory |
| `forecast.py` | MAE/RMSE/SMAPE/MAPE/WAPE + rolling degradation |
| `profiling.py` | builds `TimeSeriesProfile` |
| `alerting.py` | rule-based `AlertEngine` |

### 3. Infrastructure (`src/tsmonitor/infrastructure`)
Concrete technical implementations.

- `config.py` — YAML + Pydantic settings.
- `data_gen.py` — synthetic dataset generators.
- `report.py` — Jinja2 HTML + JSON rendering.

### 4. Interfaces (`src/tsmonitor/interfaces`)
Entry points to the outside world.

- `api.py` — FastAPI app.
- `schemas.py` — Pydantic request/response models.
- `container.py` — lightweight dependency-injection container.

## SOLID mapping

- **SRP** — each module has one reason to change.
- **OCP** — new drift detectors register in `REGISTRY` without modifying callers.
- **LSP** — all detectors honour the `ConceptDriftDetector` protocol.
- **ISP** — small focused protocols instead of fat interfaces.
- **DIP** — Application depends on Domain abstractions; Infrastructure plugs in.

## Data flow

```  
request → Interfaces (FastAPI)  
        → Container (DI: Config, AlertEngine)  
        → Application use-case  
        → Domain entities returned  
        → Infrastructure (report) → HTML/JSON  
```