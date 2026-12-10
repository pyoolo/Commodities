# 04 — Spatial Commodity Arbitrage

**When does it pay to ship a cargo of soybeans from one port to another, and how much of a merchant's risk does a futures hedge remove?**

---

## Why it matters

Buying a commodity where it is cheap and selling it where it is dear is the core business of physical trading houses. The same tonne of soybeans is worth different amounts in Santos, Rotterdam and Qingdao, but the gap is only a trade if it exceeds the full cost of moving the cargo: freight, port handling, tariffs, the financing of the cargo while it is at sea, and the risk that prices move during the voyage. A desk needs to know which lanes open often enough to plan vessels around, and how much of the P&L is the spatial spread it is paid for versus the flat-price exposure it carries by accident.

## The problem

The spatial Law of One Price says regional prices can differ only up to the transfer cost between them:

```
P_dest  -  P_origin / FX   <=   handling + freight + tariff + financing
```

When the left side exceeds the right side, the **arbitrage window is open**. The questions are how often each lane's window opens, what equilibrium flows a set of competing lanes implies, and whether a strategy that books cargoes when windows open earns the spread or mostly carries flat-price risk.

## The method

- **Data-generating process.** Each location price is a common world trend $F_t$ (random walk) plus a location intercept plus a stationary idiosyncratic spread: $P_{k,t} = F_t + a_k + u_{k,t}$. Every pair of regional prices is therefore **cointegrated**: their spread is stationary. Freight and basis mean-revert; FX is a random walk. 750 days, seed 42.
- **Delivered cost and windows.** Freight from great-circle distance, plus handling, tariff and the financing of capital tied up in transit. The arbitrage margin is the destination price minus the delivered cost; the world trend cancels out of it.
- **Spatial equilibrium.** With several origins and destinations competing under capacity limits, equilibrium flows solve a transportation LP (Takayama–Judge, solved with SciPy/HiGHS). Its dual variables are the equilibrium location prices.
- **Simulator.** Books a cargo when a lane's margin exceeds 4 USD/tonne, ships it with a realistic transit lag, at most two open cargoes per lane, and marks open cargoes to market daily.
- **Benchmark.** The same cargoes **unhedged**: the merchant carries the random-walk flat price from purchase to delivery. The strategy under test sells futures against each long cargo, which cancels $F_t$ and leaves the mean-reverting spatial spread.

Derivations and proofs: [`paper/geographic_arbitrage.pdf`](paper/geographic_arbitrage.pdf). Glossary of the physical concepts: [`docs/CONCEPTS.md`](docs/CONCEPTS.md). A guided walkthrough: [`notebooks/walkthrough.ipynb`](notebooks/walkthrough.ipynb).

## Results

![network map](outputs/network_map.png)

*Green lanes have an open window on the last date; line width scales with the margin. All values synthetic.*

**The spreads mean-revert.** The Santos–Rosario spread has an AR(1) coefficient of 0.919 (half-life 8.2 days), and the ADF statistic of −5.65 rejects a unit root at 5% (critical value −2.86):

![prices and spread](outputs/prices_and_spread.png)

**Most lanes are closed most of the time**, because moving cargo is expensive. Short, cheap lanes open often: US Gulf to Rotterdam on 76% of days, US Gulf to Barcelona on 74%. Long or tariffed lanes open only on favourable shocks: Brazil to China on 2–6% of days, and Argentina on none of the four lanes.

![arbitrage margins](outputs/arbitrage_margins.png)
![window heatmap](outputs/window_heatmap.png)

**The hedge.** Both strategies book the same 276 cargoes:

| 60 USD m capital, 750 days | Total return | Ann. vol | Sharpe | Max drawdown | Win rate |
|---|---:|---:|---:|---:|---:|
| Unhedged (benchmark) | 581% | 20.2% | 3.30 | −15.5% | 69% |
| **Hedged with futures** | **736%** | **19.3%** | **3.81** | **−10.5%** | **84%** |

![equity curve](outputs/equity_curve.png)

Selling futures against the cargo cuts the maximum drawdown by about a third and lifts the win rate from 69% to 84%: it strips out the flat-price risk and leaves the spatial spread the trader is paid for.

## Limitations

- **The Sharpe ratios are an artefact of an idealised world.** The simulator omits execution slippage, market impact, lumpy vessel availability, counterparty and demurrage risk, margin calls on the futures leg and the limited predictability of real basis. Restoring any of these compresses returns toward the thin margins of real physical trading. The levels are not a forecast; the hedged-versus-unhedged comparison is the result.
- **Cointegration is assumed, not estimated.** The DGP builds every price on the same world factor, so the spatial spread is stationary by construction. Real regional prices decouple for long stretches (export bans, tariffs, crop failures), and a hedge on a single futures contract then leaves basis risk the model does not have.
- **The futures hedge is perfect.** The futures price tracks the same world factor as the cash prices, so the hedge removes flat-price risk exactly. In practice the hedge contract (CBOT soybeans) and the cargo's cash price diverge, and the hedge has its own roll and margin costs.
- **Freight is exogenous.** Booking cargoes does not move freight rates or destination prices; a large merchant's own flows would close the windows it trades.
- **One commodity, a stylised network.** Four origins and four destinations, with handling costs and tariffs set by hand.

## Next steps

Replace the synthetic world with CBOT soybean futures, Brazilian and US Gulf FOB premiums and Baltic Panamax freight, and measure how often the windows the model flags were actually tradeable.

## Reproduce

```bash
pip install -e ".[dev]"                  # from the repository root
cd projects/04-spatial-commodity-arbitrage
python run_analysis.py                   # README figures, performance.csv, window_stats.csv, summary.json
pip install -e "../..[viz]"              # optional: folium + plotly
python run_analysis.py --interactive     # also map, dashboard and full CSV panels in outputs/interactive/
pytest tests/ -v
```

```
geoarb/
  geography.py     ports, lanes, great-circle distances, freight
  dgp.py           synthetic data-generating process
  arbitrage.py     delivered cost and arbitrage-window engine
  equilibrium.py   Takayama–Judge spatial price equilibrium LP
  simulator.py     event-driven trading simulator with futures hedge
  metrics.py       performance and cointegration diagnostics
  figures.py       static README figures
  viz.py           folium map and plotly dashboard
paper/             LaTeX source and compiled PDF of the maths
```

## References

1. Takayama, T. and Judge, G. (1971). *Spatial and Temporal Price and Allocation Models.*
2. Samuelson, P. (1952). Spatial price equilibrium and linear programming. *American Economic Review* 42(3).
3. Engle, R. and Granger, C. (1987). Co-integration and error correction. *Econometrica* 55(2).
4. Pirrong, C. (2014). *The Economics of Commodity Trading Firms.*
5. Working, H. (1949). The theory of price of storage. *American Economic Review* 39(6).
