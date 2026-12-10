"""Tests for contract calendars, roll-adjusted returns and the variance strike.

All on synthetic calendars and prices: no market data needed.
"""

import numpy as np
import pandas as pd
import pytest

from commodities_core.contracts import (
    SPECS,
    calendar_from_file,
    contract_calendar,
    detect_code,
    generic_roll_days,
)
from commodities_core.implied_variance import smile_variance
from commodities_core.rolls import check_calendar, front_returns

DAYS = pd.bdate_range("2019-10-01", "2021-03-31")


def _cal(code, days=DAYS):
    return contract_calendar(code, days)


@pytest.mark.parametrize("code, delivery, last_trade, roll_ref", [
    # WTI May-2020: 25 Apr is a Saturday -> 4 business days before
    ("CL", "2020-05", "2020-04-21", "2020-04-21"),
    # WTI Apr-2020: 25 Mar is a business day -> 3 business days before
    ("CL", "2020-04", "2020-03-20", "2020-03-20"),
    # Natural gas Jan-2021: 3 business days before 1 Jan
    ("NG", "2021-01", "2020-12-29", "2020-12-29"),
    # Gold Dec-2020: third-last business day; first notice 30 Nov
    ("GC", "2020-12", "2020-12-29", "2020-11-30"),
    # Corn Dec-2020: business day before the 15th; first notice 30 Nov
    ("C", "2020-12", "2020-12-14", "2020-11-30"),
])
def test_contract_calendar_rules(code, delivery, last_trade, roll_ref):
    row = _cal(code).loc[pd.Period(delivery, "M")]
    assert row["last_trade"] == pd.Timestamp(last_trade)
    assert row["roll_ref"] == pd.Timestamp(roll_ref)


def test_contract_cycles():
    assert len(_cal("CL").loc["2020"]) == 12
    assert list(_cal("C").loc["2020"].index.month) == [3, 5, 7, 9, 12]


def test_every_spec_has_valid_rules():
    for code in SPECS:
        assert len(contract_calendar(code, DAYS)) > 0, code


def test_ng_generic_rolls_on_second_to_last_trading_day():
    """NG expires on the third-to-last trading day of the month before
    delivery, so the generic NG1 rolls on the second-to-last trading day.
    The test calendar drops a holiday to check the rule counts trading days,
    not calendar days."""
    days = DAYS.drop(pd.Timestamp("2020-11-26"))  # Thanksgiving
    rolls = generic_roll_days(_cal("NG", days), days)
    by_month = pd.Series(days, index=days).groupby([days.year, days.month])
    expected = {g.iloc[-2] for _, g in by_month if len(g) >= 3}
    assert set(rolls) <= expected
    # every complete month before the end of the sample has its roll
    assert len(rolls) == len(expected) - 1  # last month: delivery not yet observed


def test_incomplete_final_month_has_no_roll():
    """A sample that stops mid-month must not invent an expiry in it."""
    days = pd.bdate_range("2020-01-01", "2020-03-16")
    cal = _cal("NG", days)
    assert cal["last_trade"].max() < pd.Timestamp("2020-03-01")


@pytest.mark.parametrize("ticker, code", [("CL1 COMB Comdty", "CL"), ("C 1 Comdty", "C"),
                                          ("GC1 Comdty", "GC"), ("hg1 comdty", "HG")])
def test_detect_code(ticker, code):
    assert detect_code(ticker) == code


def test_calendar_file_french_excel_csv(tmp_path):
    """Semicolon-separated CSV with dd/mm/yyyy dates, as French Excel saves it."""
    f = tmp_path / "GC_calendar.csv"
    f.write_text("Ticker;LAST_TRADEABLE_DT;FUT_NOTICE_FIRST\n"
                 "GCZ0 Comdty;29/12/2020;30/11/2020\n"
                 "GCG1 Comdty;24/02/2021;29/01/2021\n", encoding="utf-8")
    cal = calendar_from_file(f, DAYS)
    assert list(cal["last_trade"]) == [pd.Timestamp("2020-12-29"), pd.Timestamp("2021-02-24")]
    assert list(cal["roll_ref"]) == [pd.Timestamp("2020-11-30"), pd.Timestamp("2021-01-29")]


# --------------------------------------------------------------------- rolls

def _two_contract_prices(days, cal, seed=0):
    """F1/F2 generics: one common random walk times a contract level that
    rises 6-14% per contract, so the generic jumps on every roll while a
    correctly rolled position never does."""
    rng = np.random.default_rng(seed)
    ltd = list(cal["last_trade"])
    n_contracts = len(ltd) + 2
    # 6-14% contango between neighbours, varying, so the F1/F2 spread jumps too
    level = 3.0 * np.cumprod(1 + rng.uniform(0.06, 0.14, n_contracts))
    common = np.exp(np.cumsum(rng.normal(0, 0.01, len(days))))
    noise = np.exp(rng.normal(0, 0.001, (n_contracts, len(days))))
    paths = level[:, None] * common[None, :] * noise
    idx = np.searchsorted(pd.DatetimeIndex(ltd).values, days.values, side="left")
    f1 = paths[idx, np.arange(len(days))]
    f2 = paths[idx + 1, np.arange(len(days))]
    return pd.DataFrame({"f1": f1, "f2": f2}, index=days)


@pytest.fixture
def ng_prices():
    cal = _cal("NG")
    return _two_contract_prices(DAYS, cal), cal


def test_roll_day_return_uses_yesterdays_second_contract(ng_prices):
    df, cal = ng_prices
    fr = front_returns(df, cal, roll_days=0)
    roll_days = fr.index[fr["generic_roll"]]
    assert len(roll_days) > 0
    for t in roll_days:
        prev = df.index[df.index.get_loc(t) - 1]
        assert fr.at[t, "ret"] == pytest.approx(np.log(df.at[t, "f1"] / df.at[prev, "f2"]))


def test_returns_ignore_roll_jumps(ng_prices):
    """The generic F1 jumps 6-14% when it rolls; the rolled position must not."""
    df, cal = ng_prices
    fr = front_returns(df, cal)
    raw = np.log(df["f1"]).diff().reindex(fr.index).abs()
    on_roll = fr["generic_roll"]
    assert raw[on_roll].min() > 0.03
    assert fr["ret"].abs().max() < 0.06


def test_early_roll_holds_f2_for_the_last_days(ng_prices):
    df, cal = ng_prices
    k = 5
    fr = front_returns(df, cal, roll_days=k)
    ltd = cal["last_trade"].iloc[3]
    i = df.index.get_loc(ltd)
    # returns from (LTD - k + 1) to LTD are earned on F2
    for j in range(i - k + 1, i + 1):
        assert fr["held_f2"].iloc[j - 1]
    assert not fr["held_f2"].iloc[i - k - 1]


def test_roll_days_zero_rolls_at_expiry(ng_prices):
    """With roll_days=0 the position holds F1 through its last trading day
    and only switches with the generic."""
    df, cal = ng_prices
    fr = front_returns(df, cal, roll_days=0)
    assert (fr["held_f2"] == fr["generic_roll"]).all()


def test_calendar_check_peaks_after_last_trade(ng_prices):
    df, cal = ng_prices
    table = check_calendar(df, cal["last_trade"]).set_index("offset_days")
    assert table["ratio_to_all_days"].idxmax() == 1


# ---------------------------------------------------------- variance strike

def test_smile_variance_flat_and_skewed():
    m = [0.9, 1.0, 1.1]
    flat = np.sqrt(smile_variance(m, [[0.35, 0.35, 0.35]]))[0]
    assert abs(flat - 0.35) < 1e-3  # flat smile = ATM
    skew = np.sqrt(smile_variance(m, [[0.40, 0.35, 0.33]]))[0]
    assert skew > 0.35  # skew raises the strike


def test_smile_variance_missing_atm_is_nan():
    out = smile_variance([0.9, 1.0, 1.1], [[0.4, np.nan, 0.3]])
    assert np.isnan(out[0])
