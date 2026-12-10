# Henry Hub Volatility Playbook

**Three questions a short-term gas trader asks every week, tested on 20 years of NYMEX Henry Hub futures and options data (2007–2026).**

1. **The Thursday report.** How much volatility does the weekly EIA storage report add, and is that effect still there?
2. **Seasonal volatility risk premium.** Are gas options overpriced? Can you earn money by selling volatility outside winter?
3. **Call skew.** In gas, upside calls usually cost more than downside puts. Does an unusually steep skew tell you anything about the next month?

All three questions are answered with daily data only: front- and second-month futures, plus the 30-day implied-volatility smile at seven moneyness points. Every trading rule uses only information that was available on the day the trade is entered.

![overview](figures/00_overview.png)

---

## Key findings

| | Result |
|---|---|
| **Thursday effect** | Across 857 clean weeks, Thursday's high-low range is **1.13×** that of the other days in the same week (t = 9.0). The effect has **faded**: 1.25× in 2007–14, 1.09× in 2015–20, **1.02× in 2021–26**, where it is no longer significant. |
| **Event-vol crush** | 30d ATM implied vol falls by **0.69 vol pts** on an average Thursday, while it rises on Mondays, Wednesdays and Fridays. The market still prices the report, then releases the premium once the number is out. |
| **Seasonal premium** | Implied vol exceeds the volatility that follows in most months. In winter the opposite is true: realised vol is above implied in **December–January** (January: 72% realised vs 55% implied, on average). |
| **Short variance** | Always selling 1-month variance **loses money** (−3.8 vol pts/trade, Sharpe −0.48). Large expiry squeezes dominate the result: Jan-2026, Jan-2022 and Nov-2018. August is the one month that is significant on its own (+6.3 vol pts, t = 3.7). |
| **Out-of-sample seasonal filter** | Skipping months that lost money in past years brings the strategy to roughly zero (Sharpe 0.07) and **cuts the maximum drawdown by 86%**. The edge comes from avoiding risk, not from collecting premium. |
| **Call skew** | A steeper-than-usual call skew predicts **higher realised vol** and **worse short-variance P&L** (t = −2.4). Adding a "stay flat when skew is high" filter cuts the drawdown roughly in half and kept the strategy flat in 2022. |
| **Today** (13 Nov 2026) | Call skew is at **+11.8 vol pts** (110% vs 90% strike). That is in the 94th percentile of all days and the 80th percentile of past Novembers. Historically, this reading is a signal to stay out of short volatility. |

---

## 1. The Thursday EIA storage report

The EIA publishes US storage data on Thursdays at 10:30 ET, before the 14:30 ET settlement. Volatility regimes change a lot over 20 years, so each Thursday is compared with **the other days of the same week**. This removes the regime without needing a model. Weeks with a federal holiday from Monday to Thursday are excluded, because the release often moves in those weeks.

![thursday](figures/01_eia_thursday_by_year.png)

| Period | Thursday / other days (range) | 95% CI |
|---|---|---|
| 2007–14 | 1.25× | 1.20–1.31 |
| 2015–20 | 1.09× | 1.04–1.14 |
| 2021–26 | 1.02× | 0.97–1.07 |

The report used to be the main event of the week. Today, a Thursday looks much like any other day. One plausible reading is that the market now forecasts storage much better, through pipeline-flow data, analyst surveys and models, so the surprise on the day has shrunk. Implied vol still drops on Thursdays, which means option prices continue to carry an event premium:

![iv by weekday](figures/02_iv_change_by_weekday.png)

*(The Monday rise is mostly a weekend effect: constant-maturity implied vol is quoted on calendar days.)*

## 2. Seasonal volatility risk premium

**The trade:** on the first trading day of each month, sell a 1-month variance swap on front-month NG. The strike is 30d ATM implied vol and the position is held for 21 trading days. P&L is measured in vega-notional vol points, (K² − RV²)/2K, net of a 1 vol point cost. Because realised variance is squared, spikes cost more than proportionally. This is the real risk of being short gas volatility.

![iv vs rv](figures/03_seasonal_iv_vs_rv.png)
![pnl by month](figures/04_short_var_pnl_by_month.png)

| Strategy | Trades | Mean / trade | Hit rate | Sharpe | Max DD | Worst trade | 2022 |
|---|---|---|---|---|---|---|---|
| Always short | 238 | −3.8 | 55% | −0.48 | −1,096 | −297 | −295 |
| Skip Dec–Jan *(hindsight)* | 199 | −0.4 | 58% | −0.09 | −289 | −141 | −81 |
| **Seasonal filter, out-of-sample** | 158 | **+0.3** | 59% | **0.07** | **−157** | −50 | −56 |

The out-of-sample filter trades calendar month *m* only if past completed trades in month *m* made money on average. It needs at least 5 past observations before it can skip a month.

![cumulative](figures/05_short_var_cumulative.png)

**Takeaway.** The median month is profitable (+0.8 vol pts), but the mean is negative. This is a classic short-gamma profile: small gains most months and rare, very large losses. In gas, those losses come from cold snaps in winter, especially in the final week of the expiring contract. Rolling 5 days before expiry reduces the losses (mean −1.5) but does not remove them. The useful result is the **risk map**: when not to be short gas volatility.

The curve explains part of the seasonality. Contango builds into autumn because the market pays to store gas, and winter turns into backwardation:

![curve](figures/06_curve_slope_by_month.png)

## 3. Call skew as a signal

`skew = (IV 110% − IV 90%) / IV ATM`. Gas has an inverted smile in winter, because the tail risk is a price spike, not a crash.

![skew by month](figures/07_skew_by_month.png)

Raw skew is seasonal, and so is volatility, so a raw signal would only rediscover winter. The signal used here is the **seasonal anomaly**: today's skew minus the average skew of the same calendar month in *previous* years. Observations are taken once a month, so the 21-day outcomes do not overlap.

![quintiles](figures/08_skew_quintiles.png)

| Effect of a 1 s.d. higher skew anomaly on the next 21 days | Slope | t-stat |
|---|---|---|
| Maximum upside move | +1.1 % | 2.0 |
| Realised vol | +2.7 vol pts | 1.9 |
| Short-variance P&L | −2.7 vol pts | −2.4 |
| Price return | +1.0 % | 1.4 |

Skew contains real information about upcoming risk. It tells you more about **how much** the price will move than about **where** it will go. Used as a filter on top of the seasonal rule, with a threshold of 0 chosen in advance and not fitted:

![skew filter](figures/09_skew_filter_cumulative.png)

| From 2010 | Trades | Mean / trade | Max DD | 2022 |
|---|---|---|---|---|
| Seasonal filter | 122 | −0.45 | −157 | −56 |
| Seasonal + skew filter | 60 | +0.47 | −85 | +5 |

---

## What did not work, and limitations

- **No standalone edge in selling gas volatility.** None of the rules has a Sharpe ratio that would survive real costs and capital limits. The value of the work is in sizing and timing risk, not in a strategy to deploy as it stands.
- **The Thursday effect in close-to-close returns is weaker than in ranges.** The variance ratio is 1.16×, with a 95% CI of 0.93–1.51. The high-low range is a more efficient volatility estimator, and part of the report's move reverses within the same day.
- **Roll handling changes the conclusions.** Generic NG1 jumps by up to 64% on roll days. Without the adjustment, the average premium flips sign (−2.9 vs +0.1 vol pts). The roll calendar follows the NYMEX rule (expiry on the 3rd-to-last business day) and was checked against the data. On days when the two contracts are far apart, the series behaves like a roll 83% of the time, against 15% on other days.
- **The strike is a proxy.** 30d ATM implied vol stands in for the variance-swap strike. A model-free strike built from the full smile would likely be higher in winter, when the skew is steep, which would make short variance look slightly better in those months.
- **Small samples per calendar month.** There are 20 observations for each month, and the January results are driven by two events.
- **US gas only.** The natural next step is TTF. Its drivers are different (LNG, Norwegian flows, storage regulation), and 2022 was a very different regime there.

## Next steps

- Build the same three modules for **TTF**. The code takes any futures sheet with the same layout (`--sheet`).
- Use a **weather-forecast revision** signal (heating-degree days) as an explanatory variable for the winter premium.
- Replace the ATM strike with a **model-free variance strike** computed from the seven smile points.

---

## Run it

```bash
pip install -r requirements.txt
python run_all.py --data data/BBG_Download_Blocco1.xlsx --sheet NatGas
```

This writes all figures to `figures/`, every number quoted here to `results/summary.json`, and the trade list to `results/short_var_trades.csv`.

```
src/hhvol/
  data.py    loading, NYMEX roll calendar, roll-adjusted returns, realised vol
  eia.py     Thursday report: same-week ratios, holiday filter, bootstrap, IV by weekday
  vrp.py     seasonal premium, short-variance backtest, out-of-sample filter
  skew.py    seasonal skew anomaly, quintiles, regressions, combined filter
  style.py   shared chart style
```

**Data.** Bloomberg daily data (NG1/NG2 COMB Comdty, NG implied-vol surface). The raw data is not included in this repository because of Bloomberg's licence. `data/README.md` lists the tickers and the sheet layout needed to rebuild it.

---
*Paolo Mastrogiacomo, EDHEC Business School*
