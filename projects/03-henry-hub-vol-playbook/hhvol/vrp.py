"""Module 2 - seasonal volatility risk premium and a short-variance backtest.

Trade: on the first trading day of each month, sell a 1-month variance swap
on front-month Henry Hub, struck at 30d ATM implied vol (a proxy for the
variance-swap strike), held for 21 trading days.

P&L in vega-notional vol points:  (K^2 - RV^2) / (2K)
so a 1 vol point drop in RV at K is ~1 point of P&L, while a spike in RV costs
more than linearly - the true risk of selling variance.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import style as S
from .data import forward_realized_vol

H = 21
COST = 1.0  # vol points per trade (bid/ask + hedging slippage, assumption)


def monthly_trades(df: pd.DataFrame, col: str = "ret") -> pd.DataFrame:
    d = df.dropna(subset=["iv_atm"]).copy()
    entries = d.groupby([d.index.year, d.index.month]).head(1).index
    ret = df[col]
    pos = {t: i for i, t in enumerate(df.index)}
    rows = []
    for t in entries:
        i = pos[t]
        window = ret.iloc[i + 1:i + 1 + H]
        if len(window) < H or window.isna().any():
            continue
        k = df.at[t, "iv_atm"] / 100
        rv = np.sqrt((window ** 2).mean() * 252)
        rows.append({"entry": t, "exit": window.index[-1], "month": t.month,
                     "iv": k * 100, "rv": rv * 100,
                     "pnl": (k ** 2 - rv ** 2) / (2 * k) * 100 - COST})
    return pd.DataFrame(rows).set_index("entry")


def oos_seasonal_filter(tr: pd.DataFrame, min_obs: int = 5) -> pd.Series:
    """Trade month m only if past *completed* trades entered in month m had a
    positive average P&L. Uses only information available at entry."""
    take = []
    for t, row in tr.iterrows():
        past = tr[(tr["exit"] < t) & (tr["month"] == row["month"])]
        take.append(True if len(past) < min_obs else past["pnl"].mean() > 0)
    return pd.Series(take, index=tr.index)


def perf(pnl: pd.Series) -> dict:
    """pnl: one value per month, 0 when flat."""
    cum = pnl.cumsum()
    traded = pnl[pnl != 0]
    return {
        "trades": int((pnl != 0).sum()),
        "mean_per_trade": float(traded.mean()),
        "hit_rate": float((traded > 0).mean()),
        "sharpe_ann": float(pnl.mean() / pnl.std() * np.sqrt(12)),
        "total": float(cum.iloc[-1]),
        "max_drawdown": float((cum - cum.cummax()).min()),
        "worst_trade": float(traded.min()),
        "pnl_2022": float(pnl.loc["2022"].sum()),
    }


def run(df: pd.DataFrame, figdir) -> dict:
    S.apply()
    tr = monthly_trades(df)
    res = {"period": [str(tr.index.min().date()), str(tr.index.max().date())]}

    # Seasonality by entry month
    g = tr.groupby("month")
    seas = pd.DataFrame({"iv": g["iv"].mean(), "rv": g["rv"].mean(),
                         "pnl": g["pnl"].mean(), "n": g.size(),
                         "t": g["pnl"].apply(lambda x: stats.ttest_1samp(x, 0).statistic),
                         "median_pnl": g["pnl"].median()})
    res["seasonal"] = seas.round(2).to_dict(orient="index")

    # Strategies
    always = tr["pnl"]
    insample = tr["pnl"].where(~tr["month"].isin([12, 1]), 0.0)
    oos = tr["pnl"].where(oos_seasonal_filter(tr), 0.0)
    strategies = {"Always short": always,
                  "Skip Dec-Jan (in-sample, look-ahead)": insample,
                  "Seasonal filter (out-of-sample)": oos}
    res["strategies"] = {k: {kk: round(vv, 2) for kk, vv in perf(v).items()}
                         for k, v in strategies.items()}
    res["oos_skipped_months_last_year"] = sorted(
        tr.loc[tr.index.year == tr.index.year.max()].loc[
            ~oos_seasonal_filter(tr).loc[tr.index.year == tr.index.year.max()], "month"].tolist())
    # robustness: no transaction cost, and median instead of mean
    res["always_short_gross_mean"] = float((always + COST).mean())
    res["always_short_median"] = float(always.median())

    # robustness: roll 5 days before expiry
    tr_e = monthly_trades(df, "ret_early")
    res["early_roll"] = {
        "Always short": {k: round(v, 2) for k, v in perf(tr_e["pnl"]).items()},
        "Seasonal filter (out-of-sample)": {k: round(v, 2) for k, v in perf(
            tr_e["pnl"].where(oos_seasonal_filter(tr_e), 0.0)).items()},
        "jan_mean": round(float(tr_e.loc[tr_e.month == 1, "pnl"].mean()), 2),
        "aug_mean": round(float(tr_e.loc[tr_e.month == 8, "pnl"].mean()), 2),
    }

    # daily-level VRP summary (overlapping, descriptive only)
    rv = forward_realized_vol(df["ret"], H)
    v = (df["iv_atm"] - rv).dropna()
    res["daily_vrp_mean"] = float(v.mean())
    res["daily_vrp_share_positive"] = float((v > 0).mean())
    res["naive_returns_vrp_mean"] = float(
        (df["iv_atm"] - forward_realized_vol(df["ret_naive"], H)).dropna().mean())

    # Figure: seasonal IV vs RV
    fig, ax = S.plt.subplots(figsize=(8, 3.6))
    m = np.arange(1, 13)
    ax.plot(m, seas["iv"], "o-", color=S.BLUE, label="Implied (30d ATM, at entry)")
    ax.plot(m, seas["rv"], "o-", color=S.ORANGE, label="Realised (next 21 days)")
    ax.set_xticks(m, S.MONTHS)
    ax.set_ylabel("annualised vol, %")
    ax.set_title("Henry Hub: implied vs subsequently realised vol, by month")
    ax.legend(loc="upper center", ncol=2)
    S.note(ax, f"Monthly non-overlapping windows, {res['period'][0][:4]}-{res['period'][1][:4]}. "
               "Roll-adjusted front-month returns.")
    S.save(fig, f"{figdir}/03_seasonal_iv_vs_rv.png")

    # Figure: P&L by entry month
    fig, ax = S.plt.subplots(figsize=(8, 3.4))
    cols = [S.BLUE if x > 0 else S.ORANGE for x in seas["pnl"]]
    ax.bar(m, seas["pnl"], color=cols, width=0.6)
    ax.axhline(0, color=S.GREY, lw=1)
    for xi, (pn, tt) in enumerate(zip(seas["pnl"], seas["t"]), start=1):
        ax.annotate(f"t={tt:.1f}", (xi, pn), xytext=(0, 4 if pn > 0 else -12),
                    textcoords="offset points", ha="center", fontsize=8, color=S.INK2)
    ax.set_xticks(m, S.MONTHS)
    ax.set_ylabel("vol points per trade")
    ax.set_ylim(seas["pnl"].min() - 6, seas["pnl"].max() + 5)
    ax.set_title("Short 1-month variance: average P&L by entry month")
    S.note(ax, f"Net of {COST:.0f} vol point cost. Strike = 30d ATM implied vol.")
    S.save(fig, f"{figdir}/04_short_var_pnl_by_month.png")

    # Figure: cumulative P&L
    fig, ax = S.plt.subplots(figsize=(8, 3.8))
    for (name, s), c in zip(strategies.items(), [S.GREY, S.AQUA, S.BLUE]):
        ax.plot(s.index, s.cumsum(), color=c, label=name,
                ls="--" if "look-ahead" in name else "-")
    ax.axhline(0, color=S.GREY, lw=1)
    ax.set_ylabel("cumulative vol points")
    ax.set_title("Short 1-month Henry Hub variance: cumulative P&L")
    ax.legend(loc="lower left")
    S.note(ax, "Dashed line uses hindsight to pick the months and is shown only as a ceiling.")
    S.save(fig, f"{figdir}/05_short_var_cumulative.png")

    # Figure: curve slope seasonality (context)
    sl = df["slope"].groupby(df.index.month).mean()
    fig, ax = S.plt.subplots(figsize=(8, 3.2))
    ax.bar(m, sl.values, color=[S.BLUE if x > 0 else S.ORANGE for x in sl.values], width=0.6)
    ax.axhline(0, color=S.GREY, lw=1)
    ax.set_xticks(m, S.MONTHS)
    ax.set_ylabel("NG2 / NG1 - 1, %")
    ax.set_title("Henry Hub curve: 2nd vs 1st contract, average by month")
    S.note(ax, "Positive = contango. Storage carry builds into autumn; winter is backwardated.")
    S.save(fig, f"{figdir}/06_curve_slope_by_month.png")
    res["slope_by_month"] = sl.round(2).tolist()
    tr.to_csv(f"{figdir}/../results/short_var_trades.csv", float_format="%.3f")
    return res
