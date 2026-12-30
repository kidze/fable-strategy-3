"""volatility / final: buy a capitulation, hold one day (round 2 of volatility / primary).

The audited round-1 entry with one change: the lab-wide liquidity rule. Nothing is re-tuned.

Checked every hour (on the hourly close). Two definitions of a forced-selling day, half the book each:
 * MARKET: the average 24-hour return of the seven majors is below -7% / -10% / -13%: each step crossed puts a
   third of this half into the seven majors, equal weight.
 * COIN: a coin's own 24-hour return is below -8% / -12% / -16%: each step crossed puts a third of that coin's
   1/7 slot (of this half) into it.
A step stays on until it has not been true for 24 hours. Long only, otherwise in cash. Perpetuals, except that
BTC is bought on the SPOT market (the BTC perpetual's minimum order is too big for one step of a $2,000 account).

Liquidity rule (lab.tools.tradable): a coin gets a target only while it is tradable at the decision time. The
slot of a coin that is not tradable stays in cash; it is NOT handed to the other coins, and the signals (the
market average, the equal share) are computed exactly as in the audited entry.

All inputs are the past of each row; nothing depends on where the data ends.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.tools import tradable

PARAMS = {"window_h": 24, "hold_h": 24, "check_h": 1, "depth": 1.0}
NEIGHBOURS = {"window_h": [18, 30], "hold_h": [18, 36], "check_h": [2, 4], "depth": [0.75, 1.25]}
MARKET_STEPS = (0.07, 0.10, 0.13)
COIN_STEPS = (0.08, 0.12, 0.16)
META = {"family": "volatility", "name": "final",
        "desc": "after a 24h market or coin crash (7/10/13% and 8/12/16% steps) buy the liquid majors, hold 24h after "
                "the last signal",
        "params": {**PARAMS, "market_steps": MARKET_STEPS, "coin_steps": COIN_STEPS}}


def targets(ctx, window_h, hold_h, check_h, depth):
    """Target weight per coin at every check time (no thinning)."""
    c = ctx.bars("1h")["close"][MAJORS]
    ret = c.pct_change(window_h, fill_method=None)
    check = ret.index.hour % check_h == 0
    ret = ret[check]
    live = c[check].notna().astype(float)
    hold = f"{hold_h}h"

    def on(trig):
        return (trig.astype(float).rolling(hold, min_periods=1).max() > 0).astype(float)

    market = ret.mean(axis=1)
    m_level = sum(on(market < -t * depth) for t in MARKET_STEPS) / len(MARKET_STEPS)
    share = live.div(live.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    w_market = share.mul(m_level, axis=0)
    w_coin = sum(on(ret < -t * depth) for t in COIN_STEPS) / len(COIN_STEPS) / len(MAJORS)
    w = (0.5 * w_market + 0.5 * w_coin).where(c[check].notna(), 0.0)
    # lab-wide liquidity rule: known at day ends, carried forward to each decision
    ok = tradable(ctx)[MAJORS].reindex(w.index, method="ffill").fillna(False).astype(bool)
    return w.where(ok, 0.0)


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = targets(ctx, **p)
    # send a target only when it changes: NaN = leave the position alone
    w = w.mask(w.eq(w.shift(1))).rename(columns={"btc": "btc:spot"})
    return w.loc[w.index >= pd.Timestamp("2020-09-28", tz="UTC")]
