#!/usr/bin/env python3
"""Reproduce every figure and number in this project's README.

Usage
-----
    python run_analysis.py            # full experiment (~20 min the first time, cached after)
    python run_analysis.py --quick    # small development world, a few minutes

Builds the seeded synthetic world, runs the walk-forward forecasts and the
backtest, and writes figures, RESULTS.md, metrics.json, the in-season
forecasts and the trade list to outputs/. The world and the walk-forward
results are cached in data/cache/ (not committed). Deterministic: every
random draw comes from the seed in configs/default.yaml.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from agriyield.__main__ import QUICK  # noqa: E402
from agriyield.config import load_config  # noqa: E402
from agriyield.pipeline import run  # noqa: E402

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="small development world")
    ap.add_argument("--config", default=None, help="YAML config (default: configs/default.yaml)")
    ap.add_argument("--outdir", default=None, type=Path,
                    help="default: outputs/ (outputs/quick/ with --quick)")
    args = ap.parse_args()
    out = args.outdir or ROOT / ("outputs/quick" if args.quick else "outputs")
    cfg = load_config(args.config, QUICK if args.quick else None)
    run(cfg, out_dir=out, cache_dir=ROOT / "data" / "cache")


if __name__ == "__main__":
    main()
