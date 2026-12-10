# 02 — Clean Spark Spread Trading

**Can power, gas and carbon prices be turned into a clean-spark-spread signal that survives realistic trading costs?**

---

## Why it matters

A gas-fired plant earns its margin when power trades above the cost of the fuel and the carbon needed to produce one MWh. That margin, the clean spark spread (CSS), is what a plant owner hedges, what a utility trading desk manages, and what decides which units run. If the spread mean-reverts around a level set by the merit order, deviations from that level are a trading signal; whether the signal is worth anything depends on how much of it is left after paying the bid-ask on three legs.

## The problem

For power price $P$ (EUR/MWh), gas price $G$ (EUR/MWh thermal), EUA price $C$ (EUR/tCO2), plant efficiency $\eta$ and emissions intensity $e$ (tCO2 per MWh of power):

$$\text{CSS} = P - \frac{G}{\eta} - C \cdot e$$

The question is whether a simple rule on the CSS, traded with a one-day lag and charged a cost per unit of turnover, beats being passively long the spread, and how large the cost can be before the edge is gone.

## The method

```text
market data -> clean spark spread -> z-score -> position -> lagged P&L -> costs -> metrics
```

- **Spread.** $\eta = 0.50$ and $e = 0.36$ tCO2/MWh, a typical CCGT (`config.yaml`).
- **Signal.** Rolling 30-day z-score of the CSS, using only data up to $t$. Contrarian: short when $z > 1$, long when $z < -1$, flat otherwise. Mean reversion is the hypothesis being tested, not an assumption about the answer.
- **Execution.** The position decided at $t$ earns the CSS change from $t$ to $t+1$, so the same-day move never creates P&L. Each unit of turnover pays a fixed cost, 0.05 EUR/MWh in the main run.
- **Benchmark.** Long one unit of CSS throughout: what a plant owner earns from the spread's moves without trading it.
- **Cost sweep.** The same signal under costs from 0 to 4 EUR/MWh per unit, and the break-even cost at which total P&L reaches zero.

**Data.** A seeded synthetic market of 500 days (`clean_spark/data.py`): gas and carbon follow random walks, and power is built as gas and carbon costs plus a level, an annual seasonal term and daily noise. No real prices are used.

## Results

![Spread and signal](outputs/css_signal.png)

| Strategy, 0.05 EUR/MWh per unit traded | Total P&L (EUR/MWh) | Sharpe | Max drawdown | Hit rate | Turnover |
|---|---:|---:|---:|---:|---:|
| Long CSS (benchmark) | −10.5 | −0.05 | −43.3 | 50% | 1 |
| **Z-score signal** | **1,195.7** | **7.92** | **−10.8** | **89%** | 239 |

![Cumulative P&L](outputs/cumulative_pnl.png)

The signal is in the market 34% of the time. Its break-even cost is **5.05 EUR/MWh per unit of turnover**, about a hundred times the cost assumed in the main run:

![Cost sweep](outputs/cost_sweep.png)

**How to read this.** The pipeline does what it should: the signal is lagged, costs are charged on every change in position, and the benchmark earns nothing because the synthetic CSS has no drift. But the Sharpe ratio of 7.9 says more about the synthetic data than about the strategy (see Limitations). The useful output is the machinery and the cost sweep, not the level of the Sharpe.

## Limitations

- **The synthetic spread is mean-reverting by construction.** Power is generated as fuel and carbon cost plus a constant, a seasonal term and independent daily noise, so the CSS is white noise around a slowly moving mean. A contrarian z-score is the right rule for that process, and the Sharpe of 7.9 is the result. Real spreads have persistent regimes (outages, wind droughts, scarcity pricing) that a 30-day contrarian rule would fight.
- **The cost is an assumption, not a calibration.** 0.05 EUR/MWh per unit is not estimated from observed bid-ask spreads on power, TTF and EUA. The break-even of 5.05 is the number to compare against a real three-leg execution cost.
- **Spot-style daily changes are not tradeable forwards.** The backtest trades daily changes of a single spread series. A real desk would trade month-ahead or quarter-ahead power, gas and carbon, with different liquidity and with the roll that implies.
- **One plant, fixed efficiency.** Heat rates and emissions factors differ by unit and with load; the spread that matters for a given plant is not the one for a 50%-efficient reference CCGT.
- **No position sizing or risk limits.** Positions are ±1 unit regardless of volatility.

## Next steps

Replace the synthetic market with day-ahead DE/LU power, TTF front-month and EUA December futures, and re-run the cost sweep. That single change decides whether the project has a result.

## Reproduce

```bash
pip install -e ".[dev]"            # from the repository root
cd projects/02-clean-spark-spread-trading
python run_analysis.py             # figures, performance.csv, cost_sweep.csv, summary.json -> outputs/
python -m clean_spark.cli          # prints the main-run metrics only
pytest tests/ -v
```

```
clean_spark/
  data.py        seeded synthetic power, gas and EUA prices
  spread.py      clean spark spread, rolling z-score, positions
  backtest.py    lagged-position backtest with costs
  analytics.py   P&L, Sharpe, drawdown, hit rate, turnover
  cli.py         one-line demo of the main run
config.yaml      plant, signal, cost and synthetic-data parameters
```
