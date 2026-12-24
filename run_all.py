"""Reproducible pipeline for Paper #12: DeFi Perp DEX Market-Making & L2 Microstructure."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    for s in [
        ROOT / "scripts" / "02_econometrics.py",
        ROOT / "scripts" / "03_make_figures.py",
        ROOT / "scripts" / "04_oct10_cascade_event_study.py",
    ]:
        subprocess.run([sys.executable, str(s)], check=True)


if __name__ == "__main__":
    main()
