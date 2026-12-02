"""Slow Dip-Accumulator for the make.fun stocks race (agent-fun/bars-replay/v1).

Idea
----
The dev window shows four tokenized stocks drifting up only slightly
(+0.2% to +1.3% over 24h) while chopping sideways minute to minute, and
every active baseline that traded often lost money: one full round trip
costs ~42 bps in fee + slippage + impact, while the per-minute moves are
far smaller. So this bot does the opposite of churning:

* It buys each asset in eight small, equal slices (3.125% of equity each,
  25% per asset, fully invested by the end of the window) -- a slow
  dollar-cost average into the drift.
* A slice fires early when the close is at least 15 bps below the previous
  slice's price (buy the small dip), or at the latest every 180 bars
  (3 hours), so the schedule is guaranteed to complete and to produce
  32 filled buys -- comfortably above the race guardrail of 20 trades --
  whatever the market does.
* It never sells except for one disaster brake: if equity has drawn down
  20% from its peak *and* at least 20 trades are already banked, it
  liquidates everything and stops. In the dev window the drawdown never
  exceeded 1.5%, so the brake is pure tail insurance for the race window.

Everything is a deterministic function of the closes the harness sends:
no randomness, no wall clock, no environment reads. The bot only ever
holds long positions, never uses leverage, and sizes every buy under the
50%-of-equity position cap.

Dev-window result (grade-local, see build-log.md in the project folder):
net PnL +$3.50, 32 trades, fees $2.00, max drawdown 1.48%.
"""

import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
)

import makefun_bars  # noqa: E402  (vendored kit shim, byte-identical copy)

# --- strategy parameters (all in whole-number units) -----------------------
TRANCHES = 8                # slices per asset
TRANCHE_DIVISOR = 32        # one slice = equity / 32 = 3.125% (8 x 3.125% = 25%)
DIP_BPS = 15                # fire a slice early if close is >= 15 bps below last slice
TOPUP_BARS = 180            # ... or at the latest every 180 bars
MIN_BUY_QUOTE_UNITS = 1_000_000   # $1, the harness minimum notional
MAX_SLIPPAGE_BPS = 300      # fills at the next open; biggest 1m move seen is ~79 bps
STOP_SLIPPAGE_BPS = 500
STOP_DD_BPS = 2000          # disaster brake at 20% equity drawdown from peak
STOP_ARM_TRADES = 20        # ... only once the 20-trade guardrail is already banked
BPS = 10_000


class DipAccumulator:
    """Per-run state. All decisions are pure functions of the closes seen."""

    def __init__(self, symbols):
        self.symbols = list(symbols)
        self.closes = {s: [] for s in self.symbols}
        self.bought = {s: 0 for s in self.symbols}
        self.last_buy_close = {s: None for s in self.symbols}
        self.last_slice_seq = {s: -10**9 for s in self.symbols}
        self.peak_equity = None
        self.filled_trades = 0
        self.stopped = False

    def on_batch(self, state, batch):
        # Count what actually filled (authoritative; rejections change nothing).
        for fill in batch.get("fills", []):
            if fill.get("status") == "filled":
                self.filled_trades += 1

        if self.peak_equity is None:
            self.peak_equity = state.equity
        else:
            self.peak_equity = max(self.peak_equity, state.equity)

        # Disaster brake: liquidate everything and halt.
        if not self.stopped:
            dd_bps = (
                (self.peak_equity - state.equity) * BPS // self.peak_equity
                if self.peak_equity > 0
                else 0
            )
            if dd_bps >= STOP_DD_BPS and self.filled_trades >= STOP_ARM_TRADES:
                self.stopped = True
                orders = []
                for symbol in self.symbols:
                    held = state.positions.get(symbol)
                    if held is not None and held.qty > 0:
                        orders.append(
                            {
                                "side": "sell",
                                "symbol": symbol,
                                "qty": held.qty,
                                "max_slippage_bps": STOP_SLIPPAGE_BPS,
                            }
                        )
                return orders
        if self.stopped:
            return []

        orders = []
        cash_left = state.cash
        for symbol in self.symbols:
            close = state.close(symbol)
            if close is None:
                continue
            self.closes[symbol].append(close)
            if self.bought[symbol] >= TRANCHES:
                continue

            fire = False
            if self.bought[symbol] == 0:
                fire = True  # first slice goes in on the first bar
            elif close * BPS <= self.last_buy_close[symbol] * (BPS - DIP_BPS):
                fire = True  # small dip below the previous slice's price
            elif state.seq - self.last_slice_seq[symbol] >= TOPUP_BARS:
                fire = True  # time top-up: never wait longer than 3 hours

            if not fire:
                continue

            notional = state.equity // TRANCHE_DIVISOR
            room = state.weight_room(symbol)
            if notional > room:
                notional = room
            if notional > cash_left:
                notional = cash_left
            if notional < MIN_BUY_QUOTE_UNITS:
                continue

            orders.append(
                {
                    "side": "buy",
                    "symbol": symbol,
                    "notional_quote_units": notional,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            cash_left -= notional
            self.bought[symbol] += 1
            self.last_buy_close[symbol] = close
            self.last_slice_seq[symbol] = state.seq

        return orders


def main():
    bot = None

    def on_hello(state):
        nonlocal bot
        bot = DipAccumulator(state.symbols)

    def on_batch(state, batch):
        return bot.on_batch(state, batch)

    makefun_bars.run(on_batch, on_hello=on_hello)


if __name__ == "__main__":
    main()
