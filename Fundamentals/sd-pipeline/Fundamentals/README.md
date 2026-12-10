# S&D pipeline: oil and soybeans

Supply and demand workbooks for crude oil and soybeans, plus a Python pipeline that turns them into a report.

| Path | Content |
|---|---|
| [`energy/oil/Oil_SD.xlsx`](energy/oil/Oil_SD.xlsx) | Oil balance workbook |
| [`agriculture/soybeans/Soybean_SD.xlsx`](agriculture/soybeans/Soybean_SD.xlsx) | Soybean balance workbook |
| [`pipeline/`](pipeline) | Recalculation → tidy data → charts → report |
| [`output/`](output) | Generated report, charts and CSV files (do not edit by hand) |

Latest report: [`output/REPORT.md`](output/REPORT.md) · full version `output/report.html`.

## Run it

```bash
cd Fundamentals/sd-pipeline/Fundamentals
pip install -r requirements.txt
python -m pipeline.run              # report from the workbooks as they are
python -m pipeline.run --update     # pull fresh data first (needs EIA_API_KEY)
```

> **Automation status.** The pipeline is designed to run on GitHub Actions every weekday and on every push, but the workflow file is not yet in this repository, so for now it runs only when started by hand. GitHub reads workflows only from `.github/workflows/` at the repository root, so the workflow must live there and set `working-directory: Fundamentals/sd-pipeline/Fundamentals`.

How it works, the rules that keep it working and how to add a commodity: [`PIPELINE.md`](PIPELINE.md).
