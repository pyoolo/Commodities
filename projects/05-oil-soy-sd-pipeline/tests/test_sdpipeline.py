"""Tests for the S&D pipeline on small synthetic workbooks.

The real workbooks need a LibreOffice recalculation to be read, so the tests
build tiny workbooks in a temporary folder and check the rules the pipeline
relies on: lookups by row label, table reading, revision tracking and the
safety rules of the data updaters.
"""

import openpyxl
import pandas as pd
import pytest

from sdpipeline.analysis import revisions
from sdpipeline.common import find_row, fmt, header_columns, read_table
from sdpipeline.updaters import write_values


def _sheet(rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Balance"
    for r in rows:
        ws.append(r)
    return wb, ws


BALANCE = [
    ["Oil balance", None, None],
    [None, None, None],
    ["Item", "2026", "2027"],
    ["World production", 104.1, 106.0],
    ["World consumption", 105.4, 101.1],
    ["Scenario balance", "=B4-B5", "=C4-C5"],
    [None, None, None],
    ["Notes", "x", None],
]


def test_find_row_is_label_based_and_survives_inserted_rows():
    _, ws = _sheet(BALANCE)
    r = find_row(ws, "World consumption")
    ws.insert_rows(2, amount=3)
    assert find_row(ws, "World consumption") == r + 3
    assert find_row(ws, "  world CONSUMPTION ") == r + 3  # trimmed, case-insensitive


def test_find_row_missing_label():
    _, ws = _sheet(BALANCE)
    with pytest.raises(KeyError):
        find_row(ws, "Ending stocks")
    assert find_row(ws, "Ending stocks", required=False) is None


def test_read_table_stops_at_first_blank_row():
    _, ws = _sheet(BALANCE)
    t = read_table(ws, "Item")
    assert list(t.columns) == ["Item", "2026", "2027"]
    assert list(t["Item"]) == ["World production", "World consumption", "Scenario balance"]
    assert header_columns(ws, find_row(ws, "Item")) == {"Item": 1, "2026": 2, "2027": 3}


def _long(values):
    return pd.DataFrame([{"item": i, "unit": "mb/d", "period": p, "value": v}
                         for (i, p), v in values.items()])


def test_revisions_report_changes_above_threshold_only():
    prev = _long({("Supply", "2026"): 104.0, ("Demand", "2026"): 105.0})
    cur = _long({("Supply", "2026"): 104.03, ("Demand", "2026"): 104.5})
    rev = revisions(cur, prev, threshold=0.05)
    assert list(rev["item"]) == ["Demand"]
    assert rev.loc[0, "change"] == pytest.approx(-0.5)


def test_revisions_flag_new_and_dropped_series():
    prev = _long({("Supply", "2026"): 104.0, ("Old", "2026"): 1.0})
    cur = _long({("Supply", "2026"): 104.0, ("New", "2027"): 2.0})
    rev = revisions(cur, prev, threshold=0.05)
    assert set(rev["item"]) == {"Old", "New"}


def test_first_run_has_no_revisions():
    cur = _long({("Supply", "2026"): 104.0})
    assert revisions(cur, None, threshold=0.05).empty


def test_updater_never_overwrites_formulas_and_skips_big_moves(tmp_path):
    wb, _ = _sheet(BALANCE)
    path = tmp_path / "Oil_SD.xlsx"
    wb.save(path)
    n, warns = write_values(
        path, "Balance",
        {("World production", "2026"): 104.5,     # small move: written
         ("World consumption", "2027"): 150.0,    # +48%: refused
         ("Scenario balance", "2026"): 9.9,       # formula: never touched
         ("Ending stocks", "2026"): 1.0},         # unknown label: warning
        max_change_pct=15, header_label="Item")
    ws = openpyxl.load_workbook(path)["Balance"]
    assert ws["B4"].value == 104.5
    assert ws["C5"].value == 101.1
    assert ws["B6"].value == "=B4-B5"
    assert n == 1
    assert len(warns) == 2


@pytest.mark.parametrize("x, kw, out", [(1234.567, {}, "1,234.57"), (0.0123, {"pct": True}, "1.23%"),
                                        (-1.5, {"sign": True}, "-1.50"), (None, {}, "–")])
def test_fmt(x, kw, out):
    assert fmt(x, **kw) == out
