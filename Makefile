.PHONY: install lint format type run data example docker

PYTHON := python3
PIP := $(PYTHON) -m pip
VENV := .venv
VENV_ACTIVATE := source $(VENV)/bin/activate

venv:
	$(PYTHON) -m venv $(VENV)
	@echo "Run: source .venv/bin/activate"

install: venv
	$(VENV)/bin/pip install --upgrade pip setuptools wheel
	$(VENV)/bin/pip install -e ".[dev]"
	$(VENV)/bin/pre-commit install

lint:
	$(VENV)/bin/ruff check src examples

format:
	$(VENV)/bin/black src examples
	$(VENV)/bin/ruff check --fix src examples

type:
	$(VENV)/bin/mypy src

run:
	$(VENV)/bin/tsmonitor-api

data:
	$(VENV)/bin/python examples/generate_data.py

example:
	$(VENV)/bin/python examples/quickstart.py

docker:
	docker compose -f docker/docker-compose.yml up --build