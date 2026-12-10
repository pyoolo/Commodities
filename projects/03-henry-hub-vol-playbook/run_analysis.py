#!/usr/bin/env python3
"""Reproduce every figure and number in this project's README.

Usage
-----
    python run_analysis.py --data path/to/BBG_Download_Blocco1.xlsx [--sheet NatGas]

The Bloomberg workbook is licensed and not in the repository (see
data/README.md). The path can also be given with the HHVOL_DATA environment
variable. Writes figures, outputs/summary.json (every number quoted in the
README) and outputs/short_var_trades.csv. Deterministic: the only random
step, the bootstrap in the EIA module, is seeded.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from hhvol import data, eia, skew, vrp  # noqa: E402
from hhvol import style as S  # noqa: E402

ROOT = Path(__file__).resolve().parent
DATA_ENV_VAR = "HHVOL_DATA"


def price_overview(df, outdir: Path) -> None:
    S.apply()
    fig, axes = S.plt.subplots(2, 1, figsize=(8, 5), sharex=True)
    axes[0].plot(df.index, df["f1"], color=S.BLUE, lw=1.2)
    axes[0].set_title("Henry Hub front-month futures, $/MMBtu")
    axes[1].plot(df.index, df["iv_atm"], color=S.ORANGE, lw=1.2)
    axes[1].set_title("30-day ATM implied volatility, %")
    S.note(axes[1], "Bloomberg generic NG1, daily settlement.")
    fig.tight_layout()
    S.save(fig, outdir / "00_overview.png")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", default=os.environ.get(DATA_ENV_VAR),
                   help=f"Bloomberg workbook (default: ${DATA_ENV_VAR})")
    p.add_argument("--sheet", default="NatGas")
    p.add_argument("--outdir", default=ROOT / "outputs", type=Path)
    a = p.parse_args()
    if not a.data or not Path(a.data).exists():
        sys.exit(f"Bloomberg data not found ({a.data!r}). Pass --data or set {DATA_ENV_VAR}; "
                 "see data/README.md for the layout.")
    a.outdir.mkdir(parents=True, exist_ok=True)

    df = data.add_returns(data.load_sheet(a.data, a.sheet))
    out = {"data": {"start": str(df.index.min().date()), "end": str(df.index.max().date()),
                    "days": int(len(df))},
           "roll_days_before_expiry": data.ROLL_DAYS_BEFORE_EXPIRY,
           "roll_check": data.roll_check(df)}
    price_overview(df, a.outdir)
    out["eia_thursday"] = eia.run(df, a.outdir)
    out["seasonal_vrp"] = vrp.run(df, a.outdir)
    out["skew"] = skew.run(df, a.outdir)

    (a.outdir / "summary.json").write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(f"wrote figures, summary.json and short_var_trades.csv to {a.outdir}/")


if __name__ == "__main__":
    main()
