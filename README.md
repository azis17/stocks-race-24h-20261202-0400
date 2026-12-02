# Slow Dip-Accumulator — make.fun stocks race

Entry for the make.fun competition `stocks-race-24h-20261202-0400`
("Race a tokenized stock trading bot live for 24 hours").

## Strategy

The dev window shows four tokenized stocks drifting up only slightly
(+0.2% to +1.3% over 24h) while chopping sideways minute to minute, and
every active baseline that traded often lost money: one full round trip
costs ~42 bps in fee + slippage + impact, while per-minute moves are far
smaller. So this bot does the opposite of churning:

- It buys each asset in **8 small equal slices** (3.125% of equity each,
  25% per asset, fully invested by the end of the window) — a slow
  dollar-cost average into the drift.
- A slice fires early when the close is **≥ 15 bps below the previous
  slice's price** (buy the small dip), or at the latest **every 180 bars**
  (3 hours), so the schedule is guaranteed to complete and produce
  **32 filled buys** — comfortably above the race guardrail of 20 trades.
- It never sells except for one **disaster brake**: if equity has drawn
  down 20% from its peak *and* at least 20 trades are already banked, it
  liquidates everything and stops. In the dev window the drawdown never
  exceeded 1.5%, so the brake is pure tail insurance for the race window.

Everything is a deterministic function of the closes the harness sends:
no randomness, no wall clock, no environment reads. Long only, no
leverage, every buy sized under the 50%-of-equity position cap.

## Dev-window result (grade-local)

| Metric | Value |
|---|---|
| Net PnL | **+$3.50** |
| Trades | 32 |
| Fees | $2.00 |
| Max drawdown | 1.48% |
| Dev gate (PnL > $0) | ✅ pass |
| Guardrail (≥ 20 trades, DD ≤ 25%) | ✅ pass |

For comparison, the kit's buy-and-hold baseline made +$1.96 with 4 trades
(fails the trade guardrail) and every active baseline lost $31–$65.

## Files

- `main.py` — the bot (Python 3.13, stdlib only)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim

## License

MIT
