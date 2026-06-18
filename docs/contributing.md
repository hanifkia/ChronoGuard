# Contributing

Contributions are welcome. Please follow these guidelines.

---

## Development Setup

```bash  
git clone https://github.com/ts-monitor/ts-monitor.git  
cd ts-monitor  
pip install -e ".[dev]"  
pre-commit install  
```

---

## Project Layout

```  
src/ts_monitor/       Source code (importable package)  
tests/unit/           Isolated unit tests (no I/O)  
tests/integration/    End-to-end pipeline tests  
configs/              YAML configuration files  
dashboard/            Streamlit app  
docs/                 MkDocs documentation  
scripts/              Utility scripts  
```

---

## Code Standards

### Style

- **Formatter**: `black` (line length 100)
- **Linter**: `ruff`
- **Type checker**: `mypy --strict`
- All public functions and classes must have docstrings
- Type annotations required on all function signatures

Run all checks:

```bash  
make check  
```

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```  
feat: add ChiSquare drift detector  
fix: handle zero-variance series in ZScoreOutlierDetector  
docs: add forecast health usage examples  
test: add property-based tests for ScoringService  
refactor: extract window splitting logic from ADWINDetector  
```

---

## Adding a New Detector

### 1 — Create the implementation

```python  
# src/ts_monitor/infrastructure/detectors/drift/chisquare_detector.py  

from ts_monitor.domain.interfaces.drift_detector import IDriftDetector  
from ts_monitor.domain.entities.drift_result import DriftResult  


class ChiSquareDetector(IDriftDetector):  
    """Chi-Square goodness-of-fit drift detector."""  

    def __init__(self, threshold: float = 0.05, n_bins: int = 10) -> None:  
        self._threshold = threshold  
        self._n_bins    = n_bins  

    @property  
    def name(self) -> str:  
        return "ChiSquareDetector"  

    def detect(  
        self,  
        reference_values: np.ndarray,  
        current_values:   np.ndarray,  
        series_name:      str,  
    ) -> DriftResult:  
        # ... implementation  
        pass  
```

### 2 — Register in the orchestrator

```python  
# src/ts_monitor/application/services/orchestrator.py  

from ts_monitor.infrastructure.detectors.drift.chisquare_detector import (  
    ChiSquareDetector,  
)  

# Inside MonitoringOrchestrator.build():  
if config.drift.chisquare.enabled:  
    drift_detectors.append(  
        ChiSquareDetector(threshold=config.drift.chisquare.threshold)  
    )  
```

### 3 — Add config support

```yaml  
# configs/default.yaml  
drift:  
  chisquare:  
    enabled: true  
    threshold: 0.05  
    n_bins: 10  
```

### 4 — Write tests

```python  
# tests/unit/test_drift_detectors.py  

class TestChiSquareDetector:  

    def test_detects_drift(self, reference, current_drifted):  
        detector = ChiSquareDetector(threshold=0.05)  
        result   = detector.detect(reference, current_drifted, "test")  
        assert result.drift_detected  

    def test_no_drift_stable(self, reference, current_stable):  
        detector = ChiSquareDetector(threshold=0.05)  
        result   = detector.detect(reference, current_stable, "test")  
        assert not result.drift_detected  
```

---

## Running Tests

```bash  
# Fast unit tests  
make test-unit  

# All tests + coverage  
make test-cov  

# Against a specific file  
pytest tests/unit/test_drift_detectors.py -v  
```

---

## Pull Request Checklist

Before submitting a PR:

- [ ] `make check` passes (lint + format + types)
- [ ] `make test-cov` passes with ≥ 80% coverage
- [ ] New public classes/functions have docstrings
- [ ] New detector is registered in orchestrator + config
- [ ] `CHANGELOG.md` updated under `[Unreleased]`
- [ ] Documentation updated if adding a new feature

---

## mkdocs.yml

```yaml  
site_name: ts-monitor  
site_description: Time Series Quality, Drift & Forecast Monitoring Toolkit  
site_url: https://ts-monitor.readthedocs.io  
repo_url: https://github.com/ts-monitor/ts-monitor  

theme:  
  name: material  
  palette:  
    - scheme: default  
      primary: indigo  
      accent: blue  
      toggle:  
        icon: material/brightness-7  
        name: Switch to dark mode  
    - scheme: slate  
      primary: indigo  
      accent: blue  
      toggle:  
        icon: material/brightness-4  
        name: Switch to light mode  
  features:  
    - navigation.tabs  
    - navigation.sections  
    - navigation.expand  
    - search.highlight  
    - content.code.annotate  
    - content.code.copy  

nav:  
  - Home: index.md  
  - Getting Started: getting_started.md  
  - Architecture: architecture.md  
  - Configuration: configuration.md  
  - CLI Reference: cli_reference.md  
  - Python API: api_reference.md  
  - Detectors: detectors.md  
  - Dashboard: dashboard.md  
  - Reliability Scoring: scoring.md  
  - Alerting: alerting.md  
  - Contributing: contributing.md  
  - Changelog: changelog.md  

plugins:  
  - search  
  - mkdocstrings:  
      handlers:  
        python:  
          options:  
            show_source: true  
            show_root_heading: true  
            docstring_style: google  

markdown_extensions:  
  - admonition  
  - pymdownx.highlight:  
      anchor_linenums: true  
  - pymdownx.inlinehilite  
  - pymdownx.snippets  
  - pymdownx.superfences  
  - pymdownx.tabbed:  
      alternate_style: true  
  - tables  
  - toc:  
      permalink: true  

extra:  
  social:  
    - icon: fontawesome/brands/github  
      link: https://github.com/ts-monitor/ts-monitor  
```  

---  

## Versioning  

ts-monitor follows [Semantic Versioning](https://semver.org/):  

| Change type | Version bump |  
|---|---|  
| Bug fix, doc update, internal refactor | `PATCH` — `1.0.x` |  
| New detector, new CLI flag, new config key | `MINOR` — `1.x.0` |  
| Breaking API change, major architecture shift | `MAJOR` — `x.0.0` |  

---  

## Release Process  

```bash
# 1. Update version in pyproject.toml
#    Update CHANGELOG.md — move [Unreleased] → [x.y.z] — <date>

# 2. Run full CI pipeline locally
make ci

# 3. Tag and push
git tag v1.1.0
git push origin v1.1.0

# 4. GitHub Actions will automatically:
#    - Run lint + test matrix + coverage
#    - Build sdist + wheel
#    - Publish to PyPI
```  