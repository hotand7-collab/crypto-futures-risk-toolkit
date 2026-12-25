"""Liquidation price for linear (USDT-margined) crypto futures positions.

Model
-----
A single linear contract quoted in USDT with one maintenance-margin rate
(tier 1) applied to the mark-price notional, and no fees or funding payments.

A position is liquidated when its equity falls to its maintenance margin::

    long :  margin + quantity * (mark - entry) = quantity * mark * mmr
    short:  margin + quantity * (entry - mark) = quantity * mark * mmr

Solving for ``mark`` gives the closed-form prices used here::

    isolated long :  entry * (1 - 1 / leverage) / (1 - mmr)
    isolated short:  entry * (1 + 1 / leverage) / (1 + mmr)

With cross margin the whole cross-wallet balance backs the position, so the
equation uses ``wallet_balance`` instead of the position margin::

    cross long :  (entry * quantity - wallet_balance) / (quantity * (1 - mmr))
    cross short:  (entry * quantity + wallet_balance) / (quantity * (1 + mmr))

Real exchanges use tiered maintenance-margin brackets, mark prices, fees and
funding, so their liquidation engine can differ slightly from this estimate.
"""

from __future__ import annotations

from dataclasses import dataclass

SIDES = ("long", "short")
MARGIN_MODES = ("isolated", "cross")

MIN_LEVERAGE = 1.0
MAX_LEVERAGE = 125.0
DEFAULT_MAINTENANCE_MARGIN_RATE = 0.004  # 0.4 % — a common tier-1 rate


def _check_side(side: str) -> None:
    if side not in SIDES:
        raise ValueError("side must be one of %s, got %r" % (SIDES, side))


def _check_margin_mode(margin_mode: str) -> None:
    if margin_mode not in MARGIN_MODES:
        raise ValueError("margin_mode must be one of %s, got %r" % (MARGIN_MODES, margin_mode))


def _check_core(entry_price: float, leverage: float, maintenance_margin_rate: float) -> None:
    if not entry_price > 0:
        raise ValueError("entry_price must be greater than 0")
    if not MIN_LEVERAGE <= leverage <= MAX_LEVERAGE:
        raise ValueError(
            "leverage must be between %gx and %gx" % (MIN_LEVERAGE, MAX_LEVERAGE)
        )
    if not 0 <= maintenance_margin_rate < 1:
        raise ValueError(
            "maintenance_margin_rate must be in [0, 1) — use 0.004 for 0.4%"
        )


def risk_level(distance_to_liquidation_pct: float) -> str:
    """Classify how close a position is to liquidation.

    Returns one of ``"extreme"`` (< 1 %), ``"high"`` (< 3 %), ``"moderate"``
    (< 8 %) or ``"low"``.
    """
    if distance_to_liquidation_pct < 1.0:
        return "extreme"
    if distance_to_liquidation_pct < 3.0:
        return "high"
    if distance_to_liquidation_pct < 8.0:
        return "moderate"
    return "low"


def liquidation_price(
    entry_price: float,
    leverage: float,
    side: str = "long",
    maintenance_margin_rate: float = DEFAULT_MAINTENANCE_MARGIN_RATE,
) -> float:
    """Isolated-margin liquidation price for a single linear futures position.

    The position is assumed to use the full ``leverage`` on its margin.
    Returns ``0.0`` when the long liquidation price would be zero or
    negative (a 1x long cannot be liquidated by price alone).
    """
    _check_side(side)
    _check_core(entry_price, leverage, maintenance_margin_rate)

    if side == "long":
        price = entry_price * (1.0 - 1.0 / leverage) / (1.0 - maintenance_margin_rate)
        return max(0.0, price)
    return entry_price * (1.0 + 1.0 / leverage) / (1.0 + maintenance_margin_rate)


@dataclass(frozen=True)
class LiquidationResult:
    """Outcome of :func:`estimate_liquidation`."""

    side: str
    margin_mode: str
    entry_price: float
    leverage: float
    position_margin: float
    wallet_balance: float
    notional: float
    quantity: float
    maintenance_margin_rate: float
    liquidation_price: float
    distance_to_liquidation_pct: float
    maintenance_margin_usd: float

    @property
    def risk_level(self) -> str:
        """``extreme`` / ``high`` / ``moderate`` / ``low`` (see :func:`risk_level`)."""
        return risk_level(self.distance_to_liquidation_pct)


def estimate_liquidation(
    entry_price: float,
    leverage: float,
    side: str = "long",
    position_margin: float = 1000.0,
    maintenance_margin_rate: float = DEFAULT_MAINTENANCE_MARGIN_RATE,
    margin_mode: str = "isolated",
    wallet_balance: float | None = None,
) -> LiquidationResult:
    """Full liquidation estimate for one linear futures position.

    Parameters
    ----------
    entry_price:
        Average entry price in USDT.
    leverage:
        Position leverage, 1x to 125x.
    side:
        ``"long"`` or ``"short"``.
    position_margin:
        Margin allocated to the position in USDT. The notional is
        ``position_margin * leverage``.
    maintenance_margin_rate:
        Tier-1 maintenance margin rate as a fraction (0.004 = 0.4%).
    margin_mode:
        ``"isolated"`` (only ``position_margin`` backs the position) or
        ``"cross"`` (``wallet_balance`` backs the position).
    wallet_balance:
        Cross-margin wallet balance in USDT. Only used with
        ``margin_mode="cross"``; defaults to ``position_margin``.

    Notes
    -----
    With the whole wallet behind a single position the isolated and cross
    liquidation prices are identical. Cross only moves the liquidation price
    when there is extra collateral or more than one position.
    """
    _check_side(side)
    _check_margin_mode(margin_mode)
    _check_core(entry_price, leverage, maintenance_margin_rate)
    if not position_margin > 0:
        raise ValueError("position_margin must be greater than 0")

    if margin_mode == "cross":
        balance = position_margin if wallet_balance is None else wallet_balance
        if not balance > 0:
            raise ValueError("wallet_balance must be greater than 0")
        if balance < position_margin:
            raise ValueError("wallet_balance must be at least the position margin")
    else:
        balance = position_margin

    notional = position_margin * leverage
    quantity = notional / entry_price

    if side == "long":
        price = (entry_price * quantity - balance) / (quantity * (1.0 - maintenance_margin_rate))
        price = max(0.0, price)
        distance_pct = (entry_price - price) / entry_price * 100.0
    else:
        price = (entry_price * quantity + balance) / (quantity * (1.0 + maintenance_margin_rate))
        distance_pct = (price - entry_price) / entry_price * 100.0

    return LiquidationResult(
        side=side,
        margin_mode=margin_mode,
        entry_price=entry_price,
        leverage=leverage,
        position_margin=position_margin,
        wallet_balance=balance,
        notional=notional,
        quantity=quantity,
        maintenance_margin_rate=maintenance_margin_rate,
        liquidation_price=price,
        distance_to_liquidation_pct=distance_pct,
        maintenance_margin_usd=price * quantity * maintenance_margin_rate,
    )
