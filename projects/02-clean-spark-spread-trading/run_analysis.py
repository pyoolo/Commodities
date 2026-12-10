#!/usr/bin/env python3
"""Reproduce every figure and table in this project's README.

Usage
-----
    python run_analysis.py [--outdir outputs]

Runs the clean-spark-spread pipeline on the seeded synthetic market in
config.yaml, compares the z-score signal with a buy-and-hold plant-owner
benchmark, and sweeps the transaction cost to find where the edge disappears.
Deterministic: the synthetic generator is seeded.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from clean_spark.analytics import performance_summary  # noqa: E402
from clean_spark.backtest import run_backtest  # noqa: E402
from clean_spark.data import make_synthetic_market_data  # noqa: E402
from clean_spark.spread import clean_spark_spread, rolling_zscore, trading_position  # noqa: E402

ROOT = Path(__file__).resolve().parent
COST_GRID = [0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 4.0]
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9c9c9c"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", default=ROOT / "outputs", type=Path)
    ap.add_argument("--config", default=ROOT / "config.yaml", type=Path)
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(args.config.read_text())

    demo, plant, sig, bt_cfg = cfg["synthetic_demo"], cfg["plant"], cfg["signal"], cfg["backtest"]
    ann = bt_cfg["annualization_factor"]
    cost = bt_cfg["transaction_cost_per_unit"]

    market = make_synthetic_market_data(periods=demo["periods"], seed=demo["seed"])
    css = clean_spark_spread(market["power"], market["gas"], market["carbon"],
                             efficiency=plant["efficiency"],
                             emissions_intensity=plant["emissions_intensity_tco2_per_mwh"])
    z = rolling_zscore(css, lookback=sig["lookback"])
    pos = trading_position(z, entry_z=sig["entry_z"])
    # Signal is undefined during the first lookback window: compare both
    # strategies on the same dates.
    live = z.notna()
    signal_bt = run_backtest(css[live], pos[live], transaction_cost_per_unit=cost)
    # Benchmark: what a plant owner (or a desk running the plant's hedge book
    # passively) earns by being long one unit of CSS throughout.
    long_bt = run_backtest(css[live], pd.Series(1.0, index=css[live].index),
                           transaction_cost_per_unit=cost)

    table = pd.DataFrame({
        "Long CSS (benchmark)": performance_summary(long_bt, ann),
        "Z-score signal": performance_summary(signal_bt, ann),
    }).T
    table.to_csv(args.outdir / "performance.csv", float_format="%.4f")

    sweep = []
    for c in COST_GRID:
        s = performance_summary(run_backtest(css[live], pos[live], transaction_cost_per_unit=c), ann)
        sweep.append({"cost_per_unit": c, **s})
    sweep = pd.DataFrame(sweep)
    sweep.to_csv(args.outdir / "cost_sweep.csv", index=False, float_format="%.4f")
    gross = performance_summary(run_backtest(css[live], pos[live], 0.0), ann)
    breakeven = gross["total_pnl"] / table.loc["Z-score signal", "turnover"]

    summary = {
        "sample": {"start": str(css.index[0].date()), "end": str(css.index[-1].date()),
                   "days": int(len(css)), "seed": demo["seed"]},
        "css_mean": round(float(css.mean()), 2), "css_std": round(float(css.std()), 2),
        "cost_per_unit": cost,
        "performance": {k: {kk: round(float(vv), 4) for kk, vv in v.items()}
                        for k, v in table.to_dict(orient="index").items()},
        "breakeven_cost_per_unit": round(float(breakeven), 2),
        "days_in_market_share": round(float((pos[live] != 0).mean()), 3),
    }
    (args.outdir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # Figure 1: spread, signal and positions
    fig, (ax, axz) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, height_ratios=[3, 2])
    ax.plot(css.index, css, color=GREY, lw=1, label="Clean spark spread")
    ax.plot(css.index, css.rolling(sig["lookback"]).mean(), color=BLUE, lw=1.5,
            label=f"{sig['lookback']}-day mean")
    ax.set_ylabel("EUR/MWh")
    ax.legend(loc="upper left", frameon=False)
    ax.set_title("Synthetic clean spark spread and the contrarian z-score signal", loc="left")
    axz.plot(z.index, z, color=BLUE, lw=1)
    for lvl in (sig["entry_z"], -sig["entry_z"]):
        axz.axhline(lvl, color=ORANGE, ls="--", lw=1)
    axz.fill_between(pos.index, -3, 3, where=pos > 0, color=BLUE, alpha=0.08, lw=0)
    axz.fill_between(pos.index, -3, 3, where=pos < 0, color=ORANGE, alpha=0.08, lw=0)
    axz.set_ylim(-3, 3)
    axz.set_ylabel("z-score")
    fig.tight_layout()
    fig.savefig(args.outdir / "css_signal.png", dpi=150)
    plt.close(fig)

    # Figure 2: cumulative P&L against the benchmark
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(signal_bt.index, signal_bt["cumulative_pnl"], color=BLUE, label="Z-score signal")
    ax.plot(long_bt.index, long_bt["cumulative_pnl"], color=GREY, label="Long CSS (benchmark)")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_ylabel("cumulative P&L, EUR/MWh per unit")
    ax.set_title(f"Cumulative P&L after {cost} EUR/MWh per unit traded", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(args.outdir / "cumulative_pnl.png", dpi=150)
    plt.close(fig)

    # Figure 3: cost sweep
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(sweep["cost_per_unit"], sweep["annualized_sharpe"], "o-", color=BLUE)
    ax.axhline(0, color="black", lw=0.6)
    ax.axvline(breakeven, color=ORANGE, ls="--", lw=1)
    ax.annotate(f"break-even {breakeven:.2f}", (breakeven, 0), xytext=(6, 8),
                textcoords="offset points", color=ORANGE, fontsize=9)
    ax.set_xlabel("transaction cost, EUR/MWh per unit of turnover")
    ax.set_ylabel("annualised Sharpe")
    ax.set_title("How much trading cost the signal survives", loc="left")
    fig.tight_layout()
    fig.savefig(args.outdir / "cost_sweep.png", dpi=150)
    plt.close(fig)

    print(table.round(3).to_string())
    print(f"break-even cost per unit: {breakeven:.2f}")
    print(f"wrote figures and tables to {args.outdir}/")


if __name__ == "__main__":
    main()
