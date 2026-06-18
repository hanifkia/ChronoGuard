# Alerting

ts-monitor raises typed alerts at the end of every monitoring cycle.
Each alert carries enough context to diagnose the issue without
reading raw detector output.

---

## Alert Structure

```python  
@dataclass  
class Alert:  
    alert_id:         str           # UUID  
    level:            str           # "INFO" | "WARNING" | "CRITICAL"  
    category:         str           # See categories below  
    title:            str           # Short one-line summary  
    message:          str           # Full human-readable description  
    series_name:      str  
    metric_name:      str | None  
    metric_value:     float | None  
    threshold:        float | None  
    raised_at:        str           # ISO-8601 datetime  
    acknowledged:     bool  
    context:          dict          # Arbitrary extra metadata  
```

---

## Alert Levels

| Level | Meaning | Default Action |
|---|---|---|
| `INFO` | Informational — no immediate concern | Log only |
| `WARNING` | Potential problem — worth investigating | Notify on-call (business hours) |
| `CRITICAL` | Serious problem — requires immediate attention | Page on-call |

---

## Alert Categories

| Category | Raised When |
|---|---|
| `QUALITY_MISSING` | Missing rate exceeds warning or critical threshold |
| `QUALITY_OUTLIER` | Outlier rate exceeds warning or critical threshold |
| `QUALITY_FREQUENCY` | Frequency inconsistency detected |
| `QUALITY_DUPLICATE` | Duplicate rate exceeds threshold |
| `DRIFT` | Any statistical drift detector fires |
| `CONCEPT_DRIFT` | Any concept drift detector fires |
| `FORECAST_ERROR` | SMAPE exceeds alert threshold |
| `FORECAST_DEGRADATION` | Degradation factor exceeds threshold vs. baseline |
| `RELIABILITY` | Overall reliability score drops below ORANGE threshold |

---

## Programmatic Access

```python  
result = orchestrator.run(current=current, reference=reference)  

# Filter by level  
critical = [a for a in result.alerts if a.level == "CRITICAL"]  
warnings = [a for a in result.alerts if a.level == "WARNING"]  

# Filter by category  
drift_alerts = [a for a in result.alerts if a.category == "DRIFT"]  

# Serialise  
for alert in result.alerts:  
    print(alert.to_dict())  
```

---

## Deduplication

When running ts-monitor on a schedule, the same condition may persist
across multiple cycles. The `deduplicate_window_minutes` config option
(default: 60) suppresses repeated alerts for the same
`(series_name, category, metric_name)` combination within the window.

```yaml  
alerting:  
  deduplicate_window_minutes: 60  
```

---

## Future Channels

Channel integrations are planned for a future release.
The configuration schema is already in place:

```yaml  
alerting:  
  enabled: true  
  channels:  
    - slack  
    - pagerduty  
    - email  
```

When implemented, each channel will be a pluggable adapter
implementing the `IAlertChannel` interface.