"""Load Bloomberg futures sheets and build a roll-adjusted front-month series.

Sheet layout (one sheet per market, as exported with BDH formulas):
    cols 0-5   : generic 1st contract  -> date, PX_SETTLE, PX_OPEN, PX_HIGH, PX_LOW, PX_VOLUME
    cols 8-9   : generic 2nd contract  -> date, PX_SETTLE
    cols 11-20 : implied vol surface   -> date + 9 fields (30d ATM, 1st/2nd month ATM,
                                          30d at 90/95/97.5/102.5/105/110% moneyness)
Each block has its own date column, so blocks are joined on date, never on row.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

VOL_COLS = ["iv_atm", "iv_m1", "iv_m2", "iv_90", "iv_95", "iv_975",
            "iv_1025", "iv_105", "iv_110"]


def _block(raw: pd.DataFrame, cols: list[int], names: list[str]) -> pd.DataFrame:
    b = raw.iloc[2:, cols].copy()
    b.columns = ["date"] + names
    b["date"] = pd.to_datetime(b["date"], errors="coerce")
    b = b.dropna(subset=["date"]).set_index("date")
    return b.apply(pd.to_numeric, errors="coerce").sort_index()


def load_sheet(path: str | Path, sheet: str = "NatGas") -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    f1 = _block(raw, [0, 1, 2, 3, 4, 5], ["f1", "open", "high", "low", "volume"])
    f2 = _block(raw, [8, 9], ["f2"])
    vol = _block(raw, list(range(11, 21)), VOL_COLS)
    df = f1.join(f2, how="outer").join(vol, how="outer")
    # keep only days with a front-month settlement
    return df.dropna(subset=["f1"])


def nymex_ng_roll_days(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """First trading day on which generic NG1 points to the next contract.

    NYMEX Henry Hub futures stop trading 3 business days before the first
    calendar day of the delivery month, i.e. on the 3rd-to-last trading day of
    the prior month. The generic series rolls on the following trading day.
    The data's own trading days are used as the business-day calendar, so
    exchange holidays are handled automatically.
    """
    s = pd.Series(index, index=index)
    by_month = s.groupby([index.year, index.month])
    rolls = []
    for _, days in by_month:
        if len(days) >= 3:
            rolls.append(days.iloc[-2])  # day after the 3rd-to-last
    return pd.DatetimeIndex(rolls)


def add_returns(df: pd.DataFrame) -> pd.DataFrame:
    """Add roll-adjusted daily log returns of the front month.

    On a roll day the naive return f1_t / f1_{t-1} compares two different
    contracts. The correct P&L of holding the front month is f1_t / f2_{t-1}
    (yesterday's 2nd contract is today's 1st).
    """
    df = df.copy()
    rolls = nymex_ng_roll_days(df.index)
    df["is_roll"] = df.index.isin(rolls)
    naive = np.log(df["f1"] / df["f1"].shift(1))
    rolled = np.log(df["f1"] / df["f2"].shift(1))
    df["ret_naive"] = naive
    df["ret"] = np.where(df["is_roll"], rolled, naive)
    # Robustness: roll 5 trading days early, i.e. never hold the contract in
    # its last week, when expiry squeezes happen (Jan-2022, Jan-2026).
    pos = np.flatnonzero(df["is_roll"].values)
    early = np.zeros(len(df), dtype=bool)
    for p in pos:
        early[max(p - 5, 0):p] = True
    df["ret_early"] = np.where(early, np.log(df["f2"] / df["f2"].shift(1)), df["ret"])
    # Parkinson-style daily range (log high/low), in %
    df["range"] = np.log(df["high"] / df["low"]) * 100
    df["skew"] = df["iv_110"] - df["iv_90"]
    df["skew_norm"] = df["skew"] / df["iv_atm"]
    df["slope"] = (df["f2"] / df["f1"] - 1) * 100
    return df


def roll_check(df: pd.DataFrame, min_gap: float = 0.04) -> dict:
    """Sanity check of the roll calendar.

    On a true roll day f1_t should be closer to f2_{t-1} than to f1_{t-1}.
    The test is only informative when the two contracts were far apart the
    day before (|f2/f1 - 1| > min_gap); otherwise daily noise dominates.
    The same rate on all other days is the base rate to compare against.
    """
    d_new = (df["f1"] - df["f2"].shift(1)).abs()
    d_old = (df["f1"] - df["f1"].shift(1)).abs()
    wide = ((df["f2"] / df["f1"] - 1).abs().shift(1) > min_gap)
    on = wide & df["is_roll"]
    off = wide & ~df["is_roll"]
    return {
        "roll_days": int(df["is_roll"].sum()),
        "wide_spread_roll_days": int(on.sum()),
        "match_rate_roll_days": float((d_new[on] < d_old[on]).mean()),
        "match_rate_other_days": float((d_new[off] < d_old[off]).mean()),
        "max_naive_roll_jump_pct": float(df.loc[df["is_roll"], "ret_naive"].abs().max() * 100),
    }


def forward_realized_vol(ret: pd.Series, h: int = 21) -> pd.Series:
    """Annualised realised vol (in %) over the next h trading days, t+1..t+h.

    Uses the root mean square of returns (zero-mean), the convention of a
    variance swap payoff.
    """
    sq = (ret ** 2)
    fwd = sq[::-1].rolling(h, min_periods=h).mean()[::-1].shift(-1)
    return np.sqrt(fwd * 252) * 100
