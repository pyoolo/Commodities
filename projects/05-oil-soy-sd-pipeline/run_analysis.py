#!/usr/bin/env python3
"""Rebuild the S&D report from the workbooks as they are.

Usage
-----
    python run_analysis.py            # recalculate, extract, analyse, chart, report -> outputs/
    python run_analysis.py --update   # first pull fresh EIA / futures data into the workbooks

Needs LibreOffice: the workbooks are saved without cached formula values, so
they must be recalculated before Python can read the balances. Without it this
script stops before touching outputs/ (the committed report would otherwise be
overwritten by an empty one). Deterministic for a given workbook version; the
report header carries the run date.
"""

from __future__ import annotations

import sys

from sdpipeline import recalc, run


def main() -> int:
    if recalc.soffice_bin() is None:
        print("LibreOffice (soffice) not found: the workbooks cannot be recalculated, "
              "outputs/ left unchanged. Install it (macOS: brew install --cask libreoffice).",
              file=sys.stderr)
        return 2
    return run.main(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
