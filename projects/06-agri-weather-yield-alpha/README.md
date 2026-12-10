# 06 — Weather, Yield and Soybean Prices

**Can in-season soybean yield forecasts from weather ensembles predict USDA surprises and futures moves, point-in-time?**

---

## Why it matters

A county-level yield model is table stakes: every ag desk and data vendor has one. Prices do not react to the crop, they react to *USDA minus consensus*, and to each new weather forecast before the market has absorbed it. The edge, if there is one, is in what is wrapped around the yield model:

1. **Forecast the USDA print, not the crop.** Early-season USDA numbers lean toward trend and analysts anchor on the last report, so a good weather model plus a "USDA-mimic" layer can predict the surprise.
2. **Price every forecast run.** Turn each new ensemble forecast into a full distribution of national yield and trade the *change*.
3. **Be point-in-time or be wrong.** Revised yields, reanalysis weather and report timing are the classic sources of fake backtest Sharpe.
4. **Prove it with a null.** The same world, with an efficient market, must give about zero.

## The problem

Build the full chain — observed weather and ensemble forecasts → stage-aware crop features → county yield models → national yield distribution → USDA-surprise and weather-momentum signals → backtest — so that every input is used only after it became public, and test it walk-forward over 18 years (2008–2025) against a crop-condition benchmark and against an efficient-market null.

Everything runs on a synthetic but internally consistent world (weather, crop physiology, USDA reports, analyst consensus, futures). Every synthetic table mirrors a real dataset, including **when it becomes public** ([docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)), so switching to real data means implementing the adapters in `agriyield/data/sources.py`. Nothing else changes.

## The method

```mermaid
flowchart LR
  subgraph Data["Point-in-time data (knowledge_time on every row)"]
    W[Observed weather<br/>ERA5-Land / gridMET]
    F[Ensemble forecasts<br/>GEFS / ECMWF ENS]
    N[NASS yields, acreage,<br/>crop progress]
    U[USDA reports, consensus,<br/>CME futures]
  end
  W --> S[Scenario engine<br/>obs + 15-day ensemble + analog years]
  F --> S
  S --> FE[Stage-aware features<br/>GDD, KDD, water stress, VPD]
  N --> M[County models<br/>panel + GBM, retrained yearly]
  FE --> M
  M --> D[National yield distribution<br/>updated every forecast run]
  D --> SU[USDA-mimic -> surprise signal]
  D --> MO[Weather momentum signal]
  U --> SU
  SU --> B[Backtest + null market + placebos]
  MO --> B
  U --> B
```

| Step | Module | What it does |
|---|---|---|
| Synthetic world | `synthetic/` | Weather with persistent regimes, soybean phenology, soil water, a hidden yield function with heat x drought interaction, USDA/consensus/market behaviour |
| Point-in-time store | `data/store.py` | Serves only rows whose `knowledge_time` has passed; latest vintage per key |
| Agronomy | `agronomy.py` | Single-sine degree days, Hargreaves ET0, bucket water balance, GDD-driven stages, stage-window features |
| Models | `models/` | Trend + fixed effects, Schlenker-Roberts panel, GBM on residuals, blend, crop-condition benchmark |
| Scenario engine | `forecast/` | Observed-to-date + ensemble + analog tail → 15-member national yield distribution |
| Walk-forward | `validation/` | Yearly retraining as of 31 May; daily in-season runs |
| Signals | `signals/` | USDA-mimic ridge layer + surprise; weather momentum |
| Backtest | `backtest/` | Costs, full-calendar Sharpe, placebo tests |

Models are retrained every year on data public at the time. No parameter was tuned on this world: momentum settings were chosen on a separate small development world (`--quick`). Method details, every assumption, and the three bugs the null market caught during development: [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Results

Walk-forward, test years 2008–2025. The numbers validate the *pipeline* on synthetic data; they are not a claim about live CBOT returns. How large the edge is depends on how inefficient the market is assumed to be, and that is a config parameter. The point is that the system captures an edge when one exists, and finds none when it doesn't.

### Forecast skill

![Forecast skill](outputs/figures/forecast_skill_by_date.png)

* Weather models cut national error from **5.5%** (trend) to **2.0%** by 1 August, ahead of USDA's August report (2.45%) and well ahead of the crop-condition model every desk runs (3.9%).
* County level, end of season: log-yield RMSE **6.45%** (blend) vs 11.97% (trend).
* Gradient boosting wins early in the season but the panel model is better from August on. The blend is the robust choice.

### The season engine in action: 2017 (worst test year)

![2017 season](outputs/figures/season_2017.png)

By early July the scenario distribution already points to a short crop. USDA's August number (45.2) and the consensus (46.5) are still anchored near trend. Final yield: 40.6.

### Trading

The benchmark for the surprise sleeve is the same trade driven by the crop-condition model; every sleeve is also run on an efficient null market.

![Equity curves](outputs/figures/equity_curves.png)

| Sleeve (3 bp/turnover costs) | Sharpe | Ann. return | Max DD | Up years | Null-market Sharpe |
|---|---:|---:|---:|---:|---:|
| USDA surprise, our model | **0.52** | 2.3% | -4.8% | 11/18 | -0.09 |
| USDA surprise, crop-condition benchmark | 0.01 | 0.1% | -23.6% | 7/18 | -0.29 |
| Weather momentum | **2.05** | 13.8% | -8.6% | 17/18 | 0.32 |
| Combined | **2.01** | 16.1% | -6.8% | 17/18 | 0.29 |

* Placebo p-values: **0.007** (surprise, random trade directions) and **<0.003** (momentum, misaligned positions).
* Predicted vs actual USDA surprise: correlation **0.37** (benchmark 0.12), direction right 65% of the time (72 reports).
* On the efficient null market, every sleeve's Sharpe falls to between -0.3 and +0.3.

![Surprise scatter](outputs/figures/surprise_scatter.png)

Full tables: [outputs/RESULTS.md](outputs/RESULTS.md) · machine-readable: `outputs/metrics.json`.

## Limitations

- **The size of the edge is set by the market parameters.** The synthetic results show the pipeline *can capture* such an edge and does not invent one when it is absent. They say nothing about how big the edge is in CBOT soybeans.
- **The null is imperfect.** On the efficient market the momentum sleeve still earns a Sharpe of 0.32, because the null's drift correction is linear. It is reported rather than hidden, and it means about 0.3 of the momentum Sharpe is not evidence of skill.
- **Real USDA behaviour is richer**: objective yield surveys from September, state-level estimates, a methodology that changes over time.
- **Real markets price more than US weather**: South American supply, demand, the dollar and fund positioning. The `daily_vol_pct` noise stands in for all of that.
- **Left out for clarity**: hourly temperatures, irrigation, maturity groups and satellite vegetation indices. See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for extensions.

## Next steps: going live

1. Implement the adapters in `agriyield/data/sources.py` (NASS Quick Stats, ERA5-Land / gridMET, GEFS from AWS Open Data, ECMWF ENS, CME settlements, consensus feed). Archive every forecast run and every report vintage as it lands.
2. Aggregate gridded weather to counties with Cropland Data Layer weights.
3. Replace the synthetic market with real ZSX settlements. The null-market test then becomes out-of-sample performance plus placebos.
4. Extensions in order of expected value: hourly temperatures; SIF / NDVI satellite features; seasonal outlooks (SEAS5) for the tail beyond day 15; Brazil and Argentina (CONAB, Bolsa de Cereales); spread trades (crush, soy/corn) instead of outright price.

## Reproduce

```bash
pip install -e ".[dev]"                 # from the repository root
cd projects/06-agri-weather-yield-alpha
python run_analysis.py                  # full experiment (~20 min first run, cached in data/cache/ after)
python run_analysis.py --quick          # small development world, a few minutes -> outputs/quick/
pytest tests/ -v                        # 23 tests incl. look-ahead traps
```

Outputs land in `outputs/`: figures, `RESULTS.md`, `metrics.json`, in-season forecasts (`inseason_forecasts.csv.gz`) and the trade list. Every parameter of the world, the models and the backtest lives in `configs/default.yaml`. Experiments worth running:

* make the market efficient (`market.adjustment_speed: 1.0`, `usda_anchor: 0.0`) and watch the edge disappear;
* make USDA unbiased (`usda.weather_loading: [1,1,1,1]`) and see what happens to the surprise sleeve;
* swap the models or add features; skill and P&L are re-measured walk-forward.

```
configs/default.yaml        all parameters
docs/DATA_SOURCES.md        synthetic table -> real dataset, access, release times
docs/METHODOLOGY.md         design, assumptions, limitations
agriyield/
  agronomy.py               crop-weather science (shared)
  synthetic/                world generator (geography, weather, truth, market)
  data/                     point-in-time store, source interfaces + real adapters
  features/  models/  forecast/  validation/  signals/  backtest/  reporting/
  pipeline.py, __main__.py  end-to-end run / CLI
tests/                      agronomy, point-in-time, world, pipeline
outputs/                    generated results
```
