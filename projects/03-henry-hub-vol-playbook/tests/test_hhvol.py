"""Tests for the Henry Hub playbook, on a small synthetic dataset.

No Bloomberg data: prices, ranges and the smile are simulated so that every
property can be checked against a known answer.
"""

import numpy as np
import pandas as pd
import pytest

from hhvol import data, eia, vrp

# Two years of trading days with the NYMEX holidays that matter for the
# tests removed (a missing day must shift the roll, not break it).
HOLIDAYS = pd.to_datetime(["2021-07-05", "2021-11-25", "2021-12-24", "2022-07-04",
                           "2022-11-24", "2022-12-26"])
DAYS = pd.bdate_range("2021-01-04", "2022-12-30").difference(HOLIDAYS)


def synthetic_ng(days=DAYS, seed=7) -> pd.DataFrame:
    """Generic NG1/NG2 built from per-contract prices: one common random walk
    times a contract level, with a 5-15% gap between neighbours so the generic
    jumps on every roll. Ranges and a flat 50% smile complete the layout."""
    rng = np.random.default_rng(seed)
    cal = data.ng_calendar(days)
    ltd = pd.DatetimeIndex(cal["last_trade"])
    n = len(ltd) + 2
    level = 3.0 * np.cumprod(1 + rng.uniform(0.05, 0.15, n))
    common = np.exp(np.cumsum(rng.normal(0, 0.02, len(days))))
    c = np.searchsorted(ltd.values, days.values, side="left")
    f1 = level[c] * common
    f2 = level[c + 1] * common
    df = pd.DataFrame({"f1": f1, "f2": f2, "open": f1, "volume": 1.0}, index=days)
    df["high"] = f1 * np.exp(np.abs(rng.normal(0, 0.02, len(days))))
    df["low"] = f1 * np.exp(-np.abs(rng.normal(0, 0.02, len(days))))
    for col in data.VOL_COLS:
        df[col] = 50.0
    return df


@pytest.fixture(scope="module")
def ng():
    return data.add_returns(synthetic_ng())


# ------------------------------------------------------------ roll calendar

def test_generic_rolls_on_second_to_last_trading_day(ng):
    """NG expires on the third-to-last trading day of the month, so the
    generic rolls on the second-to-last, counted on trading days (the
    November and December holidays must not shift it to a calendar rule)."""
    by_month = pd.Series(DAYS, index=DAYS).groupby([DAYS.year, DAYS.month])
    second_to_last = [g.iloc[-2] for _, g in by_month]
    rolls = ng.index[ng["is_roll"]]
    # every month but the last, whose expiry the sample does not confirm
    assert list(rolls) == second_to_last[:-1]
    assert pd.Timestamp("2021-11-29") in rolls  # 30 Nov is the last day
    assert pd.Timestamp("2021-12-30") in rolls  # 24 Dec holiday does not matter


def test_last_incomplete_month_has_no_roll():
    days = DAYS[DAYS <= "2022-06-15"]
    df = data.add_returns(synthetic_ng(days))
    assert df.index[df["is_roll"]].max() < pd.Timestamp("2022-06-01")


# ------------------------------------------------------- roll-day returns

def test_roll_day_return_uses_yesterdays_second_contract(ng):
    """On the generic roll day the expiry-roll position earns
    log(F1_t / F2_{t-1}): yesterday's second contract is today's first."""
    for t in ng.index[ng["is_roll"]]:
        prev = ng.index[ng.index.get_loc(t) - 1]
        expected = np.log(ng.at[t, "f1"] / ng.at[prev, "f2"])
        assert ng.at[t, "ret_expiry"] == pytest.approx(expected)


def test_rolled_returns_have_no_roll_jump(ng):
    rolls = ng["is_roll"]
    assert ng.loc[rolls, "ret_naive"].abs().min() > 0.04
    assert ng["ret"].abs().max() < 0.1
    assert ng["ret_expiry"].abs().max() < 0.1


def test_main_spec_holds_second_contract_in_expiry_week(ng):
    """Main spec: five trading days before the last trading day the position
    already earns the second contract's return."""
    cal = data.ng_calendar(ng.index)
    ltd = cal["last_trade"].iloc[4]
    i = ng.index.get_loc(ltd)
    for j in range(i - 4, i + 1):
        t, prev = ng.index[j], ng.index[j - 1]
        assert ng.at[t, "ret"] == pytest.approx(np.log(ng.at[t, "f2"] / ng.at[prev, "f2"]))
    t, prev = ng.index[i - 6], ng.index[i - 7]
    assert ng.at[t, "ret"] == pytest.approx(np.log(ng.at[t, "f1"] / ng.at[prev, "f1"]))


# --------------------------------------------------- variance-swap payoff

@pytest.mark.parametrize("k", [20.0, 55.0, 120.0])
def test_payoff_is_minus_cost_when_realised_equals_strike(k):
    assert vrp.short_var_pnl(k, k) == pytest.approx(-vrp.COST)
    assert vrp.short_var_pnl(k, k, cost=0.0) == pytest.approx(0.0)


def test_payoff_is_convex_in_realised_vol():
    """Short variance loses more on a spike than it gains on a calm month."""
    gain = vrp.short_var_pnl(50, 40, cost=0)
    loss = vrp.short_var_pnl(50, 60, cost=0)
    assert -loss > gain > 0


def test_flat_smile_strike_equals_atm(ng):
    k = data.variance_strike(ng, ng.index[:5])
    assert np.allclose(k, 50.0, atol=0.05)


def test_monthly_trade_when_realised_equals_strike():
    """Returns of constant size give a realised vol equal to the strike:
    the trade P&L is exactly minus the cost."""
    days = pd.bdate_range("2023-01-02", periods=80)
    k = 40.0
    r = k / 100 / np.sqrt(252)
    df = pd.DataFrame({"ret": r * np.where(np.arange(80) % 2, 1, -1), "iv_atm": k},
                      index=days)
    tr = vrp.monthly_trades(df, strike="atm")
    assert len(tr) > 0
    assert np.allclose(tr["pnl"], -vrp.COST)


# ---------------------------------------------------- out-of-sample filter

def _trades(n_years=12, seed=3):
    rng = np.random.default_rng(seed)
    entries = pd.date_range("2008-01-02", periods=12 * n_years, freq="MS")
    tr = pd.DataFrame({"exit": entries + pd.Timedelta(days=30), "month": entries.month,
                       "pnl": rng.normal(0, 5, len(entries))}, index=entries)
    return tr


def test_oos_filter_uses_no_future_data():
    """Changing any trade that has not yet closed must leave every earlier
    decision unchanged."""
    tr = _trades()
    base = vrp.oos_seasonal_filter(tr)
    cut = tr.index[len(tr) // 2]
    shocked = tr.copy()
    later = shocked["exit"] >= cut
    shocked.loc[later, "pnl"] = -shocked.loc[later, "pnl"] * 100
    after = vrp.oos_seasonal_filter(shocked)
    pd.testing.assert_series_equal(base[base.index <= cut], after[after.index <= cut])


def test_oos_filter_trades_until_enough_history():
    tr = _trades()
    tr["pnl"] = -1.0  # every month loses
    take = vrp.oos_seasonal_filter(tr, min_obs=5)
    first_years = take[take.index.year < 2013]
    assert first_years.all()  # fewer than 5 past observations: trade
    assert not take[take.index.year >= 2014].any()


# ---------------------------------------------------- holiday-week filter

def _weekly_frame():
    days = pd.bdate_range("2021-06-28", "2021-07-23")  # four weeks, 5 Jul holiday
    rng = pd.Series(1.0, index=days)
    rng[rng.index.dayofweek == 3] = 2.0  # Thursdays twice as wide
    return pd.DataFrame({"range": rng})


def test_weeks_with_a_holiday_are_excluded():
    w = eia.weekly_ratios(_weekly_frame())
    assert pd.Timestamp("2021-07-05") not in w.index  # week of 4 Jul (observed 5 Jul)
    assert len(w) == 3
    assert np.allclose(w["ratio"], 2.0)


def test_friday_holiday_does_not_exclude_the_week():
    """Only holidays Monday to Thursday move the report."""
    days = pd.bdate_range("2021-12-20", "2022-01-07")  # 24 Dec and 31 Dec are Fridays
    df = pd.DataFrame({"range": 1.0}, index=days)
    w = eia.weekly_ratios(df)
    assert len(w) == 3
