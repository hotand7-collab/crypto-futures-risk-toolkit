"""Risk-based position sizing for crypto futures trades.

The rule: risk a fixed percentage of the account on each trade. Given the
entry price and the stop-loss price, the quantity that loses exactly that
amount when the stop is hit is::

    risk_amount = account_balance * risk_pct / 100
    quantity    = risk_amount / |entry - stop_loss|
    notional    = quantity * entry
    leverage    = notional / account_balance
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_LEVERAGE = 125.0


@dataclass(frozen=True)
class PositionSizeResult:
    """Outcome of :func:`position_size`."""

    direction: str
    account_balance: float
    risk_pct: float
    risk_amount: float
    entry_price: float
    stop_loss_price: float
    stop_distance: float
    stop_distance_pct: float
    quantity: float
    notional: float
    max_loss: float
    suggested_leverage: float
    max_leverage: float
    exceeds_max_leverage: bool


def position_size(
    account_balance: float,
    risk_pct: float,
    entry_price: float,
    stop_loss_price: float,
    max_leverage: float = MAX_LEVERAGE,
) -> PositionSizeResult:
    """Size a position so a stop-loss hit loses ``risk_pct`` of the account.

    The direction is inferred from the stop: a stop below the entry is a
    long, a stop above the entry is a short. Fees, funding and slippage are
    not included, so the real loss at the stop is slightly larger.

    Parameters
    ----------
    account_balance:
        Total account balance in USDT.
    risk_pct:
        Percentage of the balance to risk on this trade (e.g. ``1`` for 1 %).
    entry_price:
        Planned entry price in USDT.
    stop_loss_price:
        Stop-loss price in USDT. Must differ from ``entry_price``.
    max_leverage:
        Exchange leverage ceiling used for the ``exceeds_max_leverage`` flag.
    """
    if not account_balance > 0:
        raise ValueError("account_balance must be greater than 0")
    if not 0 < risk_pct <= 100:
        raise ValueError("risk_pct must be in (0, 100]")
    if not entry_price > 0:
        raise ValueError("entry_price must be greater than 0")
    if not stop_loss_price > 0:
        raise ValueError("stop_loss_price must be greater than 0")
    if stop_loss_price == entry_price:
        raise ValueError("stop_loss_price must differ from entry_price")
    if not max_leverage >= 1:
        raise ValueError("max_leverage must be at least 1")

    direction = "long" if stop_loss_price < entry_price else "short"
    risk_amount = account_balance * risk_pct / 100.0
    stop_distance = abs(entry_price - stop_loss_price)
    stop_distance_pct = stop_distance / entry_price * 100.0
    quantity = risk_amount / stop_distance
    notional = quantity * entry_price
    max_loss = quantity * stop_distance
    suggested_leverage = notional / account_balance

    return PositionSizeResult(
        direction=direction,
        account_balance=account_balance,
        risk_pct=risk_pct,
        risk_amount=risk_amount,
        entry_price=entry_price,
        stop_loss_price=stop_loss_price,
        stop_distance=stop_distance,
        stop_distance_pct=stop_distance_pct,
        quantity=quantity,
        notional=notional,
        max_loss=max_loss,
        suggested_leverage=suggested_leverage,
        max_leverage=max_leverage,
        exceeds_max_leverage=suggested_leverage > max_leverage,
    )
