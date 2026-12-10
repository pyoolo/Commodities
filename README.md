# Commodities Quantitative Research

Quantitative research on energy and agricultural commodities by Paolo Mastrogiacomo (EDHEC Business School, Financial Engineering): forward-curve construction, spread trading, volatility, physical arbitrage and fundamentals, each project a question answered with tested code and reproducible outputs.

## Projects

| # | Project | Question | Key result | |
|---|---|---|---|---|
| 01 | [Gas forward curve construction](projects/01-gas-forward-curve-construction) | How do you turn monthly, quarterly and Cal quotes into a daily curve that reprices every one of them exactly? | Max-smoothness fit with a seasonal prior: RMSE 0.32 vs 1.56 EUR/MWh for the naive step curve (4.9× lower), every quote repriced to machine precision on exact inputs. Synthetic data. | <img src="projects/01-gas-forward-curve-construction/outputs/curve_vs_baseline.png" width="220"> |
| 02 | [Clean spark spread trading](projects/02-clean-spark-spread-trading) | Can power, gas and carbon prices be turned into a clean-spark-spread signal that survives realistic trading costs? | Pipeline in place; on a synthetic spread that mean-reverts by construction the z-score signal breaks even at 5.05 EUR/MWh per unit traded. Real data is the next step. | <img src="projects/02-clean-spark-spread-trading/outputs/cost_sweep.png" width="220"> |
| 03 | [Henry Hub volatility playbook](projects/03-henry-hub-vol-playbook) | Do the Thursday EIA report, the seasonal volatility premium or the call skew give a usable edge in Henry Hub volatility? | Selling gas variance loses unconditionally (Sharpe −0.17); an out-of-sample seasonal filter halves the drawdown and a call-skew filter cuts it by four fifths. The Thursday effect has faded from 1.25× to 1.02×. Bloomberg data, 2007–2026. | <img src="projects/03-henry-hub-vol-playbook/outputs/09_skew_filter_cumulative.png" width="220"> |
| 04 | [Spatial commodity arbitrage](projects/04-spatial-commodity-arbitrage) | When does it pay to ship a cargo of soybeans from one port to another, and how much risk does a futures hedge remove? | Hedging flat price cuts the maximum drawdown from −15.4% to −10.5% and lifts the win rate from 69% to 84% on the same 276 cargoes. Synthetic data. | <img src="projects/04-spatial-commodity-arbitrage/outputs/network_map.png" width="220"> |
| 05 | [Oil and soybean S&D pipeline](projects/05-oil-soy-sd-pipeline) | How far does an in-house balance differ from the agencies', and what does it imply for price? | In-house 2026/27 US soybean carryout of 207 M bu vs USDA's 314 implies a farm price 0.81 $/bu above the USDA balance. Agency data, October 2026. | <img src="projects/05-oil-soy-sd-pipeline/outputs/charts/soy_waterfall.png" width="220"> |
| 06 | [Weather, yield and soybean prices](projects/06-agri-weather-yield-alpha) | Can in-season yield forecasts from weather ensembles predict USDA surprises and futures moves, point-in-time? | Weather models cut national yield error to 2.0% by 1 August, ahead of USDA's August report (2.45%); the USDA-surprise sleeve earns a Sharpe of 0.52 against 0.01 for the crop-condition benchmark. Synthetic world. | <img src="projects/06-agri-weather-yield-alpha/outputs/figures/forecast_skill_by_date.png" width="220"> |

Every project README follows the same order: the question, why it matters, the problem, the method, results against a named benchmark, limitations, and the exact commands to reproduce it. Results on synthetic data validate a method, not a live edge; each README says so where it applies.

**Thesis.** The cross-asset study of the volatility risk premium, [*Harvesting the Commodity Volatility Premium: Does Volatility Timing Survive Supply Shocks?*](https://github.com/pyoolo/EDHEC-Financial-Engineering/tree/main/Research-Thesis), lives in the EDHEC repository. Project 03 is its gas-specific companion and shares its contract calendar, roll convention and variance strike through [`commodities_core`](commodities_core).

## Data policy

- **Raw data is never committed.** `projects/*/data/` is ignored by git except for its `README.md`.
- **Projects on licensed data** (03: Bloomberg) commit only code and derived results: figures, summary tables and the numbers quoted in the README. They run locally only.
- **Every project declares its sources** in `data/README.md`: what each source is, its licence, and what of it is in the repository.
- **Tests never need licensed data**: they run on small synthetic datasets, so CI runs them on every push.

## How to run

```bash
git clone https://github.com/pyoolo/Commodities.git && cd Commodities
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"          # Python 3.10+

make test                        # every test suite, synthetic data only
make lint                        # ruff
make reproduce                   # regenerate outputs/ of every project
```

`make reproduce` skips two projects unless their inputs are available locally: 03 needs the Bloomberg workbook (`export HHVOL_DATA=/path/to/workbook.xlsx`), and 05 needs LibreOffice to recalculate its workbooks. Project 06 takes about 20 minutes the first time.

## Repository layout

```
commodities_core/    shared code with tests: delivery periods, contract calendars,
                     roll-adjusted returns, model-free variance strike
projects/NN-name/    README.md, <package>/, tests/, data/README.md, outputs/, run_analysis.py
docs/
  CONTRIBUTING.md    conventions every project follows
  primer.md          commodity markets primer: taxonomy, term structure, spreads, exchanges, data
  ROADMAP.md         planned projects, areas not yet covered, reading list
```

## Disclaimer

For research and educational purposes only. Nothing here is investment advice or a recommendation to trade. Trading commodity derivatives carries a high risk of loss.

## Licence

MIT — see [LICENSE](LICENSE).
