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

from commodities_core.contracts import contract_calendar, generic_roll_days
from commodities_core.implied_variance import smile_variance
from commodities_core.rolls import ROLL_DAYS_BEFORE_EXPIRY, front_returns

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


SMILE_MONEYNESS = {"iv_90": 0.90, "iv_95": 0.95, "iv_975": 0.975, "iv_atm": 1.0,
                   "iv_1025": 1.025, "iv_105": 1.05, "iv_110": 1.10}


def ng_calendar(index: pd.DatetimeIndex) -> pd.DataFrame:
    """NYMEX Henry Hub contract calendar on the data's own trading days.

    NG stops trading 3 business days before the first calendar day of the
    delivery month, i.e. on the third-to-last trading day of the prior month;
    the generic NG1 rolls on the next trading day (the second-to-last of the
    month). The rule lives in :mod:`commodities_core.contracts`, shared with
    the EDHEC thesis.
    """
    return contract_calendar("NG", index)


def add_returns(df: pd.DataFrame, roll_days: int = ROLL_DAYS_BEFORE_EXPIRY) -> pd.DataFrame:
    """Add roll-adjusted daily log returns of the front month.

    Main specification (``ret``): the thesis convention, leaving the front
    contract ``roll_days`` (5) trading days before its last trading day, so
    the position is never in the expiry week, when squeezes happen
    (Jan-2022, Jan-2026). Robustness (``ret_expiry``): hold the front
    contract up to expiry and roll with the generic. ``ret_naive`` ignores
    the roll altogether and is kept only to show what that costs.

    On the generic roll day the naive return f1_t / f1_{t-1} compares two
    different contracts; the correct P&L is f1_t / f2_{t-1}.
    """
    df = df.copy()
    cal = ng_calendar(df.index)
    main = front_returns(df, cal, roll_days=roll_days).reindex(df.index)
    expiry = front_returns(df, cal, roll_days=0).reindex(df.index)
    df["is_roll"] = df.index.isin(generic_roll_days(cal, df.index))
    df["ret_naive"] = np.log(df["f1"] / df["f1"].shift(1))
    df["ret"] = main["ret"]
    df["ret_expiry"] = expiry["ret"]
    # Parkinson-style daily range (log high/low), in %
    df["range"] = np.log(df["high"] / df["low"]) * 100
    df["skew"] = df["iv_110"] - df["iv_90"]
    df["skew_norm"] = df["skew"] / df["iv_atm"]
    df["slope"] = (df["f2"] / df["f1"] - 1) * 100
    return df


def variance_strike(df: pd.DataFrame, dates=None) -> pd.Series:
    """Model-free 30-day variance-swap strike, as a vol in %, from the seven
    smile points (Britten-Jones and Neuberger, 2000), via
    :func:`commodities_core.implied_variance.smile_variance`. Falls back to
    ATM implied vol where the smile is missing.
    """
    d = df if dates is None else df.loc[dates]
    cols = list(SMILE_MONEYNESS)
    var = smile_variance(np.array(list(SMILE_MONEYNESS.values())), d[cols].to_numpy() / 100)
    k = pd.Series(np.sqrt(var) * 100, index=d.index)
    return k.fillna(d["iv_atm"])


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
