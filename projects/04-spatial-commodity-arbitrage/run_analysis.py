#!/usr/bin/env python3
"""Reproduce every figure and number in this project's README.

Usage
-----
    python run_analysis.py [--outdir outputs] [--interactive]

Pipeline on the seeded synthetic soybean network:

  1. build the trade network;
  2. generate synthetic prices, freight, FX and futures (seed 42, 750 days);
  3. compute delivered costs and arbitrage windows for every lane;
  4. solve the spatial price equilibrium for the last date;
  5. back-test the arbitrage strategy, hedged and unhedged;
  6. write the README figures and summary tables to outputs/.

``--interactive`` also writes the folium map, the plotly dashboard and the
full CSV panels to outputs/interactive/ (needs ``pip install -e ".[viz]"``;
not committed).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import pandas as pd  # noqa: E402

from geoarb import (  # noqa: E402
    ArbitrageEngine,
    ArbitrageSimulator,
    DGPConfig,
    SimConfig,
    SpatialEquilibrium,
    SyntheticDGP,
    build_default_network,
    figures,  # noqa: E402
    performance_summary,
)
from geoarb.metrics import adf_pvalue, mean_reversion_check  # noqa: E402

ROOT = Path(__file__).resolve().parent
SEED, N_DAYS, CAPITAL = 42, 750, 60_000_000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outdir", default=ROOT / "outputs", type=Path)
    ap.add_argument("--interactive", action="store_true")
    args = ap.parse_args()
    out = args.outdir
    out.mkdir(parents=True, exist_ok=True)

    # 1-2) network and synthetic data
    locations, routes = build_default_network()
    origins = [loc.code for loc in locations if loc.role == "origin"]
    dests = [loc.code for loc in locations if loc.role == "destination"]
    data = SyntheticDGP(DGPConfig(n_days=N_DAYS, seed=SEED), locations, routes).generate()
    prices = data["prices"]
    cc = mean_reversion_check(prices, "BR_SANTOS", "AR_ROSARIO")
    adf = adf_pvalue((prices["BR_SANTOS"] - prices["AR_ROSARIO"]).to_numpy())

    # 3) arbitrage windows
    engine = ArbitrageEngine(locations, routes, financing_rate=0.06)
    arb = engine.compute(data)
    stats = engine.window_stats(arb)
    stats.round(4).to_csv(out / "window_stats.csv")

    # 4) spatial equilibrium snapshot
    snap_date = prices["date"].iloc[-1]
    eq = SpatialEquilibrium(origins, dests).solve_from_arb(arb[arb["date"] == snap_date])

    # 5) trading simulation, hedged vs unhedged. Unhedged is the benchmark:
    # the same cargoes, carrying the flat-price risk a merchant without a
    # futures account would carry.
    perf, sims = {}, {}
    for hedged in (True, False):
        sim = ArbitrageSimulator(SimConfig(capital=CAPITAL, hedge_with_futures=hedged))
        res = sim.run(arb, data["futures"])
        key = "hedged" if hedged else "unhedged"
        perf[key] = performance_summary(res["equity"], res["trades"], starting_capital=CAPITAL)
        sims[key] = res
    perf_table = pd.DataFrame(perf)
    perf_table.to_csv(out / "performance.csv", float_format="%.4f")

    summary = {
        "seed": SEED, "days": N_DAYS, "lanes": len(routes),
        "origins": origins, "destinations": dests,
        "mean_reversion_BR_SANTOS_AR_ROSARIO": {
            "ar1": round(float(cc["ar1_coef"]), 3),
            "half_life_days": round(float(cc["half_life_days"]), 1),
            "adf_stat": round(float(adf["adf_stat"]), 2),
            "adf_crit_5pct": adf["crit_value_5pct"],
            "reject_unit_root_5pct": bool(adf["reject_unit_root_5pct"]),
        },
        "pct_days_open_by_lane": {lane: round(float(v), 1)
                                  for lane, v in stats["pct_open"].items()},
        "equilibrium": {"date": str(pd.Timestamp(snap_date).date()),
                        "total_margin": round(float(eq["total_margin"]), 1)},
        "performance": {k: {kk: (round(float(vv), 2) if isinstance(vv, (int, float)) else vv)
                            for kk, vv in v.items()} for k, v in perf.items()},
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")

    # 6) README figures
    figures.fig_network_map(locations, routes, arb, data, out)
    figures.fig_prices_and_spread(data, out)
    figures.fig_margins(arb, out)
    figures.fig_heatmap(arb, out)
    figures.fig_equity(arb, data, out)

    if args.interactive:
        from geoarb import viz  # folium / plotly: optional extras

        inter = out / "interactive"
        inter.mkdir(exist_ok=True)
        viz.arbitrage_map(arb, date=snap_date, locations=locations, routes=routes,
                          out_path=str(inter / "arb_map.html"))
        viz.dashboard(data, arb, sims["hedged"], out_path=str(inter / "dashboard.html"))
        viz.margin_heatmap(arb, out_path=str(inter / "margin_heatmap.html"))
        arb.to_csv(inter / "arbitrage_panel.csv", index=False)
        sims["hedged"]["trades"].to_csv(inter / "trades.csv", index=False)
        sims["hedged"]["equity"].to_csv(inter / "equity.csv", index=False)

    print(perf_table.round(2).to_string())
    print(f"wrote figures and tables to {out}/")


if __name__ == "__main__":
    main()
