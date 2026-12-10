# Data

The raw data comes from Bloomberg and is **not** committed (licence). Put the
workbook here as `BBG_Download_Blocco1.xlsx`, or pass any path with `--data`.

## Sheet layout (`NatGas` sheet)

| Columns | Ticker | Fields |
|---|---|---|
| A–F | `NG1 COMB Comdty` | date, PX_SETTLE, PX_OPEN, PX_HIGH, PX_LOW, PX_VOLUME |
| I–J | `NG2 COMB Comdty` | date, PX_SETTLE |
| L–U | `NG1 COMB Comdty` | date, 30DAY_IMPVOL_100.0%MNY_DF, 1ST_MTH_IMPVOL_100.0%MNY_DF, 2ND_MTH_IMPVOL_100.0%MNY_DF, 30DAY_IMPVOL_{90.0, 95.0, 97.5, 102.5, 105.0, 110.0}%MNY_DF |

Rows 1-2 hold the ticker and field names; data starts on row 3. Each block has
its own date column (BDH output), and the loader joins blocks on date.

Daily history from 2007-01-01, e.g.
`=BDH("NG1 COMB Comdty","PX_SETTLE,PX_OPEN,PX_HIGH,PX_LOW,PX_VOLUME","2007-01-01","")`.

Any other futures market exported with the same layout runs through the same
code with `--sheet <name>`. The roll calendar in `src/hhvol/data.py` is the NYMEX
NG rule and must be changed for other contracts (e.g. ICE Endex TTF).
