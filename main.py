"""Ember BTC Race 24h — slow-trend rider for cbBTC/USDC, 1-minute bars.

Idea, in one paragraph: on 1-minute bars Bitcoin mostly chops sideways and
only occasionally trends for hours. A fast trend signal fires dozens of
whipsaw trades and every round trip costs roughly 26-40 bps in fee, slippage
and pool impact, so it bleeds. This bot therefore trades rarely and only
when a slow trend is unambiguous: a 30-bar EMA above a 240-bar EMA, with the
price itself above the slow EMA. It then rides the whole position until the
fast EMA falls back below the slow one, or the price gives back 2% from the
best close seen since entry. After an exit it waits 60 bars before it may
re-enter, so a choppy reversal cannot churn it back in immediately. When no
slow trend exists it simply holds cash, which on a falling window is worth
more than any forced trade.

Protocol: agent-fun/bars-replay/v1, via the kit shim vendored under vendor/.
Standard library only. No clock, no network, no files, no randomness, so two
runs on the same bars produce byte-identical replies.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars  # noqa: E402

SYMBOL = "CBBTC"

# Trend lengths (bars). 30 is fast enough to catch a multi-hour move, 240 is
# slow enough that intraday chop rarely flips it.
FAST_LEN = 30
SLOW_LEN = 240
# Bars that must pass after an exit before a new entry is allowed.
REENTRY_WAIT = 60
# Trailing give-back from the best close since entry, as a fraction.
TRAIL_FRACTION = 0.02
# Largest move from the latest close the bot will accept on a fill.
MAX_SLIPPAGE_BPS = 200


class SlowTrend:
    """Keeps the two EMAs and the entry-peak / last-exit bookkeeping."""

    def __init__(self):
        self.fast_ema = None
        self.slow_ema = None
        self.fast_alpha = 2.0 / (FAST_LEN + 1)
        self.slow_alpha = 2.0 / (SLOW_LEN + 1)
        self.peak_close = 0
        self.last_exit_seq = -10 ** 9
        self.was_holding = False

    def note_close(self, close):
        if self.fast_ema is None:
            self.fast_ema = float(close)
            self.slow_ema = float(close)
        else:
            self.fast_ema += self.fast_alpha * (close - self.fast_ema)
            self.slow_ema += self.slow_alpha * (close - self.slow_ema)

    def trend_up(self, close):
        return (
            self.fast_ema is not None
            and self.fast_ema > self.slow_ema
            and close > self.slow_ema
        )

    def trend_down(self):
        return (
            self.fast_ema is not None
            and self.fast_ema < self.slow_ema
        )

    def should_exit(self, close):
        """True when the trend has broken or the trailing stop is hit."""
        if self.trend_down():
            return True
        return close < self.peak_close * (1.0 - TRAIL_FRACTION)


BOT = SlowTrend()


def on_batch(state, batch):
    bar = state.latest.get(SYMBOL)
    if bar is None:
        return []
    close = int(bar["c"])
    BOT.note_close(close)

    holding = state.positions.get(SYMBOL)
    qty = holding.qty if holding is not None else 0

    if qty > 0:
        if not BOT.was_holding:
            BOT.peak_close = close
        if close > BOT.peak_close:
            BOT.peak_close = close
        BOT.was_holding = True
        if BOT.should_exit(close):
            BOT.last_exit_seq = state.seq
            BOT.was_holding = False
            BOT.peak_close = 0
            return [
                {
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            ]
        return []

    BOT.was_holding = False
    # The slow EMA needs a full window of bars before it means anything, and
    # a fresh exit needs time to prove it was not just a one-bar dip.
    if state.seq < SLOW_LEN:
        return []
    if state.seq - BOT.last_exit_seq < REENTRY_WAIT:
        return []
    if not BOT.trend_up(close):
        return []
    if state.cash < 1_000_000:  # below 1 USDC: nothing worth buying
        return []
    return [
        {
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": state.cash,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }
    ]


makefun_bars.run(on_batch)
