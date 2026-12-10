"""Futures contract specifications and contract calendars.

Each listed futures contract needs two dates:

* the **last trading day** (LTD): when Bloomberg generics such as NG1/NG2
  switch to the next contract (the generic rolls on the trading day after the
  LTD);
* the **first notice day** (FND), for physically delivered contracts whose
  liquidity moves to the next contract before delivery starts.

The *roll reference date* of a contract is the earlier of the two. A position
that holds one contract leaves it a fixed number of trading days before that
date (see :mod:`commodities_core.rolls`).

Dates are computed from exchange rules, using the trading days present in
the data as the business-day calendar, so exchange holidays are handled
without a holiday table. Rules follow the CME Group contract specifications.
A calendar exported from Bloomberg can be used instead with
:func:`calendar_from_file`.

This module is shared by the research projects in this repository and by the
EDHEC thesis code (which extends it with rates and credit instruments).
"""

from __future__ import annotations

import re

import pandas as pd

__all__ = [
    "ALL_MONTHS",
    "SPECS",
    "bloomberg_ticker",
    "detect_code",
    "contract_calendar",
    "generic_roll_days",
    "calendar_from_file",
]

ALL_MONTHS = "FGHJKMNQUVXZ"  # futures month codes, January..December

SPECS = {
    # code: name, exchange, sector, months the generic steps through, LTD rule, FND rule
    "CL": dict(name="WTI crude oil", exchange="NYMEX", asset="Energy",
               cycle=ALL_MONTHS, ltd="cl_25th_prior_month", fnd=None),
    "NG": dict(name="Henry Hub natural gas", exchange="NYMEX", asset="Energy",
               cycle=ALL_MONTHS, ltd="three_bd_before_month", fnd=None),
    "GC": dict(name="Gold", exchange="COMEX", asset="Metals",
               cycle="GJMQVZ", ltd="third_last_bd", fnd="last_bd_prior_month"),
    "SI": dict(name="Silver", exchange="COMEX", asset="Metals",
               cycle="HKNUZ", ltd="third_last_bd", fnd="last_bd_prior_month"),
    "HG": dict(name="Copper", exchange="COMEX", asset="Metals",
               cycle="HKNUZ", ltd="third_last_bd", fnd="last_bd_prior_month"),
    "C": dict(name="Corn", exchange="CBOT", asset="Grains",
              cycle="HKNUZ", ltd="bd_before_15th", fnd="last_bd_prior_month"),
    "W": dict(name="Wheat", exchange="CBOT", asset="Grains",
              cycle="HKNUZ", ltd="bd_before_15th", fnd="last_bd_prior_month"),
    "S": dict(name="Soybeans", exchange="CBOT", asset="Grains",
              cycle="FHKNQUX", ltd="bd_before_15th", fnd="last_bd_prior_month"),
}


def bloomberg_ticker(code: str, n: int) -> str:
    """Generic ticker as Bloomberg writes it: 'CL1 Comdty', 'C 1 Comdty'."""
    return f"{code:<2}{n} Comdty"


def detect_code(ticker) -> str | None:
    """'CL1 COMB Comdty' -> 'CL', 'C 1 Comdty' -> 'C'."""
    m = re.match(r"\s*([A-Z]{1,3})\s*\d", str(ticker).upper())
    return m.group(1) if m else None


# ----------------------------------------------------------------- date rules
# Each rule takes the delivery month (pd.Period) and the trading days, and
# returns (date, observed_until): the date is only trusted if the data run at
# least until `observed_until`. Without that guard the last, incomplete month
# of a sample would produce a spurious expiry.

def _month_days(days: pd.DatetimeIndex, m: pd.Period) -> pd.DatetimeIndex:
    return days[(days >= m.start_time) & (days <= m.end_time)]


def cl_25th_prior_month(m, days):
    """NYMEX CL: 3 business days before the 25th of the month before delivery
    (4 if the 25th is not a business day)."""
    p = m - 1
    d25 = pd.Timestamp(p.year, p.month, 25)
    before = days[days < d25]
    if len(before) < 4:
        return None, d25
    return (before[-3] if d25 in days else before[-4]), d25


def three_bd_before_month(m, days):
    """NYMEX NG: 3 business days before the first calendar day of delivery,
    i.e. the third-to-last trading day of the prior month."""
    first = m.start_time
    before = days[days < first]
    return (before[-3] if len(before) >= 3 else None), first


def third_last_bd(m, days):
    """COMEX metals: third-last business day of the delivery month."""
    d = _month_days(days, m)
    return (d[-3] if len(d) >= 3 else None), m.end_time.normalize()


def bd_before_15th(m, days):
    """CBOT grains: business day before the 15th of the delivery month."""
    d15 = pd.Timestamp(m.year, m.month, 15)
    before = days[(days < d15) & (days >= m.start_time)]
    return (before[-1] if len(before) else None), d15


def last_bd_prior_month(m, days):
    """First notice day of physically delivered contracts: last business day
    of the month before delivery."""
    d = _month_days(days, m - 1)
    return (d[-1] if len(d) else None), (m - 1).end_time.normalize()


RULES = {f.__name__: f for f in [cl_25th_prior_month, three_bd_before_month,
                                  third_last_bd, bd_before_15th, last_bd_prior_month]}


def contract_calendar(code: str, trading_days) -> pd.DataFrame:
    """Last trading day and roll reference date of every contract in the data.

    Returns a DataFrame indexed by delivery month with columns ``last_trade``
    (when the generic switches) and ``roll_ref`` (earlier of last trade and
    first notice). Contracts whose dates cannot be confirmed by the data
    (the sample ends too early) are left out.
    """
    spec = SPECS[code]
    days = pd.DatetimeIndex(trading_days).sort_values()
    ltd_rule = RULES[spec["ltd"]]
    fnd_rule = RULES[spec["fnd"]] if spec["fnd"] else None
    rows = []
    for m in pd.period_range(days[0].to_period("M"), days[-1].to_period("M") + 2, freq="M"):
        if ALL_MONTHS[m.month - 1] not in spec["cycle"]:
            continue
        ltd, need = ltd_rule(m, days)
        if ltd is None or days[-1] < need or ltd < days[0]:
            continue
        ref = ltd
        if fnd_rule is not None:
            fnd, need_f = fnd_rule(m, days)
            if fnd is not None and days[-1] >= need_f:
                ref = min(ltd, fnd)
        rows.append({"delivery": m, "last_trade": ltd, "roll_ref": ref})
    return pd.DataFrame(rows, columns=["delivery", "last_trade", "roll_ref"]).set_index("delivery")


def generic_roll_days(calendar: pd.DataFrame, trading_days) -> pd.DatetimeIndex:
    """First trading day on which the generic F1 points to the next contract:
    the trading day after each last trading day."""
    days = pd.DatetimeIndex(trading_days).sort_values()
    pos = days.searchsorted(pd.DatetimeIndex(calendar["last_trade"])) + 1
    return days[pos[pos < len(days)]]


def _read_table(path):
    """CSV (comma, semicolon or tab separated, as Excel writes it in any
    language) or Excel file."""
    path = str(path)
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    with open(path, encoding="utf-8-sig") as fh:
        header = fh.readline()
    sep = max([";", "\t", ","], key=header.count) if any(c in header for c in ";\t,") else ","
    return pd.read_csv(path, sep=sep, encoding="utf-8-sig")


def _to_dates(s):
    if pd.api.types.is_datetime64_any_dtype(s):
        return pd.to_datetime(s)
    text = s.astype(str)
    dayfirst = text.str.match(r"^\d{1,2}/\d{1,2}/\d{4}").any()  # French Excel: 21/04/2020
    return pd.to_datetime(text, dayfirst=bool(dayfirst))


def calendar_from_file(path, trading_days) -> pd.DataFrame:
    """Contract calendar exported from Bloomberg: one row per contract, a
    LAST_TRADEABLE_DT column and optionally FUT_NOTICE_FIRST (CSV or Excel).
    Keep only the contracts the generic steps through."""
    raw = _read_table(path)
    cols = {str(c).lower().strip(): c for c in raw.columns}
    ltd_col = cols.get("last_tradeable_dt") or cols.get("last_trade")
    if ltd_col is None:
        raise ValueError(f"{path}: needs a LAST_TRADEABLE_DT column (found {list(raw.columns)})")
    ltd = _to_dates(raw[ltd_col])
    fnd_col = cols.get("fut_notice_first") or cols.get("first_notice")
    fnd = _to_dates(raw[fnd_col]) if fnd_col else ltd
    cal = pd.DataFrame({"last_trade": ltd,
                        "roll_ref": pd.concat([ltd, fnd], axis=1).min(axis=1)})
    cal = cal.dropna(subset=["last_trade"])
    days = pd.DatetimeIndex(trading_days)
    cal = cal[(cal["last_trade"] >= days[0]) & (cal["last_trade"] <= days[-1])]
    cal = cal.sort_values("last_trade").drop_duplicates("last_trade")
    cal.index = cal["last_trade"].dt.to_period("M").rename("last_trade_month")
    return cal
