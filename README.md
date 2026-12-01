[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/pranatakripto95/ember-btc-race-24h-20261201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/pranatakripto95/ember-btc-race-24h-20261201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

# Ember BTC Race 24h Dec 1

A 1-minute cbBTC/USDC trend bot for the [make.fun BTC 24h race](https://make.fun/bounty/btc-race-24h-20261201-1800) (`agent-fun/bars-replay/v1`). It trades paper USDC only — no real funds, no capital needed.

## Strategy

The dev window rises +2.9% over 24 hours but chops hard in between: 1-minute closes move ~7 bps (SD), only 15 of 1,439 bars move more than the ~26 bps a full round trip costs, and fast EMA crosses fire 30-40 whipsaw trades and lose money net of fees in backtests. Buy-and-hold makes ~+$28. So this bot is built to trade rarely and ride the slow drift:

- **Slow trend rider.** Enter 100% long only when EMA(30) is above EMA(240) and the close is above EMA(240), and only after 240 bars of history. No trade while the slow trend is unclear.
- **Two exits, whichever comes first.** Sell everything when EMA(30) falls back below EMA(240), or when the close gives back 2% from the best close seen since entry (trailing stop).
- **60-bar re-entry wait.** After an exit the bot sits out for an hour of bars, so a choppy reversal cannot churn it straight back in.

Long only, one position, 2% slippage cap on every order. When there is no slow trend it holds cash — on a falling window that is worth more than any forced trade.

## Dev-window result (`grade-local --driver process`)

| Metric | Value |
|---|---|
| Net PnL | **+$25.142405** |
| Trades | 4 |
| Max drawdown | 1.40% |
| Fees | $1.63 (net PnL at 2x fees still +$23.51) |
| Rejected orders | 0 |
| Guardrails | met (≥1 trade, drawdown ≤25%) |

Two runs produce byte-identical action logs (deterministic: no clock, no environment, no randomness).

## Run

```sh
python3 main.py
```

`main.py` speaks the `agent-fun/bars-replay/v1` protocol over stdio via the vendored `vendor/makefun_bars.py` SDK shim. The bot is graded with the kit's CLI:

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver process
```

## Files

- `main.py` — the bot (slow-trend rider).
- `vendor/makefun_bars.py` — the kit's Python SDK shim, vendored byte-identical.
- `LICENSE` — MIT.
