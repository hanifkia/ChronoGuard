"""
CLI entry point for ts-monitor.

Commands:
  ts-monitor profile data.csv
  ts-monitor detect-drift current.csv baseline.csv
  ts-monitor forecast-health actual.csv forecast.csv
  ts-monitor report results.json
  ts-monitor run --config configs/default.yaml

Design decision: We use Typer for clean, type-annotated CLI definitions.
Each command is a thin wrapper over the application layer use cases.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

app = typer.Typer(
    name="ts-monitor",
    help="⏱  Time Series Quality & Drift Monitoring Toolkit",
    add_completion=False,
)
console = Console()


def _load_series(
    csv_path: str, value_col: str, ts_col: Optional[str], name: str, freq: Optional[str]
):
    """Helper to load a CSV into a TimeSeries entity."""
    import pandas as pd
    from ts_monitor.domain.entities.time_series import TimeSeries

    df = pd.read_csv(csv_path)
    return TimeSeries.from_dataframe(
        df=df,
        value_column=value_col,
        timestamp_column=ts_col,
        name=name,
        source=csv_path,
        expected_frequency=freq,
    )


@app.command("profile")
def profile_command(
    csv_path: str = typer.Argument(..., help="Path to CSV file"),
    value_col: str = typer.Option(
        "value", "--value-col", "-v", help="Name of value column"
    ),
    ts_col: Optional[str] = typer.Option(
        None, "--ts-col", "-t", help="Name of timestamp column"
    ),
    name: str = typer.Option("series", "--name", "-n", help="Series name"),
    freq: Optional[str] = typer.Option(
        None, "--freq", "-f", help="Expected frequency (e.g. 1H)"
    ),
    seasonal_period: int = typer.Option(
        24, "--seasonal-period", help="Seasonal period"
    ),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Save JSON output to file"
    ),
) -> None:
    """
    Profile a time series: compute statistical fingerprint including
    stationarity tests, trend/seasonality strength, entropy, and autocorrelation.
    """
    from ts_monitor.infrastructure.profiling.statistical_profiler import (
        StatisticalProfiler,
    )

    console.print(Panel(f"[bold cyan]Profiling:[/] {csv_path}", expand=False))

    try:
        series = _load_series(csv_path, value_col, ts_col, name, freq)
        profiler = StatisticalProfiler(seasonal_period=seasonal_period)
        profile = profiler.profile(
            series_name=series.name,
            values=series.values,
            timestamps=series.timestamps,
        )

        # Display results in rich table
        table = Table(title=f"Statistical Profile — {series.name}", box=box.ROUNDED)
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")

        rows = [
            ("Samples", str(profile.n_samples)),
            ("Window", f"{profile.window_start[:10]} → {profile.window_end[:10]}"),
            ("Mean", f"{profile.mean:.4f}"),
            ("Std Dev", f"{profile.std:.4f}"),
            ("Skewness", f"{profile.skewness:.4f}"),
            ("Kurtosis", f"{profile.kurtosis:.4f}"),
            ("ACF Lag-1", f"{profile.autocorrelation_lag1:.4f}"),
            ("ACF Lag-24", f"{profile.autocorrelation_lag24:.4f}"),
            (
                "ADF p-value",
                f"{profile.adf_p_value:.4f}" if profile.adf_p_value else "N/A",
            ),
            ("ADF Stationary", "✅ Yes" if profile.adf_is_stationary else "❌ No"),
            ("KPSS Stationary", "✅ Yes" if profile.kpss_is_stationary else "❌ No"),
            ("Trend Strength", f"{profile.trend_strength:.4f}"),
            ("Seasonality Strength", f"{profile.seasonality_strength:.4f}"),
            ("SNR", f"{profile.snr:.4f}"),
            ("Entropy", f"{profile.entropy:.4f}"),
        ]
        for metric, value in rows:
            table.add_row(metric, value)

        console.print(table)

        if output:
            with open(output, "w") as f:
                json.dump(profile.to_dict(), f, indent=2, default=str)
            console.print(f"[green]✓ Profile saved to {output}[/]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        raise typer.Exit(1)


@app.command("detect-drift")
def detect_drift_command(
    current_csv: str = typer.Argument(..., help="Current window CSV"),
    baseline_csv: str = typer.Argument(..., help="Reference/baseline CSV"),
    value_col: str = typer.Option("value", "--value-col", "-v"),
    ts_col: Optional[str] = typer.Option(None, "--ts-col", "-t"),
    name: str = typer.Option("series", "--name", "-n"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c"),
    output: Optional[str] = typer.Option(None, "--output", "-o"),
) -> None:
    """
    Detect statistical drift between a current and reference time series window.
    Runs PSI, Jensen-Shannon, Wasserstein, and KS tests.
    """
    from ts_monitor.infrastructure.config.config_loader import MonitoringConfig
    from ts_monitor.infrastructure.detectors.drift.psi_detector import PSIDetector
    from ts_monitor.infrastructure.detectors.drift.js_divergence_detector import (
        JSDivergenceDetector,
    )
    from ts_monitor.infrastructure.detectors.drift.wasserstein_detector import (
        WassersteinDetector,
    )
    from ts_monitor.infrastructure.detectors.drift.ks_test_detector import (
        KSTestDetector,
    )

    console.print(Panel("[bold cyan]Drift Detection[/]", expand=False))

    try:
        config = (
            MonitoringConfig.from_yaml(config_path)
            if config_path
            else MonitoringConfig.default()
        )
        current = _load_series(current_csv, value_col, ts_col, name, None)
        reference = _load_series(baseline_csv, value_col, ts_col, name + "_ref", None)

        detectors = [
            PSIDetector(threshold=config.drift.psi_threshold),
            JSDivergenceDetector(threshold=config.drift.js_threshold),
            WassersteinDetector(threshold=config.drift.wasserstein_threshold),
            KSTestDetector(
                statistic_threshold=config.drift.ks_statistic_threshold,
                p_value_threshold=config.drift.ks_p_value_threshold,
            ),
        ]

        table = Table(title=f"Drift Results — {name}", box=box.ROUNDED)
        table.add_column("Detector", style="cyan")
        table.add_column("Statistic", style="yellow")
        table.add_column("p-value", style="yellow")
        table.add_column("Severity", style="yellow")
        table.add_column("Drift?", style="bold")

        results = []
        for detector in detectors:
            result = detector.detect(reference.values, current.values, name)
            results.append(result.to_dict())

            drift_str = "[red]⚠ YES[/]" if result.drift_detected else "[green]✓ NO[/]"
            p_val = f"{result.p_value:.4f}" if result.p_value is not None else "N/A"

            table.add_row(
                result.detector_name,
                f"{result.statistic:.4f}",
                p_val,
                f"{result.severity:.2f}",
                drift_str,
            )

        console.print(table)

        if output:
            with open(output, "w") as f:
                json.dump(results, f, indent=2, default=str)
            console.print(f"[green]✓ Results saved to {output}[/]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        raise typer.Exit(1)


@app.command("forecast-health")
def forecast_health_command(
    actual_csv: str = typer.Argument(..., help="CSV with actual values"),
    forecast_csv: str = typer.Argument(..., help="CSV with forecast values"),
    actual_col: str = typer.Option("actual", "--actual-col"),
    forecast_col: str = typer.Option("forecast", "--forecast-col"),
    ts_col: Optional[str] = typer.Option(None, "--ts-col", "-t"),
    name: str = typer.Option("series", "--name", "-n"),
    smape_threshold: float = typer.Option(0.15, "--smape-threshold"),
    output: Optional[str] = typer.Option(None, "--output", "-o"),
) -> None:
    """
    Evaluate forecast quality: compute MAE, RMSE, MAPE, SMAPE, WAPE
    and detect forecast degradation.
    """
    import pandas as pd
    from ts_monitor.infrastructure.detectors.forecast.error_calculator import (
        ForecastErrorCalculator,
    )

    console.print(Panel("[bold cyan]Forecast Health Check[/]", expand=False))

    try:
        actual_df = pd.read_csv(actual_csv)
        forecast_df = pd.read_csv(forecast_csv)

        import numpy as np

        actuals = actual_df[actual_col].values.astype(float)
        forecasts = forecast_df[forecast_col].values.astype(float)

        calculator = ForecastErrorCalculator(smape_alert_threshold=smape_threshold)
        metrics = calculator.compute_metrics(
            series_name=name,
            actual=actuals,
            forecast=forecasts,
        )
        health = calculator.assess_health(
            current_metrics=metrics,
            baseline_metrics=None,
        )

        table = Table(title=f"Forecast Metrics — {name}", box=box.ROUNDED)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        table.add_column("Status", style="bold")

        thresholds = {"SMAPE": smape_threshold, "MAPE": smape_threshold}

        metric_rows = [
            ("MAE", f"{metrics.mae:.4f}"),
            ("RMSE", f"{metrics.rmse:.4f}"),
            ("MAPE", f"{metrics.mape:.4f}"),
            ("SMAPE", f"{metrics.smape:.4f}"),
            ("WAPE", f"{metrics.wape:.4f}"),
        ]

        for metric_name, value in metric_rows:
            threshold = thresholds.get(metric_name)
            if threshold:
                float_val = float(value)
                status = (
                    "[red]⚠ EXCEEDS THRESHOLD[/]"
                    if float_val > threshold
                    else "[green]✓ OK[/]"
                )
            else:
                status = ""
            table.add_row(metric_name, value, status)

        console.print(table)
        console.print(
            f"\n[bold]Forecast Health Score:[/] "
            f"[{'green' if health.health_score >= 70 else 'red'}]"
            f"{health.health_score:.1f}/100[/]"
        )

        if health.alerts_raised:
            console.print("\n[bold yellow]Alerts:[/]")
            for alert_msg in health.alerts_raised:
                console.print(f"  • {alert_msg}")

        if output:
            with open(output, "w") as f:
                json.dump(health.to_dict(), f, indent=2, default=str)
            console.print(f"\n[green]✓ Results saved to {output}[/]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        raise typer.Exit(1)


@app.command("report")
def report_command(
    results_json: str = typer.Argument(..., help="Path to results JSON file"),
    output_dir: str = typer.Option("./reports", "--output-dir", "-o"),
    format: str = typer.Option("html", "--format", "-f", help="html or pdf"),
) -> None:
    """Generate an HTML or PDF monitoring report from a results JSON file."""
    from ts_monitor.presentation.reporting.html_reporter import HTMLReporter

    console.print(
        Panel(f"[bold cyan]Generating {format.upper()} Report[/]", expand=False)
    )

    try:
        with open(results_json) as f:
            results = json.load(f)

        reporter = HTMLReporter(output_dir=output_dir)
        output_path = reporter.generate(results)
        console.print(f"[green]✓ Report saved to: {output_path}[/]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        raise typer.Exit(1)


@app.command("run")
def run_command(
    config_path: str = typer.Option("configs/default.yaml", "--config", "-c"),
    csv_path: str = typer.Option(..., "--data", "-d", help="Path to time series CSV"),
    reference_csv: Optional[str] = typer.Option(None, "--reference", "-r"),
    actual_col: Optional[str] = typer.Option(None, "--actual-col"),
    forecast_col: Optional[str] = typer.Option(None, "--forecast-col"),
    value_col: str = typer.Option("value", "--value-col", "-v"),
    ts_col: Optional[str] = typer.Option(None, "--ts-col", "-t"),
    name: str = typer.Option("series", "--name", "-n"),
    freq: Optional[str] = typer.Option(None, "--freq", "-f"),
    output: Optional[str] = typer.Option("./reports/result.json", "--output", "-o"),
) -> None:
    """
    Run the full monitoring pipeline on a time series.
    Executes quality checks, drift detection, profiling, and forecast monitoring.
    """
    import pandas as pd
    import numpy as np
    from ts_monitor.infrastructure.config.config_loader import MonitoringConfig
    from ts_monitor.application.services.orchestrator import MonitoringOrchestrator

    console.print(
        Panel(f"[bold cyan]Full Monitoring Pipeline — {name}[/]", expand=False)
    )

    try:
        config = MonitoringConfig.from_yaml(config_path)
        orchestrator = MonitoringOrchestrator.build(config)

        current = _load_series(csv_path, value_col, ts_col, name, freq)
        reference = None
        if reference_csv:
            reference = _load_series(
                reference_csv, value_col, ts_col, name + "_ref", freq
            )

        actuals = forecasts = None
        if actual_col and forecast_col:
            df = pd.read_csv(csv_path)
            actuals = df[actual_col].values.astype(float)
            forecasts = df[forecast_col].values.astype(float)

        result = orchestrator.run(
            current=current,
            reference=reference,
            actuals=actuals,
            forecasts=forecasts,
        )

        # Display summary
        scores = result.reliability_scores
        band_color = {
            "GREEN": "green",
            "YELLOW": "yellow",
            "ORANGE": "dark_orange",
            "RED": "red",
        }
        color = band_color.get(scores.reliability_band, "white")

        summary_table = Table(title="Reliability Summary", box=box.ROUNDED)
        summary_table.add_column("Score", style="cyan")
        summary_table.add_column("Value", style="bold")

        summary_table.add_row("Data Quality", f"{scores.data_quality_score:.1f}/100")
        summary_table.add_row("Drift Risk", f"{scores.drift_risk_score:.1f}/100")
        summary_table.add_row(
            "Forecast Health", f"{scores.forecast_health_score:.1f}/100"
        )
        summary_table.add_row(
            "Overall Reliability",
            f"[{color}]{scores.overall_reliability_score:.1f}/100 [{scores.reliability_band}][/]",
        )
        console.print(summary_table)

        if result.alerts:
            console.print(f"\n[bold yellow]⚠  {len(result.alerts)} alert(s) raised[/]")
            for alert in result.alerts[:5]:
                console.print(f"  • {alert.summary}")
            if len(result.alerts) > 5:
                console.print(f"  ... and {len(result.alerts) - 5} more")

        # Save output
        if output:
            from pathlib import Path

            Path(output).parent.mkdir(parents=True, exist_ok=True)
            output_data = {
                "series_name": result.series_name,
                "quality_report": result.quality_report.to_dict(),
                "profile": result.profile.to_dict(),
                "drift_results": [r.to_dict() for r in result.drift_results],
                "concept_drift_results": [
                    r.to_dict() for r in result.concept_drift_results
                ],
                "forecast_health": (
                    result.forecast_health.to_dict() if result.forecast_health else None
                ),
                "reliability_scores": result.reliability_scores.to_dict(),
                "alerts": [a.to_dict() for a in result.alerts],
            }
            with open(output, "w") as f:
                json.dump(output_data, f, indent=2, default=str)
            console.print(f"\n[green]✓ Full results saved to {output}[/]")

    except Exception as e:
        console.print(f"[red]Error: {e}[/]")
        import traceback

        traceback.print_exc()
        raise typer.Exit(1)


def main():
    app()


if __name__ == "__main__":
    main()
