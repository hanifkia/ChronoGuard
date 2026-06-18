"""Generate and persist sample datasets into data/."""

from __future__ import annotations

from pathlib import Path

from tsmonitor.infrastructure.data_gen import GENERATORS

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    for name, gen in GENERATORS.items():
        df = gen()
        path = DATA_DIR / f"{name}.csv"
        df.to_csv(path)
        print(f"wrote {path} ({len(df)} rows)")


if __name__ == "__main__":
    main()
