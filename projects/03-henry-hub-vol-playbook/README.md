# 03 — Henry Hub Volatility Playbook

**Does the Thursday EIA storage report, the seasonal volatility risk premium or the call skew give a short-term gas trader a usable edge in Henry Hub volatility?**

---

## Why it matters

Selling options is the default way to earn the volatility risk premium, and in gas it is also the way to blow up: the premium is collected in small amounts most months and given back in a cold snap. A gas options desk needs to know three things before it is short vol: which days carry event risk, which months the premium actually pays, and what the smile says about the next month. This project answers those three questions on 20 years of NYMEX Henry Hub data.

It is the gas-specific companion to the EDHEC thesis, [*Harvesting the Commodity Volatility Premium*](https://github.com/pyoolo/EDHEC-Financial-Engineering/tree/main/Research-Thesis), which tests timing rules for short variance across commodities, rates and credit. The thesis gives the cross-asset picture; this project goes into what is particular to gas: the weekly storage report, the heating-season calendar and an upside call skew. Both use the same contract calendar, roll convention and variance strike, from [`commodities_core`](../../commodities_core).

![overview](outputs/00_overview.png)

## The problem

Three questions, each answered with daily data only (front and second-month futures, and the 30-day implied-volatility smile at seven moneyness points), and with every trading rule using only information available on the day the trade is entered.

1. **The Thursday report.** The EIA publishes US storage data on Thursdays at 10:30 ET, before the 14:30 ET settlement. How much volatility does it add, and is the effect still there?
2. **Seasonal volatility risk premium.** Is implied vol above the volatility that follows? Does selling one-month variance pay, and in which months?
3. **Call skew.** In gas, upside calls usually trade above downside puts. Does an unusually steep skew say anything about the next month?

## The method

**Roll.** Generic NG1 jumps by up to 64% on roll days, so returns are computed on the contract actually held. The position leaves the front contract **5 trading days before its last trading day** (the thesis convention), which keeps it out of the expiry week, when the largest squeezes happen. NYMEX NG stops trading on the third-to-last business day of the month before delivery; the calendar is built on the data's own trading days, so exchange holidays need no table. On days when the two contracts were far apart, the series behaves like a roll 84% of the time on the 238 calendar roll days, against 15% on other days, which confirms the calendar. Holding the front contract to expiry is reported as a robustness check.

**Thursday effect.** Volatility regimes change a lot over 20 years, so each Thursday is compared with **the other days of the same week**: the ratio of the Thursday high-low range to the average range of the other days. This removes the regime without a model. Weeks with a US federal holiday from Monday to Thursday are excluded, because the release often moves in those weeks.

**Short variance.** On the first trading day of each month, sell a one-month variance swap on the front month, held for 21 trading days. P&L is in vega-notional vol points, (K² − RV²)/2K, net of a 1 vol point cost: because realised variance is squared, a spike costs more than proportionally. The strike K is the **model-free variance strike** integrated over the 30-day smile (Britten-Jones and Neuberger, 2000), as in the thesis; 30-day ATM implied vol is the robustness check. Over the sample the smile strike averages 0.48 vol points above ATM, ranging by entry month from 0.20 (August) to 0.71 (March).

**Seasonal filter, out-of-sample.** Trade calendar month *m* only if past *completed* trades in month *m* made money on average, with at least 5 past observations before a month can be skipped.

**Skew signal.** `skew = (IV 110% − IV 90%) / IV ATM`. Raw skew is seasonal, and so is volatility, so a raw signal would only rediscover winter. The signal is the **seasonal anomaly**: today's skew minus the average skew of the same calendar month in *previous* years. Observations are monthly, so the 21-day outcomes do not overlap. As a filter it uses a threshold of 0, chosen in advance and not fitted.

## Results

### Key findings

| | Result |
|---|---|
| **Thursday effect** | Across 857 clean weeks, Thursday's high-low range is **1.13×** that of the other days in the same week (t = 9.0). The effect has **faded**: 1.25× in 2007–14, 1.09× in 2015–20, **1.02× in 2021–26**, where it is no longer significant. |
| **Event-vol crush** | 30d ATM implied vol falls by **0.69 vol pts** on an average Thursday, while it rises on Mondays, Wednesdays and Fridays. The market still prices the report, then releases the premium once the number is out. |
| **Seasonal premium** | The variance strike exceeds the volatility that follows in most months. In winter the opposite is true: realised vol is above the strike in **December–January** (January: 66% realised vs 55% strike, on average). |
| **Short variance** | Always selling one-month variance **loses money** (−1.0 vol pts/trade, Sharpe −0.17). Large squeezes dominate the result: the three worst trades are Jan-2026, Nov-2018 and Jan-2022. August (+6.9 vol pts, t = 3.9) and October (+4.6, t = 3.3) are significant on their own. |
| **Out-of-sample seasonal filter** | Skipping months that lost money in past years brings the strategy to roughly zero (Sharpe 0.09) and **cuts the maximum drawdown by about half** (−260 vs −529). The edge comes from avoiding risk, not from collecting premium. |
| **Call skew** | A steeper-than-usual call skew predicts **higher realised vol** and **worse short-variance P&L** (t = −2.6). Adding a "stay flat when skew is high" filter cuts the drawdown by about four fifths and kept the strategy positive in 2022. |
| **Today** (13 Nov 2026) | Call skew is at **+11.8 vol pts** (110% vs 90% strike). That is in the 94th percentile of all days and the 80th percentile of past Novembers. Historically, this reading is a signal to stay out of short volatility. |

### 1. The Thursday EIA storage report

![thursday](outputs/01_eia_thursday_by_year.png)

| Period | Thursday / other days (range) | 95% CI |
|---|---|---|
| 2007–14 | 1.25× | 1.20–1.31 |
| 2015–20 | 1.09× | 1.04–1.14 |
| 2021–26 | 1.02× | 0.97–1.07 |

The report used to be the main event of the week. Today, a Thursday looks much like any other day. One plausible reading is that the market now forecasts storage much better, through pipeline-flow data, analyst surveys and models, so the surprise on the day has shrunk. Implied vol still drops on Thursdays, which means option prices continue to carry an event premium:

![iv by weekday](outputs/02_iv_change_by_weekday.png)

*(The Monday rise is mostly a weekend effect: constant-maturity implied vol is quoted on calendar days.)*

### 2. Seasonal volatility risk premium

![iv vs rv](outputs/03_seasonal_iv_vs_rv.png)
![pnl by month](outputs/04_short_var_pnl_by_month.png)

The benchmark is the unconditional trade, always short. The hindsight rule is shown only as a ceiling.

| Strategy | Trades | Mean / trade | Hit rate | Sharpe | Max DD | Worst trade | 2022 |
|---|---|---|---|---|---|---|---|
| Always short (benchmark) | 238 | −1.03 | 61% | −0.17 | −529 | −225 | −139 |
| Skip Dec–Jan *(hindsight)* | 199 | +1.26 | 64% | 0.29 | −220 | −135 | −72 |
| **Seasonal filter, out-of-sample** | 185 | **+0.42** | 62% | **0.09** | **−260** | −135 | −86 |

![cumulative](outputs/05_short_var_cumulative.png)

**Takeaway.** The median month is profitable (+2.6 vol pts), but the mean is negative. This is a classic short-gamma profile: small gains most months and rare, very large losses. In gas, those losses come from cold snaps in winter. The useful result is the **risk map**: when not to be short gas volatility.

The curve explains part of the seasonality. Contango builds into autumn because the market pays to store gas, and winter turns into backwardation:

![curve](outputs/06_curve_slope_by_month.png)

**Robustness.** The conclusions hold under the alternative roll and strike; the levels move.

| Specification | Always short: mean / Sharpe / max DD | Seasonal filter (OOS): mean / Sharpe / max DD | January mean |
|---|---|---|---|
| **Roll 5 days before expiry, smile strike (main)** | −1.03 / −0.17 / −529 | +0.42 / 0.09 / −260 | −21.3 |
| Roll at expiry, smile strike | −3.27 / −0.41 / −998 | +0.61 / 0.16 / −147 | −33.7 |
| Roll 5 days before expiry, ATM strike | −1.54 / −0.25 / −622 | +0.06 / 0.01 / −244 | −21.9 |
| Roll at expiry, ATM strike | −3.79 / −0.48 / −1,096 | +0.26 / 0.07 / −157 | −34.4 |

Leaving the expiry week cuts the average loss of the unconditional trade by about two thirds, because the worst squeezes happen in the last days of the expiring contract. It does not remove them: the January 2026 trade still loses 225 vol points.

### 3. Call skew as a signal

Gas has an inverted smile in winter, because the tail risk is a price spike, not a crash.

![skew by month](outputs/07_skew_by_month.png)
![quintiles](outputs/08_skew_quintiles.png)

| Effect of a 1 s.d. higher skew anomaly on the next 21 days | Slope | t-stat |
|---|---|---|
| Maximum upside move | +1.0 % | 1.9 |
| Realised vol | +2.4 vol pts | 1.8 |
| Short-variance P&L | −2.7 vol pts | −2.6 |
| Price return | +1.0 % | 1.3 |

Skew contains real information about upcoming risk. It tells you more about **how much** the price will move than about **where** it will go. Used as a filter on top of the seasonal rule:

![skew filter](outputs/09_skew_filter_cumulative.png)

| From 2010 | Trades | Mean / trade | Sharpe | Max DD | 2022 |
|---|---|---|---|---|---|
| Seasonal filter | 149 | −0.46 | −0.09 | −260 | −86 |
| Seasonal + skew filter | 76 | +2.21 | 0.55 | −50 | +9 |

## Limitations

- **No standalone edge in selling gas volatility.** None of the rules has a Sharpe ratio that would survive real costs and capital limits. The value of the work is in sizing and timing risk, not in a strategy to deploy as it stands.
- **The Thursday effect in close-to-close returns is weaker than in ranges.** The variance ratio is 1.07×, with a 95% CI of 0.93–1.23. The high-low range is a more efficient volatility estimator, and part of the report's move reverses within the same day.
- **Roll handling changes the conclusions.** Without the roll adjustment the average daily premium of ATM implied over subsequent realised vol flips sign (−2.9 vs +1.8 vol pts), and the choice between rolling at expiry and 5 days before it moves the average loss of the unconditional trade from −3.3 to −1.0 vol pts (see the robustness table).
- **The smile is truncated.** The variance strike integrates over seven points between 90% and 110% moneyness and holds the smile flat beyond them, so it misses the far tails. When the call wing is steep, in winter, it is still a lower bound on the true model-free strike.
- **Small samples per calendar month.** There are 19 or 20 observations for each month, and the January results are driven by a few events.
- **US gas only.** The natural next step is TTF. Its drivers are different (LNG, Norwegian flows, storage regulation), and 2022 was a very different regime there.

## Next steps

- Build the same three modules for **TTF**. The code takes any futures sheet with the same layout (`--sheet`); the contract calendar needs an ICE Endex rule in `commodities_core.contracts`.
- Use a **weather-forecast revision** signal (heating-degree days) as an explanatory variable for the winter premium.

## Reproduce

Needs the licensed Bloomberg workbook (layout in [`data/README.md`](data/README.md)), so it runs locally only.

```bash
pip install -e ".[dev]"                         # from the repository root
export HHVOL_DATA=/path/to/BBG_Download_Blocco1.xlsx
cd projects/03-henry-hub-vol-playbook
python run_analysis.py                          # figures, summary.json, trade list -> outputs/
pytest tests/ -v                                # synthetic data, no Bloomberg needed
```

`outputs/summary.json` holds every number quoted above.

```
hhvol/
  data.py    loading, NG calendar and roll-adjusted returns (via commodities_core), variance strike
  eia.py     Thursday report: same-week ratios, holiday filter, bootstrap, IV by weekday
  vrp.py     variance-swap payoff, seasonal premium, short-variance backtest, out-of-sample filter
  skew.py    seasonal skew anomaly, quintiles, regressions, combined filter
  style.py   shared chart style
```

## References

Britten-Jones, M. and Neuberger, A. (2000). *Option prices, implied price processes, and stochastic volatility.* Journal of Finance 55(2), 839–866.
