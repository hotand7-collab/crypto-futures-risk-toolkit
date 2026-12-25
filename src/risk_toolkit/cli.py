"""Command line interface for the Crypto Futures Risk Toolkit.

Examples
--------
    python -m risk_toolkit liq --side long --entry 50000 --leverage 10 --margin 1000 --mmr 0.4
    python -m risk_toolkit funding --notional 10000 --rate 0.01 --interval 8 --days 7
    python -m risk_toolkit size --balance 1000 --risk 1 --entry 50000 --stop 49000
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .funding import funding_fee
from .liquidation import MAX_LEVERAGE, MIN_LEVERAGE, estimate_liquidation
from .position_size import MAX_LEVERAGE as MAX_EXCHANGE_LEVERAGE
from .position_size import position_size

RULE_WIDTH = 66


def _rule() -> str:
    return "─" * RULE_WIDTH


def _money(value: float) -> str:
    sign = "-" if value < 0 else ""
    return "%s$%s" % (sign, format(abs(value), ",.2f"))


def _signed_money(value: float) -> str:
    if value > 0:
        return "+$%s" % format(value, ",.2f")
    if value < 0:
        return "-$%s" % format(abs(value), ",.2f")
    return "$0.00"


def _pct(value: float, digits: int = 2) -> str:
    if value > 0:
        return "+%.*f%%" % (digits, value)
    return "%.*f%%" % (digits, value)


def _row(label: str, value: str, width: int = 26) -> str:
    return "  %-*s%s" % (width, label, value)


def _header(title: str) -> list[str]:
    return ["Crypto Futures Risk Toolkit v%s · %s" % (__version__, title), _rule()]


def _warning_text(distance_pct: float) -> str:
    return (
        "A %.2f%% move against this position would liquidate it." % distance_pct
    )


def _cmd_liq(args: argparse.Namespace) -> int:
    try:
        result = estimate_liquidation(
            entry_price=args.entry,
            leverage=args.leverage,
            side=args.side,
            position_margin=args.margin,
            maintenance_margin_rate=args.mmr / 100.0,
            margin_mode=args.mode,
            wallet_balance=args.wallet,
        )
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    mode = "Isolated" if result.margin_mode == "isolated" else "Cross"
    unit = (" " + args.unit) if args.unit else ""
    lines = _header("Liquidation Price")
    lines += [
        _row("Side", result.side.upper()),
        _row("Margin mode", mode),
        _row("Entry price", _money(result.entry_price)),
        _row("Leverage", "%gx" % result.leverage),
        _row("Position margin", _money(result.position_margin)),
    ]
    if result.margin_mode == "cross":
        lines.append(_row("Cross wallet balance", _money(result.wallet_balance)))
    lines += [
        _row("Notional size", _money(result.notional)),
        _row("Quantity", "%s%s" % (format(result.quantity, ",.6f"), unit)),
        _row("Maintenance margin rate", "%.2f%%" % (result.maintenance_margin_rate * 100.0)),
        _rule(),
        _row("Estimated liquidation", _money(result.liquidation_price)),
        _row("Distance to liquidation", "%.2f%% (adverse move)" % result.distance_to_liquidation_pct),
        _row("Maintenance margin", _money(result.maintenance_margin_usd)),
        _row("Risk level", result.risk_level.upper()),
        _rule(),
        _row("Warning", _warning_text(result.distance_to_liquidation_pct)),
        _row("", "Fees and funding excluded · Not financial advice"),
    ]
    print("\n".join(lines))
    return 0


def _cmd_funding(args: argparse.Namespace) -> int:
    try:
        result = funding_fee(
            notional=args.notional,
            funding_rate_pct=args.rate,
            interval_hours=args.interval,
            holding_days=args.days,
            side=args.side,
        )
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    payer = "pays positive funding" if result.side == "long" else "receives positive funding"
    lines = _header("Funding Fee")
    lines += [
        _row("Position size (notional)", _money(result.notional)),
        _row("Funding rate", "%s per %gh" % (_pct(result.funding_rate_pct, 4), result.interval_hours)),
        _row("Holding period", "%g days" % result.holding_days),
        _row("Side", "%s (%s)" % (result.side.upper(), payer)),
        _rule(),
        _row("Per interval (%gh)" % result.interval_hours, _signed_money(result.payment_per_interval)),
        _row("Per day", _signed_money(result.cost_per_day)),
        _row("Per month (30 days)", _signed_money(result.cost_per_month)),
        _row("Over the holding period", "%s  (%.3f%% of notional)" % (
            _signed_money(result.holding_period_cost), result.holding_period_pct)),
        _row("Annualized", "%s  (%s of notional)" % (
            _signed_money(result.annualized_cost), _pct(result.annualized_pct))),
        _rule(),
        _row("Sign", "+ = cost to you · - = you receive"),
    ]
    print("\n".join(lines))
    return 0


def _cmd_size(args: argparse.Namespace) -> int:
    try:
        result = position_size(
            account_balance=args.balance,
            risk_pct=args.risk,
            entry_price=args.entry,
            stop_loss_price=args.stop,
            max_leverage=args.max_leverage,
        )
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    if result.suggested_leverage > result.max_leverage:
        leverage_note = "EXCEEDS %gx maximum — widen the stop or reduce risk" % result.max_leverage
    elif result.suggested_leverage <= 1.0:
        leverage_note = "≤ 1x — no leverage needed"
    else:
        leverage_note = "nearest whole: %dx" % int(-(-result.suggested_leverage // 1))

    lines = _header("Position Size")
    lines += [
        _row("Account balance", _money(result.account_balance)),
        _row("Risk per trade", "%.2f%% → %s" % (result.risk_pct, _money(result.risk_amount))),
        _row("Entry price", _money(result.entry_price)),
        _row("Stop-loss price", _money(result.stop_loss_price)),
        _row("Direction (from stop)", result.direction.upper()),
        _row("Stop distance", "%.2f%% (%s per unit)" % (result.stop_distance_pct, _money(result.stop_distance))),
        _rule(),
        _row("Position size", "%.6f units" % result.quantity),
        _row("Notional value", _money(result.notional)),
        _row("Max loss at stop", _money(result.max_loss)),
        _row("Suggested leverage", "%s  (%s)" % ("%.2fx" % result.suggested_leverage, leverage_note)),
        _rule(),
        _row("Note", "Excludes fees, funding and slippage · Not financial advice"),
    ]
    print("\n".join(lines))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="risk-toolkit",
        description="Crypto Futures Risk Toolkit — liquidation price, funding fee and position size calculators.",
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    liq = sub.add_parser("liq", help="liquidation price for a linear futures position")
    liq.add_argument("--side", choices=("long", "short"), default="long")
    liq.add_argument("--entry", type=float, required=True, help="entry price (USDT)")
    liq.add_argument("--leverage", type=float, required=True, help="leverage, %g to %g" % (MIN_LEVERAGE, MAX_LEVERAGE))
    liq.add_argument("--margin", type=float, default=1000.0, help="position margin (USDT), default 1000")
    liq.add_argument("--mmr", type=float, default=0.4, help="maintenance margin rate in percent, default 0.4")
    liq.add_argument("--mode", choices=("isolated", "cross"), default="isolated")
    liq.add_argument("--wallet", type=float, default=None, help="cross wallet balance (USDT), cross mode only")
    liq.add_argument("--unit", default="", help="quantity unit label, e.g. BTC")
    liq.set_defaults(func=_cmd_liq)

    fund = sub.add_parser("funding", help="funding fee projection")
    fund.add_argument("--notional", type=float, required=True, help="position size (USDT)")
    fund.add_argument("--rate", type=float, default=0.01, help="funding rate per interval in percent, default 0.01")
    fund.add_argument("--interval", type=float, default=8.0, help="funding interval in hours, default 8")
    fund.add_argument("--days", type=float, default=7.0, help="holding period in days, default 7")
    fund.add_argument("--side", choices=("long", "short"), default="long")
    fund.set_defaults(func=_cmd_funding)

    size = sub.add_parser("size", help="risk-based position size")
    size.add_argument("--balance", type=float, required=True, help="account balance (USDT)")
    size.add_argument("--risk", type=float, default=1.0, help="risk per trade in percent, default 1")
    size.add_argument("--entry", type=float, required=True, help="entry price (USDT)")
    size.add_argument("--stop", type=float, required=True, help="stop-loss price (USDT)")
    size.add_argument("--max-leverage", type=float, default=MAX_EXCHANGE_LEVERAGE, help="exchange leverage ceiling, default 125")
    size.set_defaults(func=_cmd_size)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
