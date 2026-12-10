"""Module 3 - the call skew as a signal.

Gas has an 'inverted' smile: in winter, out-of-the-money calls trade above
puts because the tail risk is a price spike, not a crash.
skew_norm = (IV_110% - IV_90%) / IV_ATM.

Skew is strongly seasonal, and so is realised vol, so a raw skew signal would
just rediscover winter. The signal is the *seasonal anomaly*: today's skew minus
the average skew of the same calendar month in previous years only.
Observations are sampled once a month (first trading day) so the 21-day
outcomes do not overlap.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import style as S
from .vrp import H, monthly_trades


def seasonal_anomaly(s: pd.Series) -> pd.Series:
    s = s.dropna()
    past_mean = s.groupby(s.index.month).transform(
        lambda x: x.expanding().mean().shift(1))
    # require at least 3 prior years of the same month: ~60 obs
    count = s.groupby(s.index.month).cumcount()
    return (s - past_mean).where(count >= 60)


def run(df: pd.DataFrame, outdir) -> dict:
    S.apply()
    res = {}
    sk = df["skew_norm"]
    res["skew_by_month"] = sk.groupby(sk.index.month).mean().round(3).tolist()
    anom = seasonal_anomaly(sk)

    tr = monthly_trades(df)
    ret = df["ret"]
    pos = {t: i for i, t in enumerate(df.index)}
    fwd_ret, max_up = [], []
    for t in tr.index:
        w = ret.iloc[pos[t] + 1: pos[t] + 1 + H]
        fwd_ret.append(w.sum() * 100)
        max_up.append(w.cumsum().max() * 100)
    tr["fwd_ret"] = fwd_ret
    tr["max_up"] = max_up
    tr["anom"] = anom.reindex(tr.index)
    x = tr.dropna(subset=["anom"]).copy()
    x["q"] = pd.qcut(x["anom"], 5, labels=["Q1 low", "Q2", "Q3", "Q4", "Q5 high"])
    tab = x.groupby("q", observed=True)[["fwd_ret", "max_up", "rv", "pnl"]].mean()
    tab["n"] = x.groupby("q", observed=True).size()
    res["quintiles"] = tab.round(2).to_dict(orient="index")

    regs = {}
    for y in ["fwd_ret", "max_up", "rv", "pnl"]:
        # standardise the signal so the slope reads as 'per 1 sd of anomaly'
        X = sm.add_constant((x["anom"] - x["anom"].mean()) / x["anom"].std())
        m = sm.OLS(x[y], X).fit(cov_type="HC1")
        regs[y] = {"slope_per_sd": round(float(m.params.iloc[1]), 2),
                   "t": round(float(m.tvalues.iloc[1]), 2), "n": int(m.nobs)}
    res["regressions"] = regs

    # Pre-specified combination: seasonal filter (out-of-sample) + stay flat
    # when call skew is above its own seasonal norm (anomaly > 0). The
    # threshold 0 is not fitted: the anomaly is already measured vs past data.
    from .vrp import oos_seasonal_filter, perf
    seasonal = oos_seasonal_filter(tr)
    calm = (tr["anom"] <= 0) | tr["anom"].isna()
    combo = {"Seasonal filter (out-of-sample)": tr["pnl"].where(seasonal, 0.0),
             "Seasonal + skew filter": tr["pnl"].where(seasonal & calm, 0.0)}
    # compare on the same window, where the skew anomaly exists
    start = x.index.min()
    res["combined_from"] = str(start.date())
    res["combined"] = {k: {kk: round(vv, 2) for kk, vv in perf(v.loc[start:]).items()}
                       for k, v in combo.items()}
    fig, ax = S.plt.subplots(figsize=(8, 3.6))
    for (name, s), c in zip(combo.items(), [S.BLUE, S.AQUA]):
        ax.plot(s.loc[start:].index, s.loc[start:].cumsum(), color=c, label=name)
    ax.axhline(0, color=S.GREY, lw=1)
    ax.set_ylabel("cumulative vol points")
    ax.set_title("Short 1-month variance: adding the call-skew filter")
    ax.legend(loc="lower left")
    S.note(ax, "Both rules use only information available at entry. Net of 1 vol point per trade.")
    S.save(fig, f"{outdir}/09_skew_filter_cumulative.png")

    # Today's reading
    last = sk.dropna().index[-1]
    same_month = sk[sk.index.month == last.month]
    res["today"] = {
        "date": str(last.date()),
        "skew_vol_pts": round(float(df.at[last, "skew"]), 2),
        "skew_norm": round(float(sk.loc[last]), 3),
        "pctile_all_days": round(float((sk.dropna() < sk.loc[last]).mean()), 3),
        "pctile_same_month": round(float((same_month < sk.loc[last]).mean()), 3),
        "anomaly": round(float(anom.loc[last]), 3),
    }

    # Figure: skew seasonality with today's value
    fig, ax = S.plt.subplots(figsize=(8, 3.6))
    m = np.arange(1, 13)
    q = sk.groupby(sk.index.month).quantile([0.1, 0.5, 0.9]).unstack()
    ax.fill_between(m, q[0.1], q[0.9], color=S.BLUE, alpha=0.15, lw=0,
                    label="10th-90th percentile")
    ax.plot(m, q[0.5], "o-", color=S.BLUE, label="Median")
    ax.plot([last.month], [sk.loc[last]], "D", color=S.ORANGE, ms=9,
            label=f"Latest ({last:%d %b %Y})")
    ax.axhline(0, color=S.GREY, lw=1)
    ax.set_xticks(m, S.MONTHS)
    ax.set_ylabel("(IV 110% - IV 90%) / IV ATM")
    ax.set_title("Henry Hub smile: call skew by calendar month")
    ax.legend(loc="upper center", ncol=3)
    S.note(ax, "Positive = upside calls more expensive than downside puts. 30-day options, 2007-2026.")
    S.save(fig, f"{outdir}/07_skew_by_month.png")

    # Figure: quintile outcomes (two panels, one measure each - no dual axis)
    fig, axes = S.plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, col, title in [(axes[0], "max_up", "Max upside in next 21 days, %"),
                           (axes[1], "pnl", "Short 1M variance P&L, vol pts")]:
        v = tab[col]
        ax.bar(range(5), v.values, color=[S.BLUE if a > 0 else S.ORANGE for a in v.values],
               width=0.6)
        ax.axhline(0, color=S.GREY, lw=1)
        ax.set_xticks(range(5), tab.index, fontsize=8.5)
        ax.set_title(title, fontsize=10.5)
    fig.suptitle("Outcomes by quintile of seasonally-adjusted call skew",
                 x=0.06, ha="left", fontweight="bold", fontsize=11.5)
    S.note(axes[0], "Monthly non-overlapping observations. Skew anomaly uses past data only.")
    fig.tight_layout()
    S.save(fig, f"{outdir}/08_skew_quintiles.png")
    return res
