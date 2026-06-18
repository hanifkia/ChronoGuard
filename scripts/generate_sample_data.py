"""
Generate synthetic sample CSV files for smoke tests, demos, and benchmarks.

Usage:
    python scripts/generate_sample_data.py
    python scripts/generate_sample_data.py --output-dir data --n 1000 --seed 42
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def make_stationary(
    rng: np.random.Generator,
    n: int,
    mean: float = 100.0,
    std: float = 10.0,
    freq: str = "1H",
    start: str = "2024-01-01",
) -> pd.DataFrame:
    index = pd.date_range(start, periods=n, freq=freq)
    values = rng.normal(mean, std, n)
    return pd.DataFrame({"timestamp": index, "value": values})


def make_with_missings(
    rng: np.random.Generator,
    n: int,
    missing_rate: float = 0.10,
) -> pd.DataFrame:
    df = make_stationary(rng, n)
    mask = rng.random(n) < missing_rate
    df.loc[mask, "value"] = np.nan
    # Add one large consecutive block
    df.loc[df.index[100:115], "value"] = np.nan
    return df


def make_with_outliers(
    rng: np.random.Generator,
    n: int,
    n_outliers: int = 15,
) -> pd.DataFrame:
    df = make_stationary(rng, n)
    outlier_idx = rng.choice(n, size=n_outliers, replace=False)
    df.loc[df.index[outlier_idx], "value"] = rng.choice(
        [500.0, -300.0], size=n_outliers
    )
    return df


def make_drifted(
    rng: np.random.Generator,
    n: int,
    shift: float = 60.0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    reference = make_stationary(rng, n, start="2023-01-01")
    current = make_stationary(rng, n, mean=100.0 + shift, start="2024-03-01")
    return reference, current


def make_seasonal(
    rng: np.random.Generator,
    n: int = 720,
    period: int = 24,
) -> pd.DataFrame:
    index = pd.date_range("2024-01-01", periods=n, freq="1H")
    t = np.arange(n, dtype=float)
    values = (
        50.0
        + 10.0 * np.sin(2 * np.pi * t / period)
        + 0.02 * t  # Mild uptrend
        + rng.normal(0, 2, n)
    )
    return pd.DataFrame({"timestamp": index, "value": values})


def make_forecast_data(
    rng: np.random.Generator,
    n: int,
    smape_level: float = 0.08,
) -> pd.DataFrame:
    """
    Generate actual + forecast columns.
    smape_level controls how noisy the forecasts are.
    """
    actual = np.abs(rng.normal(100, 15, n)) + 1.0
    noise = rng.normal(0, actual * smape_level)
    forecast = np.clip(actual + noise, a_min=0.01, a_max=None)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=n, freq="1H"),
            "actual": actual,
            "forecast": forecast,
        }
    )


def main():
    parser = argparse.ArgumentParser(description="Generate ts-monitor sample data")
    parser.add_argument("--output-dir", default="data", help="Output directory")
    parser.add_argument("--n", type=int, default=720, help="Number of time steps")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(args.seed)
    n = args.n

    files_written = []

    # ── Basic sample ──────────────────────────────────────────────────────────
    df = make_stationary(rng, n)
    path = output_dir / "sample.csv"
    df.to_csv(path, index=False)
    files_written.append(("sample.csv", "Clean stationary series"))

    # ── Reference / current (no drift) ────────────────────────────────────────
    ref, cur = make_drifted(rng, n, shift=0.0)
    ref.to_csv(output_dir / "sample_reference.csv", index=False)
    cur.to_csv(output_dir / "sample_current.csv", index=False)
    files_written.append(("sample_reference.csv", "Reference window (stable)"))
    files_written.append(("sample_current.csv", "Current window (stable — no drift)"))

    # ── Drifted current ────────────────────────────────────────────────────────
    _, drifted = make_drifted(rng, n, shift=60.0)
    drifted.to_csv(output_dir / "sample_drifted.csv", index=False)
    files_written.append(("sample_drifted.csv", "Current window with +60 mean shift"))

    # ── Missing data ──────────────────────────────────────────────────────────
    df_missing = make_with_missings(rng, n, missing_rate=0.10)
    df_missing.to_csv(output_dir / "sample_missing.csv", index=False)
    files_written.append(("sample_missing.csv", "Series with 10% missing values"))

    # ── Outliers ──────────────────────────────────────────────────────────────
    df_outliers = make_with_outliers(rng, n, n_outliers=20)
    df_outliers.to_csv(output_dir / "sample_outliers.csv", index=False)
    files_written.append(("sample_outliers.csv", "Series with 20 injected outliers"))

    # ── Seasonal ──────────────────────────────────────────────────────────────
    df_seasonal = make_seasonal(rng, n=min(n, 720))
    df_seasonal.to_csv(output_dir / "sample_seasonal.csv", index=False)
    files_written.append(("sample_seasonal.csv", "Series with daily seasonality"))

    # ── Forecast data (good) ──────────────────────────────────────────────────
    df_forecast_good = make_forecast_data(rng, n, smape_level=0.05)
    df_forecast_good.to_csv(output_dir / "sample_forecast_good.csv", index=False)
    files_written.append(
        ("sample_forecast_good.csv", "Actual + good forecast (~5% SMAPE)")
    )

    # ── Forecast data (degraded) ──────────────────────────────────────────────
    df_forecast_bad = make_forecast_data(rng, n, smape_level=0.45)
    df_forecast_bad.to_csv(output_dir / "sample_forecast_bad.csv", index=False)
    files_written.append(
        ("sample_forecast_bad.csv", "Actual + degraded forecast (~45% SMAPE)")
    )

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n✅  Generated {len(files_written)} sample files in '{output_dir}/':\n")
    col_w = max(len(f) for f, _ in files_written) + 4
    for fname, description in files_written:
        print(f"  {fname:<{col_w}} {description}")
    print()


if __name__ == "__main__":
    main()
