# ──────────────────────────────────────────────────────────────────────────────
# ts-monitor Makefile
# ──────────────────────────────────────────────────────────────────────────────

.DEFAULT_GOAL := help
PYTHON        := python
SRC_DIR       := src/ts_monitor
TEST_DIR      := tests
REPORTS_DIR   := reports
COVERAGE_DIR  := htmlcov

# ── Colours ───────────────────────────────────────────────────────────────────
BOLD  := \033[1m
RESET := \033[0m
GREEN := \033[32m
CYAN  := \033[36m

# ── Help ──────────────────────────────────────────────────────────────────────
.PHONY: help
help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  $(CYAN)%-28s$(RESET) %s\n", $$1, $$2}'
	@echo ""

# ── Environment ───────────────────────────────────────────────────────────────
.PHONY: install
install:  ## Install package + dev dependencies
	pip install -e ".[dev]"

.PHONY: install-docs
install-docs:  ## Install documentation dependencies
	pip install -e ".[docs]"

.PHONY: pre-commit-install
pre-commit-install:  ## Install pre-commit hooks
	pre-commit install

# ── Code Quality ──────────────────────────────────────────────────────────────
.PHONY: lint
lint:  ## Run ruff linter
	ruff check $(SRC_DIR) $(TEST_DIR)

.PHONY: lint-fix
lint-fix:  ## Run ruff linter with auto-fix
	ruff check --fix $(SRC_DIR) $(TEST_DIR)

.PHONY: format
format:  ## Format code with black
	black $(SRC_DIR) $(TEST_DIR)

.PHONY: format-check
format-check:  ## Check formatting without modifying files
	black --check $(SRC_DIR) $(TEST_DIR)

.PHONY: typecheck
typecheck:  ## Run mypy type checking
	mypy $(SRC_DIR)

.PHONY: check
check: lint format-check typecheck  ## Run all static checks (lint + format + types)

# ── Tests ─────────────────────────────────────────────────────────────────────
.PHONY: test
test:  ## Run all tests
	pytest $(TEST_DIR) -v

.PHONY: test-unit
test-unit:  ## Run unit tests only
	pytest $(TEST_DIR)/unit -v -m "not slow"

.PHONY: test-integration
test-integration:  ## Run integration tests only
	pytest $(TEST_DIR)/integration -v

.PHONY: test-fast
test-fast:  ## Run fast tests in parallel (excludes slow)
	pytest $(TEST_DIR) -v -m "not slow" -n auto

.PHONY: test-cov
test-cov:  ## Run tests with coverage report
	pytest $(TEST_DIR) \
		--cov=$(SRC_DIR) \
		--cov-report=term-missing \
		--cov-report=html:$(COVERAGE_DIR) \
		--cov-fail-under=80 \
		-v

.PHONY: test-cov-open
test-cov-open: test-cov  ## Run coverage and open HTML report
	open $(COVERAGE_DIR)/index.html || xdg-open $(COVERAGE_DIR)/index.html

.PHONY: bench
bench:  ## Run performance benchmarks
	pytest $(TEST_DIR) -v --benchmark-only

# ── CLI Smoke Tests ───────────────────────────────────────────────────────────
.PHONY: smoke-test
smoke-test: _gen-sample-data  ## Run CLI smoke tests against generated sample data
	@echo "$(BOLD)Running CLI smoke tests...$(RESET)"
	ts-monitor profile data/sample.csv \
		--value-col value --ts-col timestamp --name smoke_test
	ts-monitor detect-drift data/sample_current.csv data/sample_reference.csv \
		--value-col value --name smoke_test
	ts-monitor run \
		--data data/sample.csv \
		--value-col value \
		--ts-col timestamp \
		--name smoke_test \
		--output reports/smoke_result.json
	@echo "$(GREEN)✓ Smoke tests passed$(RESET)"

.PHONY: _gen-sample-data
_gen-sample-data:  ## Generate sample CSVs for smoke tests (internal)
	@mkdir -p data
	$(PYTHON) scripts/generate_sample_data.py

# ── Dashboard ─────────────────────────────────────────────────────────────────
.PHONY: dashboard
dashboard:  ## Launch Streamlit monitoring dashboard
	streamlit run dashboard/app.py \
		--server.port 8501 \
		--server.headless false

.PHONY: dashboard-prod
dashboard-prod:  ## Launch dashboard in headless/production mode
	streamlit run dashboard/app.py \
		--server.port 8501 \
		--server.headless true \
		--server.enableCORS false

# ── Documentation ─────────────────────────────────────────────────────────────
.PHONY: docs
docs:  ## Build MkDocs documentation
	mkdocs build

.PHONY: docs-serve
docs-serve:  ## Serve documentation locally
	mkdocs serve --dev-addr 0.0.0.0:8000

# ── Cleaning ──────────────────────────────────────────────────────────────────
.PHONY: clean
clean:  ## Remove build artifacts and caches
	find . -type d -name "__pycache__"   -exec rm -rf {} + 2>/dev/null; true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null; true
	find . -type d -name ".mypy_cache"   -exec rm -rf {} + 2>/dev/null; true
	find . -type d -name ".ruff_cache"   -exec rm -rf {} + 2>/dev/null; true
	find . -type f -name "*.pyc"         -delete
	find . -type f -name "*.pyo"         -delete
	rm -rf dist/ build/ *.egg-info $(COVERAGE_DIR) site/
	@echo "$(GREEN)✓ Cleaned$(RESET)"

.PHONY: clean-reports
clean-reports:  ## Remove generated reports
	rm -rf $(REPORTS_DIR)/*.html $(REPORTS_DIR)/*.json
	@echo "$(GREEN)✓ Reports cleaned$(RESET)"

# ── Build & Publish ───────────────────────────────────────────────────────────
.PHONY: build
build: clean  ## Build source + wheel distributions
	$(PYTHON) -m build

.PHONY: publish-test
publish-test: build  ## Publish to TestPyPI
	twine upload --repository testpypi dist/*

.PHONY: publish
publish: build  ## Publish to PyPI (requires credentials)
	twine upload dist/*

# ── CI Pipeline ───────────────────────────────────────────────────────────────
.PHONY: ci
ci: check test-cov  ## Full CI pipeline (checks + tests + coverage)
	@echo "$(GREEN)$(BOLD)✓ CI pipeline passed$(RESET)"