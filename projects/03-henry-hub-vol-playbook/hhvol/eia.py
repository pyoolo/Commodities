"""Module 1 - the Thursday EIA storage report.

The EIA Weekly Natural Gas Storage Report is published on Thursdays at
10:30 ET, before the NYMEX settlement (14:30 ET), so its surprise is inside
the Thursday settle-to-settle return and the Thursday high-low range.

Volatility regimes change a lot over 20 years, so Thursday is compared with
the *other days of the same week*: ratio_w = range_Thu / mean(range Mon-Wed, Fri).
That controls for the level of volatility without any model.
Weeks with a US federal holiday Monday-Thursday are dropped, because the
report is often moved to another day in those weeks.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy import stats

from . import style as S


def weekly_ratios(df: pd.DataFrame, col: str = "range") -> pd.DataFrame:
    d = df[[col]].dropna().copy()
    d["dow"] = d.index.dayofweek
    d["week"] = d.index.to_period("W-SUN")
    hol = USFederalHolidayCalendar().holidays(d.index.min(), d.index.max())
    hol = hol[hol.dayofweek <= 3]
    bad_weeks = set(hol.to_period("W-SUN"))
    rows = []
    for wk, g in d.groupby("week"):
        if wk in bad_weeks or 3 not in g["dow"].values:
            continue
        others = g.loc[g["dow"] != 3, col]
        if len(others) < 3 or others.mean() <= 0:
            continue
        thu = g.loc[g["dow"] == 3, col].iloc[0]
        rows.append({"week": wk.start_time, "thu": thu, "others": others.mean(),
                     "ratio": thu / others.mean()})
    out = pd.DataFrame(rows).set_index("week")
    out["log_ratio"] = np.log(out["ratio"].clip(lower=1e-6))
    return out


def summarise(w: pd.DataFrame) -> dict:
    t, p = stats.ttest_1samp(w["log_ratio"], 0.0)
    return {
        "weeks": int(len(w)),
        "geo_mean_ratio": float(np.exp(w["log_ratio"].mean())),
        "share_weeks_thu_bigger": float((w["ratio"] > 1).mean()),
        "t_stat": float(t), "p_value": float(p),
    }


def by_bucket(w: pd.DataFrame, key) -> pd.DataFrame:
    g = w.groupby(key, observed=False)["log_ratio"]
    res = pd.DataFrame({"geo_mean_ratio": np.exp(g.mean()), "weeks": g.size(),
                        "se": g.std() / np.sqrt(g.size())})
    res["lo"] = np.exp(g.mean() - 1.96 * res["se"])
    res["hi"] = np.exp(g.mean() + 1.96 * res["se"])
    return res.drop(columns="se")


def variance_ratio(df: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    """Thursday share of close-to-close variance, as a ratio to other days.
    Pooled mean of squared returns (Thu) / (other days). A geometric mean of
    |return| ratios is not usable here: a near-zero |return| on one day sends
    its log to minus infinity. CI from a bootstrap over weeks."""
    d = df[["ret"]].dropna().copy()
    d["sq"] = d["ret"] ** 2
    d["thu"] = d.index.dayofweek == 3
    d["week"] = d.index.to_period("W-SUN")
    wk = d.groupby(["week", "thu"])["sq"].agg(["sum", "count"]).unstack("thu").dropna()
    def ratio(w):
        return (w[("sum", True)].sum() / w[("count", True)].sum()) / \
               (w[("sum", False)].sum() / w[("count", False)].sum())
    rng = np.random.default_rng(seed)
    boots = [ratio(wk.iloc[rng.integers(0, len(wk), len(wk))]) for _ in range(n_boot)]
    return {"ratio": float(ratio(wk)), "lo": float(np.percentile(boots, 2.5)),
            "hi": float(np.percentile(boots, 97.5)), "weeks": int(len(wk))}


def iv_change_by_weekday(df: pd.DataFrame) -> pd.Series:
    """Average daily change in 30d ATM implied vol, by weekday (vol points).
    An event that gets priced in should push IV up before Thursday and
    release it on Thursday (the 'event-vol crush')."""
    d = df["iv_atm"].diff()
    return d.groupby(df.index.dayofweek).mean().rename(index=dict(enumerate(
        ["Mon", "Tue", "Wed", "Thu", "Fri"])))


def run(df: pd.DataFrame, outdir) -> dict:
    S.apply()
    w = weekly_ratios(df, "range")
    res = {"range": summarise(w), "return_variance_ratio": variance_ratio(df)}
    res["return_variance_ratio_by_era"] = {
        lab: variance_ratio(df.loc[a:b]) for lab, (a, b) in
        {"2007-14": ("2007", "2014"), "2015-20": ("2015", "2020"),
         "2021-26": ("2021", "2026")}.items()}

    # raw weekday averages (for the README table)
    d = df.dropna(subset=["range"])
    res["range_by_weekday"] = d["range"].groupby(d.index.dayofweek).mean().round(2).tolist()

    yearly = by_bucket(w, w.index.year)
    era = by_bucket(w, pd.cut(w.index.year, [2006, 2014, 2020, 2026],
                              labels=["2007-14", "2015-20", "2021-26"]))
    season = by_bucket(w, np.where(w.index.month.isin([11, 12, 1, 2, 3]),
                                   "Withdrawal (Nov-Mar)", "Injection (Apr-Oct)"))
    res["era"] = era.round(3).to_dict(orient="index")
    res["season"] = season.round(3).to_dict(orient="index")
    res["iv_change_by_weekday"] = iv_change_by_weekday(df).round(3).to_dict()

    # Figure: Thursday premium per year with 95% CI
    fig, ax = S.plt.subplots(figsize=(8, 3.6))
    x = yearly.index.values
    ax.axhline(1, color=S.GREY, lw=1)
    ax.vlines(x, yearly["lo"], yearly["hi"], color=S.BLUE, alpha=0.35, lw=3)
    ax.plot(x, yearly["geo_mean_ratio"], "o", color=S.BLUE, ms=7)
    roll = np.exp(w["log_ratio"].rolling(156, min_periods=104).mean())
    ax.plot(roll.index.year + roll.index.dayofyear / 366, roll.values,
            color=S.ORANGE, lw=2, label="3-year rolling")
    ax.set_title("Henry Hub: Thursday daily range vs same-week other days")
    ax.set_ylabel("Thursday / other days (x)")
    ax.legend(loc="upper right")
    ax.xaxis.set_major_locator(S.mpl.ticker.MaxNLocator(integer=True))
    S.note(ax, "Dots: yearly geometric mean, bars: 95% CI. Front-month NG, log(high/low). "
               "Holiday weeks excluded.")
    S.save(fig, f"{outdir}/01_eia_thursday_by_year.png")

    # Figure: IV change by weekday
    iv = iv_change_by_weekday(df)
    fig, ax = S.plt.subplots(figsize=(6, 3.2))
    ax.bar(iv.index, iv.values, color=[S.ORANGE if v < 0 else S.BLUE for v in iv.values],
           width=0.6)
    ax.axhline(0, color=S.GREY, lw=1)
    ax.set_title("Average daily change in 30d ATM implied vol, by weekday")
    ax.set_ylabel("vol points")
    S.note(ax, "Henry Hub options, 2007-2026.")
    S.save(fig, f"{outdir}/02_iv_change_by_weekday.png")
    return res
