# Architecture

ts-monitor is structured around **Clean Architecture** principles:
domain entities have zero framework dependencies, and all I/O lives
at the outermost layer.

```  
┌──────────────────────────────────────────────────────────────┐  
│                    Presentation Layer                         │  
│           CLI (Typer)  ·  Dashboard (Streamlit)               │  
│                  HTML Reporter (Jinja2)                        │  
├──────────────────────────────────────────────────────────────┤  
│                    Application Layer                          │  
│       MonitoringOrchestrator  ·  ScoringService               │  
├──────────────────────────────────────────────────────────────┤  
│                   Infrastructure Layer                        │  
│  Quality Detectors · Drift Detectors · Forecast · Profiler    │  
│               Config Loader (Pydantic + YAML)                 │  
├──────────────────────────────────────────────────────────────┤  
│                      Domain Layer                             │  
│   TimeSeries · DriftResult · Alert · QualityReport           │  
│   ReliabilityScores  ·  Abstract Detector Interfaces          │  
└──────────────────────────────────────────────────────────────┘  
```

---

## Domain Layer

**No imports from any other layer.**

| Entity | Purpose |
|---|---|
| `TimeSeries` | Wraps a `pd.Series` with a `DatetimeIndex` + metadata |
| `TimeSeriesMetadata` | Name, source, expected frequency, tags |
| `DriftResult` | Outcome of one statistical drift detector run |
| `ConceptDriftResult` | Outcome of one online concept drift detector |
| `QualityReport` | Aggregate of missing / outlier / frequency sub-reports |
| `Alert` | Typed alert with level, category, message, context |
| `ReliabilityScores` | Composite scores + reliability band |
| `ForecastMetrics` | MAE, RMSE, MAPE, SMAPE, WAPE for one window |
| `ForecastHealth` | Health score + degradation flag vs. baseline |

Abstract interfaces (`IQualityDetector`, `IDriftDetector`, `IConceptDriftDetector`)
define the contracts that all infrastructure detectors must satisfy.

---

## Application Layer

| Component | Responsibility |
|---|---|
| `MonitoringOrchestrator` | Coordinates all detectors, collects results, triggers scoring and alerting |
| `ScoringService` | Computes composite reliability score from raw detector outputs |

The orchestrator is built via `MonitoringOrchestrator.build(config)` which
injects all configured detectors — making it easy to add or remove detectors
without changing orchestration logic.

---

## Infrastructure Layer

### Quality Detectors

| Detector | Algorithm |
|---|---|
| `MissingDataDetector` | NaN counting + run-length encoding for consecutive blocks |
| `IQROutlierDetector` | Tukey fences: `[Q1 − k·IQR, Q3 + k·IQR]` |
| `ZScoreOutlierDetector` | `|x − μ| / σ > threshold` |
| `IsolationForestDetector` | sklearn `IsolationForest` |
| `FrequencyValidator` | Compare observed intervals to expected frequency |
| `DuplicateDetector` | `pd.Index.duplicated()` |

### Statistical Drift Detectors

| Detector | Algorithm |
|---|---|
| `PSIDetector` | `Σ (ref_i − cur_i) · ln(ref_i / cur_i)` over equal-frequency bins |
| `JSDivergenceDetector` | `JSD(P ∥ Q) = ½·KL(P∥M) + ½·KL(Q∥M)` |
| `WassersteinDetector` | `scipy.stats.wasserstein_distance`, normalised by reference IQR |
| `KSTestDetector` | `scipy.stats.ks_2samp` |

### Concept Drift Detectors

| Detector | Algorithm |
|---|---|
| `ADWINDetector` | Adaptive Windowing — detects change in mean via sliding window variance test |
| `PageHinkleyDetector` | Cumulative sum of deviations from running mean |
| `DDMDetector` | Monitors `p̂ ± k·σ̂` on a binary error stream |

### Forecast

| Component | Responsibility |
|---|---|
| `ForecastErrorCalculator` | Computes MAE, RMSE, MAPE, SMAPE, WAPE; handles NaN pairs and zero actuals |
| `ForecastHealthAssessor` | Compares current vs. baseline metrics; computes health score 0–100 |

---

## Data Flow

```  
CSV / DataFrame  
      │  
      ▼  
TimeSeries.from_dataframe()  
      │  
      ▼  
MonitoringOrchestrator.run()  
      │  
      ├─► StatisticalProfiler          ──► StatisticalProfile  
      │  
      ├─► Quality Detectors (×4–6)     ──► QualityReport  
      │  
      ├─► Drift Detectors (×4)         ──► List[DriftResult]  
      │  
      ├─► Concept Drift Detectors (×3) ──► List[ConceptDriftResult]  
      │  
      ├─► ForecastErrorCalculator      ──► ForecastHealth  (optional)  
      │  
      └─► ScoringService               ──► ReliabilityScores  
                                               │  
                                               ▼  
                                         MonitoringResult  
                                               │  
                              ┌────────────────┼────────────────┐  
                              ▼                ▼                ▼  
                          JSON file      HTML Report       Dashboard  
```