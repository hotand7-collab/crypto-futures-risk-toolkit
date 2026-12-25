"""Funding fee projections for perpetual futures positions.

A perpetual contract pays a funding rate every interval (commonly every
8 hours). When the rate is positive, longs pay shorts; when it is negative,
shorts pay longs. The payment is ``notional * rate`` each interval — the
price of the contract does not change the cash flow.
"""

from __future__ import annotations

from dataclasses import dataclass

SIDES = ("long", "short")
DEFAULT_FUNDING_RATE_PCT = 0.01  # 0.01 % per interval
DEFAULT_INTERVAL_HOURS = 8.0
DEFAULT_HOLDING_DAYS = 1.0
DAYS_PER_MONTH = 30.0
DAYS_PER_YEAR = 365.0


@dataclass(frozen=True)
class FundingResult:
    """Outcome of :func:`funding_fee`.

    Every money field is signed from the holder's point of view:
    positive = you pay, negative = you receive.
    """

    notional: float
    funding_rate_pct: float
    interval_hours: float
    holding_days: float
    side: str
    payment_per_interval: float
    cost_per_day: float
    cost_per_month: float
    holding_period_cost: float
    holding_period_pct: float
    annualized_cost: float
    annualized_pct: float


def funding_fee(
    notional: float,
    funding_rate_pct: float = DEFAULT_FUNDING_RATE_PCT,
    interval_hours: float = DEFAULT_INTERVAL_HOURS,
    holding_days: float = DEFAULT_HOLDING_DAYS,
    side: str = "long",
) -> FundingResult:
    """Project funding payments for a perpetual futures position.

    Parameters
    ----------
    notional:
        Position size in USDT, e.g. ``10_000``.
    funding_rate_pct:
        Funding rate per interval in percent — ``0.01`` means 0.01 % per
        interval. Negative rates mean shorts pay longs.
    interval_hours:
        Hours between funding payments: 1, 2 or 8 on most venues.
    holding_days:
        How long the position is expected to be held, in days.
    side:
        ``"long"`` or ``"short"``.

    Returns
    -------
    FundingResult
        Per-interval, daily, monthly, holding-period and annualized figures.
    """
    if not notional > 0:
        raise ValueError("notional must be greater than 0")
    if not interval_hours > 0:
        raise ValueError("interval_hours must be greater than 0")
    if not holding_days >= 0:
        raise ValueError("holding_days must be 0 or greater")
    if side not in SIDES:
        raise ValueError("side must be one of %s, got %r" % (SIDES, side))

    intervals_per_day = 24.0 / interval_hours
    rate = funding_rate_pct / 100.0
    sign = 1.0 if side == "long" else -1.0

    payment_per_interval = sign * notional * rate
    cost_per_day = payment_per_interval * intervals_per_day
    cost_per_month = cost_per_day * DAYS_PER_MONTH
    holding_period_cost = cost_per_day * holding_days
    holding_period_pct = holding_period_cost / notional * 100.0
    annualized_cost = cost_per_day * DAYS_PER_YEAR
    annualized_pct = annualized_cost / notional * 100.0

    return FundingResult(
        notional=notional,
        funding_rate_pct=funding_rate_pct,
        interval_hours=interval_hours,
        holding_days=holding_days,
        side=side,
        payment_per_interval=payment_per_interval,
        cost_per_day=cost_per_day,
        cost_per_month=cost_per_month,
        holding_period_cost=holding_period_cost,
        holding_period_pct=holding_period_pct,
        annualized_cost=annualized_cost,
        annualized_pct=annualized_pct,
    )
