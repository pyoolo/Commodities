# Data

The inputs are the two workbooks, kept in the project folder because they are
the analysis itself (balances, formulas and scenarios), not raw data dumps:
`energy/oil/Oil_SD.xlsx` and `agriculture/soybeans/Soybean_SD.xlsx`.

| Source | Used for | Licence | In the repository |
|---|---|---|---|
| EIA Short-Term Energy Outlook, Weekly Petroleum Status Report | Oil balance, prices, US weekly stocks | US government, public domain | Aggregates typed into the oil workbook; `--update` pulls STEO series via the EIA API |
| IEA Oil Market Report (October 2026) | Cross-check of the EIA balance | IEA subscription; redistribution restricted | A handful of headline aggregates in the oil workbook and `outputs/data/oil_agency_check.csv`, with attribution |
| OPEC Monthly Oil Market Report (July 2026) | Cross-check of demand | Free to read, OPEC copyright | Headline aggregates in `outputs/data/oil_agency_check.csv`, with attribution |
| USDA WASDE (October 2026) | Soybean benchmark balance, farm prices | US government, public domain | Aggregates typed into the soybean workbook |
| CBOT soybean complex futures via Yahoo Finance | Futures inputs, spreads | Yahoo terms of use; exchange data | A few settlement prices in the soybean workbook; `--update` refreshes them |

Nothing is stored in this folder. The IEA and Yahoo-sourced figures are a
small number of aggregates quoted with attribution; check the licence before
reusing them.
