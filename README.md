<div align="center">

# Crypto Futures Risk Toolkit

**Three zero-dependency calculators every perpetual futures trader needs — before pressing the button:**
**liquidation price · funding fee · position size**

[![tests](https://github.com/hotand7-collab/crypto-futures-risk-toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/hotand7-collab/crypto-futures-risk-toolkit/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](pyproject.toml)
[![dependencies: 0](https://img.shields.io/badge/dependencies-0-10b981.svg)](pyproject.toml)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)

A pure Python library + CLI, and a single-file browser UI that runs offline.
No API keys, no network calls, no telemetry.

Maintained by the team behind **[Tridrift](https://tridrift.com)** — a 24/7 automated crypto futures trading bot operated by [Gomini Labs](https://gominilabs.com). The hosted version of these three calculators lives at **[tridrift.com/tools/](https://tridrift.com/tools/)**.

<img src="docs/web-preview-liquidation.png" alt="Liquidation price calculator in the single-file browser UI" width="820">

</div>

---

## What's inside

| Calculator | Question it answers | Python | CLI | Web |
|---|---|---|---|---|
| **Liquidation price** | At what price does my position get closed out — and how far is that from entry? | `estimate_liquidation()` | `risk-toolkit liq` | yes |
| **Funding fee** | What does a funding rate cost per interval, per day, per month and per year? | `funding_fee()` | `risk-toolkit funding` | yes |
| **Position size** | Given balance, risk % and stop-loss: exact quantity, notional value and leverage? | `position_size()` | `risk-toolkit size` | yes |

- **Python 3.10+** — standard library only, zero dependencies.
- **60 unit tests** (unittest, also runs under pytest) on Python 3.10 – 3.13 in GitHub Actions.
- **`web/index.html`** — one self-contained file, no build step, works offline, mobile-first.
- **MIT licensed** — use it, fork it, ship it.

---

## Quick start

```bash
git clone https://github.com/hotand7-collab/crypto-futures-risk-toolkit.git
cd crypto-futures-risk-toolkit

# 1) run the tests straight from the checkout (nothing to install)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 2) run the CLI straight from the checkout
PYTHONPATH=src python3 -m risk_toolkit liq --side long --entry 50000 --leverage 10 --margin 1000 --mmr 0.4

# 3) or install it — adds the `risk-toolkit` command
pip install -e .
risk-toolkit size --balance 1000 --risk 1 --entry 50000 --stop 49000
```

**Browser UI:** open [`web/index.html`](web/index.html) in any browser (double-click it — no server, no internet needed).
A hosted copy of the same three calculators also lives at **[tridrift.com/tools/](https://tridrift.com/tools/)**.

---

## CLI examples

### 1. Liquidation price

```console
$ risk-toolkit liq --side long --entry 50000 --leverage 10 --margin 1000 --mmr 0.4
Crypto Futures Risk Toolkit v1.0.0 · Liquidation Price
──────────────────────────────────────────────────────────────────
  Side                      LONG
  Margin mode               Isolated
  Entry price               $50,000.00
  Leverage                  10x
  Position margin           $1,000.00
  Notional size             $10,000.00
  Quantity                  0.200000
  Maintenance margin rate   0.40%
──────────────────────────────────────────────────────────────────
  Estimated liquidation     $45,180.72
  Distance to liquidation   9.64% (adverse move)
  Maintenance margin        $36.14
  Risk level                LOW
──────────────────────────────────────────────────────────────────
  Warning                   A 9.64% move against this position would liquidate it.
                            Fees and funding excluded · Not financial advice
```

Other flags: `--side short`, `--mode cross --wallet 2000` (cross wallet collateral), `--unit BTC`.

### 2. Funding fee

```console
$ risk-toolkit funding --notional 10000 --rate 0.01 --interval 8 --days 7
Crypto Futures Risk Toolkit v1.0.0 · Funding Fee
──────────────────────────────────────────────────────────────────
  Position size (notional)  $10,000.00
  Funding rate              +0.0100% per 8h
  Holding period            7 days
  Side                      LONG (pays positive funding)
──────────────────────────────────────────────────────────────────
  Per interval (8h)         +$1.00
  Per day                   +$3.00
  Per month (30 days)       +$90.00
  Over the holding period   +$21.00  (0.210% of notional)
  Annualized                +$1,095.00  (+10.95% of notional)
──────────────────────────────────────────────────────────────────
  Sign                      + = cost to you · - = you receive
```

Negative rates work too — `--rate -0.02` flips who pays whom.

### 3. Position size

```console
$ risk-toolkit size --balance 1000 --risk 1 --entry 50000 --stop 49000
Crypto Futures Risk Toolkit v1.0.0 · Position Size
──────────────────────────────────────────────────────────────────
  Account balance           $1,000.00
  Risk per trade            1.00% → $10.00
  Entry price               $50,000.00
  Stop-loss price           $49,000.00
  Direction (from stop)     LONG
  Stop distance             2.00% ($1,000.00 per unit)
──────────────────────────────────────────────────────────────────
  Position size             0.010000 units
  Notional value            $500.00
  Max loss at stop          $10.00
  Suggested leverage        0.50x  (≤ 1x — no leverage needed)
──────────────────────────────────────────────────────────────────
  Note                      Excludes fees, funding and slippage · Not financial advice
```

The direction is inferred from the stop: a stop below entry is a long, a stop above entry is a short.

---

## Python API

```python
from risk_toolkit import estimate_liquidation, funding_fee, position_size

liq = estimate_liquidation(
    entry_price=50_000, leverage=10, side="long", position_margin=1_000
)
liq.liquidation_price             # 45180.72289156626
liq.distance_to_liquidation_pct   # 9.638554216867472
liq.risk_level                    # 'low'
liq.notional                      # 10000.0
liq.quantity                      # 0.2
liq.maintenance_margin_usd        # 36.144578313253014

fund = funding_fee(notional=10_000, funding_rate_pct=0.01, interval_hours=8, holding_days=7)
fund.cost_per_day      # 3.0      (+ = cost to you, - = you receive)
fund.cost_per_month    # 90.0
fund.holding_period_cost  # 21.0
fund.annualized_pct    # 10.95

size = position_size(account_balance=1_000, risk_pct=1, entry_price=50_000, stop_loss_price=49_000)
size.direction          # 'long'
size.quantity           # 0.01
size.notional           # 500.0
size.max_loss           # 10.0
size.suggested_leverage # 0.5
```

Every function returns a frozen dataclass and raises `ValueError` with a readable message for invalid input.
There is also `liquidation_price(entry_price, leverage, side)` when you only need the price.

---

## Formulas & assumptions

### Liquidation price (linear USDT-margined futures, single position)

A position is liquidated when its equity equals its maintenance margin:

```
long :  margin + qty × (mark − entry) = qty × mark × mmr
short:  margin + qty × (entry − mark) = qty × mark × mmr
```

Solved for the mark price, with `margin = qty × entry / leverage` (isolated):

```
long :  entry × (1 − 1/leverage) / (1 − mmr)
short:  entry × (1 + 1/leverage) / (1 + mmr)
```

Cross margin backs the position with the whole wallet balance `W`:

```
long :  (entry × qty − W) / (qty × (1 − mmr))
short:  (entry × qty + W) / (qty × (1 + mmr))
```

With the whole wallet behind one position, isolated and cross give the same price — cross only differs
when extra collateral or more than one position exists.

> Exchanges use tiered maintenance-margin brackets, mark prices, fees and funding, so their liquidation
> engine can differ slightly. Treat this as a solid estimate, not an order-level guarantee.

### Funding fee

```
payment per interval = notional × funding rate
```

A positive rate means longs pay shorts; a negative rate means shorts pay longs. The calculator projects
per-interval, per-day (24 / interval), per-month (30 days) and per-year (365 days) cost, plus the cost
over the holding period.

### Position size

```
risk amount = account balance × risk %
quantity    = risk amount / |entry − stop-loss|
notional    = quantity × entry
leverage    = notional / account balance
```

Fees, funding and slippage are not included, so the real loss at the stop is slightly larger.

---

## Browser UI

<img src="docs/web-preview-mobile.png" alt="Mobile view of the Crypto Futures Risk Toolkit" width="300" align="right">

`web/index.html` is a single, self-contained file:

- three tabs — liquidation price, funding fee, position size — with instant results as you type;
- dark, mobile-first, zero external requests (no CDN, no fonts, no analytics);
- matches the Python results — same closed-form formulas.

| Liquidation | Funding | Position size |
|---|---|---|
| ![Liquidation](docs/web-preview-liquidation.png) | ![Funding](docs/web-preview-funding.png) | ![Size](docs/web-preview-size.png) |

<br clear="right">

---

## Tests

```console
$ PYTHONPATH=src python3 -m unittest discover -s tests -v
...
Ran 60 tests in 0.06s

OK
```

| Suite | What it covers |
|---|---|
| `tests/test_liquidation.py` | closed-form prices, long/short, 1x and 125x, cross vs isolated, equity == maintenance margin invariant, input validation, risk levels |
| `tests/test_funding.py` | 1, 2, 4 and 8-hour intervals, negative rates, long vs short sign, holding periods, validation |
| `tests/test_position_size.py` | long/short inference, risk amount, quantity, notional, leverage, max-leverage flag, validation |
| `tests/test_cli.py` | CLI output and error handling for all three commands, `python -m risk_toolkit` entry point |
| `tests/test_web_standalone.py` | the HTML stays single-file with no external assets, and keeps the same formulas |

GitHub Actions runs the suite on Python 3.10, 3.11, 3.12 and 3.13 on every push and pull request.

---

## Project layout

```
crypto-futures-risk-toolkit/
├── src/risk_toolkit/
│   ├── liquidation.py     # liquidation price + liquidation estimate
│   ├── funding.py         # funding fee projection
│   ├── position_size.py   # risk-based position size
│   └── cli.py             # `risk-toolkit` command line interface
├── tests/                 # 60 unittest tests (also run under pytest)
├── web/index.html         # single-file browser UI
├── docs/                  # screenshots used in this README
└── .github/workflows/tests.yml
```

---

## Contributing

Issues and pull requests are welcome — bug reports, extra exchange conventions (inverse contracts,
tiered maintenance margin), more currencies or localization. Run the tests before opening a PR:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Please keep the Python and the browser UI in sync: the same inputs must produce the same numbers,
and new formulas should come with tests.

## Disclaimer

These are educational calculators, **not financial advice**. Leveraged futures trading can lose your
entire balance. Always confirm numbers with your exchange's own calculator before trading.

## License

[MIT](LICENSE) © Tridrift

---

### A note from the maintainers

This toolkit is maintained by the team behind **[Tridrift](https://tridrift.com)** — an automated crypto
futures bot with three dedicated engines and a first month free.

If you would rather use a polished web UI, these three calculators are also hosted at
**[tridrift.com/tools/](https://tridrift.com/tools/)**. The toolkit itself is free, MIT-licensed, and stays
that way; everything in this repository runs locally with no account and no data leaving your machine.
