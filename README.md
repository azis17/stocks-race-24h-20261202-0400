# stocks-race-24h-20261202-0400

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/azis17/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/azis17/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

Slow Dip-Accumulator — a deterministic tokenized-stock trading bot for make.fun's "Race a tokenized stock trading bot live for 24 hours" bounty ($100 in USDC). It dollar-cost-averages into four tokenized stocks in 32 small slices, buying dips of 15+ bps, with a disaster brake at 20% drawdown. Dev-window grade-local: net PnL +$3.06, 32 trades, max drawdown 1.49%.

## Run it

```sh
node kit/cli/makefun.mjs grade-local --kit kit --bot repo --driver process
```

---

Entered on [make.fun](https://make.fun/?ref=esdtc2jx&utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards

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
| Net PnL | **+$3.06** |
| Trades | 32 |
| Fees | $2.00 |
| Max drawdown | 1.49% |
| Dev gate (PnL > $0) | ✅ pass |
| Guardrail (≥ 20 trades, DD ≤ 25%) | ✅ pass |

For comparison, the kit's buy-and-hold baseline made +$1.96 with 4 trades
(fails the trade guardrail) and every active baseline lost $31–$65.

## Files

- `main.py` — the bot (Python 3.13, stdlib only)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim

## License

MIT
