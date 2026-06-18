# Python API Reference

---

## TimeSeries

```python  
from ts_monitor.domain.entities.time_series import TimeSeries, TimeSeriesMetadata  
```

### `TimeSeries`

```python  
@dataclass  
class TimeSeries:  
    data:     pd.Series             # Values with DatetimeIndex  
    metadata: TimeSeriesMetadata  
```

#### Factory methods

```python  
# From a DataFrame  
ts = TimeSeries.from_dataframe(  
    df=pd.read_csv("data/sample.csv", parse_dates=["timestamp"]),  
    value_column="value",  
    timestamp_column="timestamp",  
    name="sensor_A",  
    source="prod_db",  
    expected_frequency="1H",  
    tags={"env": "production", "region": "us-east-1"},  
)  

# From arrays  
ts = TimeSeries.from_arrays(  
    values=np.array([...]),  
    index=pd.date_range("2024-01-01", periods=100, freq="1H"),  
    name="sensor_A",  
)  
```

#### Properties

```python  
ts.values          # np.ndarray — raw float values  
ts.index           # pd.DatetimeIndex  
ts.name            # str — from metadata  
ts.n_samples       # int  
ts.start           # pd.Timestamp  
ts.end             # pd.Timestamp  
ts.has_missings    # bool  
ts.missing_rate    # float [0, 1]  
```

#### Methods

```python  
ts.drop_na()              # → TimeSeries with NaN rows removed  
ts.slice(start, end)      # → TimeSeries subset by datetime range  
ts.to_dataframe()         # → pd.DataFrame with timestamp + value columns  
ts.to_dict()              # → JSON-serialisable dict  
```

---

## MonitoringOrchestrator

```python  
from ts_monitor.application.services.orchestrator import MonitoringOrchestrator  
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig  
```

### Building

```python  
# From default config  
orchestrator = MonitoringOrchestrator.build(MonitoringConfig.default())  

# From YAML  
config       = MonitoringConfig.from_yaml("configs/production.yaml")  
orchestrator = MonitoringOrchestrator.build(config)  
```

### Running

```python  
result = orchestrator.run(  
    current:   TimeSeries,  
    reference: TimeSeries | None = None,   # Required for drift detection  
    actuals:   np.ndarray | None = None,   # Required for forecast health  
    forecasts: np.ndarray | None = None,   # Required for forecast health  
    baseline_actuals:   np.ndarray | None = None,   # For degradation comparison  
    baseline_forecasts: np.ndarray | None = None,  
)  
```

Returns a `MonitoringResult`.

---

## MonitoringResult

```python  
@dataclass  
class MonitoringResult:  
    series_name:             str  
    monitored_at:            str                       # ISO-8601  
    config_path:             str | None  

    profile:                 StatisticalProfile  
    quality_report:          QualityReport  
    drift_results:           list[DriftResult]  
    concept_drift_results:   list[ConceptDriftResult]  
    forecast_health:         ForecastHealth | None  
    reliability_scores:      ReliabilityScores  
    alerts:                  list[Alert]  

    def to_dict(self) -> dict: ...  
    def to_json(self, path: str | Path) -> None: ...  

    @classmethod  
    def from_json(cls, path: str | Path) -> MonitoringResult: ...  
```

### Example — saving and loading

```python  
# Save  
result.to_json("reports/result.json")  

# Load  
from ts_monitor.domain.entities.monitoring_result import MonitoringResult  
result = MonitoringResult.from_json("reports/result.json")  
```

---

## MonitoringConfig

```python  
from ts_monitor.infrastructure.config.config_loader import MonitoringConfig  
```

```python  
# Load from YAML  
config = MonitoringConfig.from_yaml("configs/default.yaml")  

# Built-in defaults (no file needed)  
config = MonitoringConfig.default()  

# Programmatic construction  
from ts_monitor.infrastructure.config.config_loader import (  
    MonitoringConfig,  
    QualityConfig,  
    DriftConfig,  
    MissingConfig,  
    PSIConfig,  
)  

config = MonitoringConfig(  
    monitoring=MonitoringSection(  
        series_name="sensor_A",  
        expected_frequency="1H",  
        seasonal_period=24,  
    ),  
    quality=QualityConfig(  
        missing=MissingConfig(  
            warning_threshold=0.03,  
            critical_threshold=0.10,  
        ),  
    ),  
    drift=DriftConfig(  
        psi=PSIConfig(threshold=0.15),  
    ),  
)  
```

---

## Individual Detectors

Detectors can be used standalone without the orchestrator:

### Quality

```python  
from ts_monitor.infrastructure.detectors.quality.missing_data_detector import (  
    MissingDataDetector,  
)  

detector = MissingDataDetector()  
result   = detector.detect_value_missingness(ts.data)  

print(result.missing_rate)  
print(result.consecutive_blocks)   # [{"start": ..., "end": ..., "size": ...}]  
```

```python  
from ts_monitor.infrastructure.detectors.quality.outlier_detector import (  
    IQROutlierDetector,  
    ZScoreOutlierDetector,  
    IsolationForestDetector,  
)  

iqr_result  = IQROutlierDetector(k=1.5).detect(ts.data)  
zsc_result  = ZScoreOutlierDetector(threshold=3.0).detect(ts.data)  
isof_result = IsolationForestDetector(contamination=0.05).detect(ts.data)  
```

### Drift

```python  
from ts_monitor.infrastructure.detectors.drift.psi_detector import PSIDetector  
from ts_monitor.infrastructure.detectors.drift.ks_test_detector import KSTestDetector  

ref = reference_ts.values  
cur = current_ts.values  

psi_result = PSIDetector(threshold=0.20).detect(ref, cur, "sensor_A")  
ks_result  = KSTestDetector().detect(ref, cur, "sensor_A")  

print(psi_result.drift_detected)  
print(psi_result.statistic)  
print(psi_result.severity)  
```

### Concept Drift

```python  
from ts_monitor.infrastructure.detectors.drift.concept_drift_detector import (  
    ADWINDetector,  
)  

detector = ADWINDetector(delta=0.002)  

for value in stream_of_values:  
    if detector.update(value):  
        print(f"Drift signal at sample {detector._n_processed}")  

result = detector.get_result("sensor_A")  
print(result.drift_detected)  
print(result.drift_point_index)  
```

### Forecast

```python  
from ts_monitor.infrastructure.detectors.forecast.forecast_error_calculator import (  
    ForecastErrorCalculator,  
)  

calc    = ForecastErrorCalculator()  
metrics = calc.compute_metrics("sensor_A", actuals, forecasts)  

print(metrics.mae)  
print(metrics.smape)  

health = calc.assess_health(  
    current_metrics=metrics,  
    baseline_metrics=baseline_metrics,   # or None  
)  

print(health.health_score)  
print(health.degradation_detected)  
print(health.degradation_factor)  
```

### Profiler

```python  
from ts_monitor.infrastructure.profiling.statistical_profiler import (  
    StatisticalProfiler,  
)  

profiler = StatisticalProfiler(seasonal_period=24)  
profile  = profiler.profile("sensor_A", ts.values, ts.index)  

print(profile.mean)  
print(profile.trend_strength)  
print(profile.seasonality_strength)  
print(profile.adf_is_stationary)  
print(profile.autocorrelation_lag24)  
print(profile.to_dict())  
```

---

## ScoringService

```python  
from ts_monitor.application.services.scoring_service import ScoringService  

service = ScoringService(  
    quality_weight=0.35,  
    drift_weight=0.25,  
    forecast_weight=0.40,  
    band_thresholds={"green": 80, "yellow": 60, "orange": 40},  
)  

scores = service.compute(  
    series_name="sensor_A",  
    missing_rate=0.01,  
    outlier_rate=0.02,  
    frequency_consistent=True,  
    duplicate_rate=0.0,  
    drift_severities=[0.04, 0.02, 0.06, 0.03],  
    forecast_smape=0.07,  
    degradation_factor=1.02,  
)  

print(scores.overall_reliability_score)   # 91.2  
print(scores.reliability_band)            # "GREEN"  
print(scores.to_dict())  
```

---

## HTML Reporter

```python  
from ts_monitor.presentation.reporting.html_reporter import HTMLReporter  

reporter = HTMLReporter()  
path     = reporter.generate(  
    result=result,  
    output_dir=Path("reports/"),  
)  

print(f"Report written to: {path}")  
```

### Customising the template

```python  
reporter = HTMLReporter(  
    template_path=Path("my_templates/custom_report.html.j2")  
)  
```

The template receives a single context variable `result` which is the
full `MonitoringResult.to_dict()` output.