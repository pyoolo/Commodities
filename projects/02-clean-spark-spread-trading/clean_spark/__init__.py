"""Clean spark spread research toolkit."""

from .analytics import performance_summary
from .backtest import run_backtest
from .spread import clean_spark_spread, rolling_zscore, trading_position

__all__ = [
    "clean_spark_spread",
    "rolling_zscore",
    "trading_position",
    "run_backtest",
    "performance_summary",
]
