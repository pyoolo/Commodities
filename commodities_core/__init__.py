"""Shared infrastructure for the research projects in this repository.

Anything in here is used by more than one project (or by a project and the
EDHEC thesis). Project-specific research code lives under ``projects/``.

* :mod:`commodities_core.periods` -- delivery periods and averaging matrices
* :mod:`commodities_core.contracts` -- futures contract calendars
* :mod:`commodities_core.rolls` -- roll-adjusted front-month returns
* :mod:`commodities_core.implied_variance` -- model-free variance-swap strike
"""

from commodities_core.contracts import SPECS, contract_calendar, generic_roll_days
from commodities_core.implied_variance import smile_variance
from commodities_core.periods import (
    DeliveryPeriod,
    daily_index,
    parse_product,
    period_weight_matrix,
)
from commodities_core.rolls import ROLL_DAYS_BEFORE_EXPIRY, check_calendar, front_returns

__all__ = [
    "DeliveryPeriod",
    "daily_index",
    "parse_product",
    "period_weight_matrix",
    "SPECS",
    "contract_calendar",
    "generic_roll_days",
    "ROLL_DAYS_BEFORE_EXPIRY",
    "front_returns",
    "check_calendar",
    "smile_variance",
]

__version__ = "0.2.0"
