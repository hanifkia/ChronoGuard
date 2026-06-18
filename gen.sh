#!/usr/bin/env bash

set -euo pipefail

ROOT="time-series-monitor"

# ---------------------------------------------------------------------------
# Helper: create a file only if it doesn't already exist
# ---------------------------------------------------------------------------
mkfile() {
  mkdir -p "$(dirname "$1")"
  touch "$1"
}

echo "🚀  Generating project structure under ./${ROOT} ..."

# ---------------------------------------------------------------------------
# src/ts_monitor
# ---------------------------------------------------------------------------
# domain
mkfile "$ROOT/src/ts_monitor/__init__.py"
mkfile "$ROOT/src/ts_monitor/domain/__init__.py"

for f in __init__ time_series alert drift_result quality_result forecast_result; do
  mkfile "$ROOT/src/ts_monitor/domain/entities/${f}.py"
done

for f in __init__ severity metric window; do
  mkfile "$ROOT/src/ts_monitor/domain/value_objects/${f}.py"
done

for f in __init__ repositories detectors reporters; do
  mkfile "$ROOT/src/ts_monitor/domain/interfaces/${f}.py"
done

# application
mkfile "$ROOT/src/ts_monitor/application/__init__.py"

for f in __init__ profile_series detect_drift monitor_quality monitor_forecast generate_report; do
  mkfile "$ROOT/src/ts_monitor/application/use_cases/${f}.py"
done

for f in __init__ scoring_service alert_service orchestrator; do
  mkfile "$ROOT/src/ts_monitor/application/services/${f}.py"
done

for f in __init__ monitoring_dto; do
  mkfile "$ROOT/src/ts_monitor/application/dto/${f}.py"
done

# infrastructure – detectors
mkfile "$ROOT/src/ts_monitor/infrastructure/__init__.py"
mkfile "$ROOT/src/ts_monitor/infrastructure/detectors/__init__.py"

for f in __init__ missing_data_detector outlier_detector frequency_validator duplicate_detector; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/detectors/quality/${f}.py"
done

for f in __init__ psi_detector js_divergence_detector wasserstein_detector ks_test_detector concept_drift_detector; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/detectors/drift/${f}.py"
done

for f in __init__ error_calculator; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/detectors/forecast/${f}.py"
done

# infrastructure – rest
for f in __init__ statistical_profiler stationarity_tester; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/profiling/${f}.py"
done

for f in __init__ json_repository sqlite_repository memory_repository; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/repositories/${f}.py"
done

for f in __init__ config_loader; do
  mkfile "$ROOT/src/ts_monitor/infrastructure/config/${f}.py"
done

# presentation
mkfile "$ROOT/src/ts_monitor/presentation/__init__.py"

for f in __init__ main; do
  mkfile "$ROOT/src/ts_monitor/presentation/cli/${f}.py"
done

for f in __init__ html_reporter pdf_reporter; do
  mkfile "$ROOT/src/ts_monitor/presentation/reporting/${f}.py"
done

mkfile "$ROOT/src/ts_monitor/presentation/reporting/templates/report.html.jinja2"

for f in __init__ plotly_charts; do
  mkfile "$ROOT/src/ts_monitor/presentation/visualizations/${f}.py"
done

# monitoring
for f in __init__ pipeline; do
  mkfile "$ROOT/src/ts_monitor/monitoring/${f}.py"
done

# ---------------------------------------------------------------------------
# dashboard
# ---------------------------------------------------------------------------
mkfile "$ROOT/dashboard/app.py"

for page in 01_overview 02_data_quality 03_drift_analysis 04_forecast_performance 05_alert_history 06_reliability_score; do
  mkfile "$ROOT/dashboard/pages/${page}.py"
done

# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------
mkfile "$ROOT/tests/__init__.py"
mkfile "$ROOT/tests/conftest.py"

for f in __init__ test_quality_detectors test_drift_detectors test_forecast_monitor test_scoring_service test_statistical_profiler; do
  mkfile "$ROOT/tests/unit/${f}.py"
done

for f in __init__ test_pipeline test_cli; do
  mkfile "$ROOT/tests/integration/${f}.py"
done

# ---------------------------------------------------------------------------
# configs / examples / notebooks / docs
# ---------------------------------------------------------------------------
for f in default telecom logistics; do
  mkfile "$ROOT/configs/${f}.yaml"
done

for f in telecom_monitoring logistics_monitoring generate_synthetic_data; do
  mkfile "$ROOT/examples/${f}.py"
done

for f in 01_quickstart 02_advanced_drift_analysis; do
  mkfile "$ROOT/notebooks/${f}.ipynb"
done

for f in architecture drift_methods configuration; do
  mkfile "$ROOT/docs/${f}.md"
done

# ---------------------------------------------------------------------------
# reports / CI / root files
# ---------------------------------------------------------------------------
mkfile "$ROOT/reports/.gitkeep"

mkfile "$ROOT/.github/workflows/ci.yml"
mkfile "$ROOT/.github/workflows/docker.yml"

for f in pyproject.toml Dockerfile docker-compose.yml Makefile README.md; do
  mkfile "$ROOT/${f}"
done

# ---------------------------------------------------------------------------
echo ""
echo "✅  Done! Project layout created at ./${ROOT}"
echo ""
tree "$ROOT" 2>/dev/null || find "$ROOT" | sort