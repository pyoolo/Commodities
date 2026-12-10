# 05 — Oil and Soybean S&D Pipeline

**How far does an in-house supply-and-demand balance for crude oil and soybeans differ from the agencies' balance, and what does the difference imply for price?**

---

## Why it matters

Fundamental desks do not trade the agency numbers; they trade the gap between their own balance and the one the market is anchored on. In soybeans the market reacts to USDA's WASDE; in crude to the EIA, IEA and OPEC balances. A desk view is only useful if it is kept current, its differences from the agencies are explicit line by line, and every revision is visible. Spreadsheets are where analysts build those balances; this project turns two of them into a repeatable report.

## The problem

Two Excel workbooks hold the balances: a quarterly global oil balance with price scenarios, and a US and world soybean balance for the 2026/27 marketing year with a stocks-to-use price model. The workbooks are edited by hand and partly refreshed from public sources. The task is to read them reliably (rows get inserted, labels move), recalculate them without Excel, compare each run with the previous one, and write a report that states the in-house view against the agency benchmark.

## The method

```
workbooks -> LibreOffice recalculation -> label-based extraction -> tidy CSV
          -> KPIs and rule-based commentary -> revisions vs previous committed run
          -> charts -> REPORT.md (+ self-contained report.html)
```

- **Recalculation.** Python libraries only read the values Excel cached at the last save. LibreOffice (headless) recalculates a copy of each workbook; the originals are never touched by this step.
- **Extraction by row label, never by row number,** so inserting rows in Excel does not break the pipeline. Each balance becomes a tidy `item, unit, period, value` table in `outputs/data/`.
- **Revisions.** The new tidy table is compared with the version in the last git commit; changes above a per-commodity threshold are listed.
- **Benchmark.** Oil: the EIA Short-Term Energy Outlook base case, cross-checked against the IEA Oil Market Report and OPEC's Monthly Oil Market Report. Soybeans: USDA's October 2026 WASDE balance.
- **Price links.** Oil: a probability-weighted Brent across the workbook's scenarios. Soybeans: a regression of the season-average farm price on log stocks-to-use.
- **Updaters (optional).** EIA STEO series via the EIA API and soybean futures via Yahoo Finance write only into blue input cells, never into formulas, and refuse any value that moves more than a set percentage (a sign of a wrong mapping).

Operating notes (rules for editing the workbooks, adding a commodity): [`PIPELINE.md`](PIPELINE.md).

## Results

From the latest committed report, [`outputs/REPORT.md`](outputs/REPORT.md) (run of 20 October 2026, workbooks as of mid-October 2026).

**Crude oil** (EIA base case active in the workbook)

| | Value |
|---|---|
| Balance 2026 / 2027 | −1.33 mb/d / +4.90 mb/d |
| OECD commercial stocks trough (26Q4) | 2,645 mb, rebuilding to 3,102 mb by 27Q4 |
| Brent 26Q4: EIA base vs probability-weighted scenarios | 104.7 vs 105.3 $/bbl |
| Scenario range for 26Q4 Brent | 91.1 to 116.8 $/bbl |
| Largest EIA–IEA gap | Supply 2027, +1.15 mb/d |

The market is in deficit in 2026 and swings to a large surplus in 2027; Brent falls from 104.7 in 26Q4 to 73.9 $/bbl by 27Q4 in the base case as inventories rebuild.

![Quarterly balance](outputs/charts/oil_balance.png)

**Soybeans, 2026/27** (benchmark: USDA October WASDE)

| | In-house | USDA | Difference |
|---|---:|---:|---:|
| US ending stocks | 207 M bu | 314 M bu | −107 |
| US stocks-to-use | 4.4% | 6.9% | |
| World ending stocks | 122.7 MMT | 124.3 MMT | −1.57 |
| Implied season-average farm price | 11.57 $/bu | 10.76 $/bu | +0.81 |

The in-house carryout is tighter than USDA's mainly on demand: crush +40 M bu and exports +50 M bu, with production −17 M bu. One bushel per acre of yield moves ending stocks by about 86 M bu.

![USDA to in-house bridge](outputs/charts/soy_waterfall.png)

## Limitations

- **The price link is weak.** The stocks-to-use regression for the soybean farm price has an R² of 0.20: use the change it implies between two balances, not its level.
- **No track record.** The pipeline reports the current view against the agencies; it does not yet score past in-house balances against what the agencies later published or against realised prices.
- **The results are a snapshot.** The committed report is the October 2026 vintage. The workbooks are saved without cached formula values, so a fresh run needs LibreOffice; without it `run_analysis.py` stops rather than overwrite the report.
- **Manual inputs dominate.** Most inputs are typed in from agency reports. The EIA series mapping in `sdpipeline/config.yaml` is a starting point to verify once in the EIA API browser, and the futures tickers must be rolled by hand.
- **Oil scenarios are judgement.** Scenario prices and probabilities are set in the workbook, not estimated.

## Reproduce

Runs locally only: it needs LibreOffice to recalculate the workbooks (macOS: `brew install --cask libreoffice`).

```bash
pip install -e ".[dev]"                     # from the repository root
cd projects/05-oil-soy-sd-pipeline
python run_analysis.py                      # report from the workbooks as they are -> outputs/
pip install -e "../..[update]"              # optional: EIA API and Yahoo Finance clients
EIA_API_KEY=... python run_analysis.py --update   # pull fresh data into the workbooks first
pytest tests/ -v                            # synthetic workbooks, no LibreOffice needed
```

```
energy/oil/Oil_SD.xlsx                    oil balance workbook
agriculture/soybeans/Soybean_SD.xlsx      soybean balance workbook
sdpipeline/
  config.yaml      commodities, thresholds, data-source mappings
  run.py           pipeline entry point
  recalc.py        LibreOffice recalculation
  extractors/      one module per workbook, reads sheets by row label
  analysis.py      KPIs, rule-based commentary, revisions
  charts.py, report.py, templates/
  updaters/        eia_steo.py (EIA API), futures.py (Yahoo Finance)
outputs/           REPORT.md, charts/, data/ (generated, do not edit by hand)
```
