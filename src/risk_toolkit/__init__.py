"""Crypto Futures Risk Toolkit — three zero-dependency calculators.

* :func:`estimate_liquidation` / :func:`liquidation_price` — where a linear
  futures position gets liquidated and how far the market is from it.
* :func:`funding_fee` — what a perpetual funding rate costs per interval,
  per day, per month and per year.
* :func:`position_size` — exact quantity, notional and leverage from an
  account balance, a risk percentage and a stop-loss price.

Everything is pure Python with no third-party dependencies, and the same
three calculators ship as a single-file browser UI in ``web/index.html``.

This project is free software under the MIT License. It is an educational
calculator, not financial advice.
"""

from .funding import FundingResult, funding_fee
from .liquidation import (
    LiquidationResult,
    estimate_liquidation,
    liquidation_price,
    risk_level,
)
from .position_size import PositionSizeResult, position_size

__all__ = [
    "FundingResult",
    "LiquidationResult",
    "PositionSizeResult",
    "estimate_liquidation",
    "funding_fee",
    "liquidation_price",
    "position_size",
    "risk_level",
]

__version__ = "1.0.0"
