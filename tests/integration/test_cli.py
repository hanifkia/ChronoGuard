"""
Integration tests for CLI commands using Typer's test client.
Runs actual CLI logic against synthetic CSV files.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from typer.testing import CliRunner

from ts_monitor.presentation.cli.main import app

runner = CliRunner()


@pytest.fixture
def sample_csv(tmp_path) -> Path:
    """Write a simple time series CSV to a temp file."""
    rng = np.random.default_rng(42)
    n = 200
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=n, freq="1H"),
            "value": rng.normal(100, 10, n),
        }
    )
    path = tmp_path / "sample.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def reference_csv(tmp_path) -> Path:
    rng = np.random.default_rng(0)
    n = 200
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2023-01-01", periods=n, freq="1H"),
            "value": rng.normal(100, 10, n),
        }
    )
    path = tmp_path / "reference.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def drifted_csv(tmp_path) -> Path:
    rng = np.random.default_rng(1)
    n = 200
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-06-01", periods=n, freq="1H"),
            "value": rng.normal(200, 10, n),  # Mean shifted by +100
        }
    )
    path = tmp_path / "drifted.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def forecast_csv(tmp_path, sample_csv) -> tuple[Path, Path]:
    """Actual + forecast CSVs for forecast health tests."""
    rng = np.random.default_rng(5)
    n = 200
    actual = np.abs(rng.normal(100, 10, n)) + 1.0
    forecast = np.abs(actual + rng.normal(0, 5, n))

    actual_df = pd.DataFrame({"actual": actual})
    forecast_df = pd.DataFrame({"forecast": forecast})

    act_path = tmp_path / "actual.csv"
    fcst_path = tmp_path / "forecast.csv"
    actual_df.to_csv(act_path, index=False)
    forecast_df.to_csv(fcst_path, index=False)
    return act_path, fcst_path


# ── profile command ───────────────────────────────────────────────────────────


class TestProfileCommand:

    def test_profile_exits_zero(self, sample_csv):
        result = runner.invoke(
            app,
            [
                "profile",
                str(sample_csv),
                "--value-col",
                "value",
                "--ts-col",
                "timestamp",
                "--name",
                "test_series",
            ],
        )
        assert result.exit_code == 0, result.output

    def test_profile_output_shows_metrics(self, sample_csv):
        result = runner.invoke(
            app,
            [
                "profile",
                str(sample_csv),
                "--value-col",
                "value",
            ],
        )
        assert "Mean" in result.output or "Metric" in result.output

    def test_profile_saves_json(self, sample_csv, tmp_path):
        output_path = tmp_path / "profile.json"
        result = runner.invoke(
            app,
            [
                "profile",
                str(sample_csv),
                "--value-col",
                "value",
                "--output",
                str(output_path),
            ],
        )
        assert result.exit_code == 0
        assert output_path.exists()
        with open(output_path) as f:
            data = json.load(f)
        assert "mean" in data
        assert "n_samples" in data

    def test_profile_nonexistent_file(self, tmp_path):
        result = runner.invoke(
            app,
            [
                "profile",
                str(tmp_path / "nonexistent.csv"),
            ],
        )
        assert result.exit_code != 0


# ── detect-drift command ──────────────────────────────────────────────────────


class TestDetectDriftCommand:

    def test_detect_drift_exits_zero(self, sample_csv, reference_csv):
        result = runner.invoke(
            app,
            [
                "detect-drift",
                str(sample_csv),
                str(reference_csv),
                "--value-col",
                "value",
                "--name",
                "sensor_A",
            ],
        )
        assert result.exit_code == 0, result.output

    def test_detect_drift_shows_table(self, sample_csv, reference_csv):
        result = runner.invoke(
            app,
            [
                "detect-drift",
                str(sample_csv),
                str(reference_csv),
                "--value-col",
                "value",
            ],
        )
        assert "Detector" in result.output or "Drift" in result.output

    def test_detects_real_drift(self, reference_csv, drifted_csv):
        result = runner.invoke(
            app,
            [
                "detect-drift",
                str(drifted_csv),
                str(reference_csv),
                "--value-col",
                "value",
            ],
        )
        assert result.exit_code == 0
        assert "YES" in result.output

    def test_saves_json_output(self, sample_csv, reference_csv, tmp_path):
        output_path = tmp_path / "drift.json"
        result = runner.invoke(
            app,
            [
                "detect-drift",
                str(sample_csv),
                str(reference_csv),
                "--value-col",
                "value",
                "--output",
                str(output_path),
            ],
        )
        assert result.exit_code == 0
        assert output_path.exists()
        with open(output_path) as f:
            data = json.load(f)
        assert isinstance(data, list)
        assert len(data) > 0
        assert "detector_name" in data[0]


# ── forecast-health command ───────────────────────────────────────────────────


class TestForecastHealthCommand:

    def test_forecast_health_exits_zero(self, forecast_csv):
        act_path, fcst_path = forecast_csv
        result = runner.invoke(
            app,
            [
                "forecast-health",
                str(act_path),
                str(fcst_path),
                "--actual-col",
                "actual",
                "--forecast-col",
                "forecast",
            ],
        )
        assert result.exit_code == 0, result.output

    def test_forecast_health_shows_metrics(self, forecast_csv):
        act_path, fcst_path = forecast_csv
        result = runner.invoke(
            app,
            [
                "forecast-health",
                str(act_path),
                str(fcst_path),
                "--actual-col",
                "actual",
                "--forecast-col",
                "forecast",
            ],
        )
        assert "SMAPE" in result.output or "MAE" in result.output

    def test_saves_json_output(self, forecast_csv, tmp_path):
        act_path, fcst_path = forecast_csv
        output_path = tmp_path / "fh.json"
        result = runner.invoke(
            app,
            [
                "forecast-health",
                str(act_path),
                str(fcst_path),
                "--actual-col",
                "actual",
                "--forecast-col",
                "forecast",
                "--output",
                str(output_path),
            ],
        )
        assert result.exit_code == 0
        assert output_path.exists()
        with open(output_path) as f:
            data = json.load(f)
        assert "health_score" in data


# ── run command ───────────────────────────────────────────────────────────────


class TestRunCommand:

    def test_run_exits_zero(self, sample_csv, tmp_path):
        output_path = tmp_path / "result.json"
        result = runner.invoke(
            app,
            [
                "run",
                "--data",
                str(sample_csv),
                "--value-col",
                "value",
                "--ts-col",
                "timestamp",
                "--name",
                "integration_test",
                "--output",
                str(output_path),
            ],
        )
        assert result.exit_code == 0, result.output

    def test_run_creates_output_file(self, sample_csv, tmp_path):
        output_path = tmp_path / "result.json"
        runner.invoke(
            app,
            [
                "run",
                "--data",
                str(sample_csv),
                "--value-col",
                "value",
                "--output",
                str(output_path),
            ],
        )
        assert output_path.exists()

    def test_run_output_has_required_keys(self, sample_csv, tmp_path):
        output_path = tmp_path / "result.json"
        runner.invoke(
            app,
            [
                "run",
                "--data",
                str(sample_csv),
                "--value-col",
                "value",
                "--output",
                str(output_path),
            ],
        )
        with open(output_path) as f:
            data = json.load(f)

        required = [
            "series_name",
            "quality_report",
            "profile",
            "drift_results",
            "reliability_scores",
            "alerts",
        ]
        for key in required:
            assert key in data, f"Missing key in output: {key}"

    def test_run_with_reference(self, sample_csv, reference_csv, tmp_path):
        output_path = tmp_path / "result_with_ref.json"
        result = runner.invoke(
            app,
            [
                "run",
                "--data",
                str(sample_csv),
                "--reference",
                str(reference_csv),
                "--value-col",
                "value",
                "--output",
                str(output_path),
            ],
        )
        assert result.exit_code == 0
        with open(output_path) as f:
            data = json.load(f)
        assert len(data["drift_results"]) > 0

    def test_run_shows_reliability_band(self, sample_csv, tmp_path):
        result = runner.invoke(
            app,
            [
                "run",
                "--data",
                str(sample_csv),
                "--value-col",
                "value",
                "--output",
                str(tmp_path / "r.json"),
            ],
        )
        assert any(
            band in result.output for band in ["GREEN", "YELLOW", "ORANGE", "RED"]
        )
