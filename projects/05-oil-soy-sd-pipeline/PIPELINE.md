# S&D pipeline: operating notes

How the pipeline runs, the rules that keep it working and how to add a
commodity. The research write-up is in [`README.md`](README.md).

## What a run does

1. **updates** the input cells of the workbooks from public sources (optional, `--update`)
2. **recalculates** every formula with LibreOffice (headless): Python alone only sees the values Excel cached at the last save
3. **extracts** the balances into tidy CSV files (`outputs/data/`)
4. **compares** them with the previous committed run (git history) → "what changed" table
5. **draws** the charts (`outputs/charts/`)
6. **writes** the report: `outputs/REPORT.md` (committed, readable on GitHub), plus `outputs/report.html` (self-contained, can be emailed), `outputs/index.html` and a dated copy in `outputs/archive/` (all three generated locally and not committed)

```bash
cd projects/05-oil-soy-sd-pipeline
python run_analysis.py              # report from the workbooks as they are
python run_analysis.py --update     # pull fresh data first (needs EIA_API_KEY for the EIA part)
open outputs/report.html
```

Scheduled runs are not set up: the repository CI only runs tests and lint.

## Day-to-day

| You do | What happens |
|---|---|
| Edit a workbook in Excel, then run the pipeline | Report rebuilt; the "what changed" table shows your revisions against the last commit |
| Change the scenario / levers in Excel | The report follows the workbook (it reports the *active* scenario + the comparison table) |

**Rules that keep it working**
- Do not rename sheets or the row labels in column A that the extractors use (e.g. `Scenario balance`, `ENDING STOCKS`). You *can* insert rows and columns freely.
- Updaters only write blue input cells, never formulas. A value that moves more than `max_change_pct` is **not** written and is flagged at the top of the report.
- Excel files cannot be merged: pull before you edit.
- Futures tickers in `sdpipeline/config.yaml` (ZSX26.CBT, …) must be rolled by hand together with the row labels in the Inputs sheet.
- EIA series ids in `sdpipeline/config.yaml` are a starting mapping: verify them once in the EIA API browser (https://www.eia.gov/opendata/browser/steo). A wrong id is reported, never written.

## Add a new commodity (e.g. copper)

1. Put `metals/copper/Copper_SD.xlsx` in the project folder.
2. Copy `sdpipeline/extractors/oil.py` → `copper.py`, adapt the sheet names and labels. Return a `long` table (`item, unit, period, value`) so revisions work.
3. Add `analyse_copper` in `analysis.py` and `copper_charts` in `charts.py` (or start with a minimal version).
4. Add the entry in `sdpipeline/config.yaml`.
