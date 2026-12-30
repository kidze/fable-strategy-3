"""volatility / alt2: at a market-wide crash buy only the three majors that fell the most.

Checked every hour. When the average 24-hour return of the seven majors is below -7% / -10% / -13% (a third of
the book per step), the money goes into the 3 coins with the worst 24-hour return at that moment, equal weight.
The names are chosen again only when the number of active steps changes. A step stays on until it has not been
true for 24 hours. Long only.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

PARAMS = {"window_h": 24, "hold_h": 24, "n_coins": 3, "depth": 1.0}
NEIGHBOURS = {"window_h": [18, 30], "hold_h": [18, 36], "n_coins": [2, 4], "depth": [0.85, 1.15]}
STEPS = (0.07, 0.10, 0.13)
META = {"family": "volatility", "name": "alt2",
        "desc": "market 24h crash (7/10/13% steps): buy the 3 biggest fallers of the majors, hold 24h after the last signal",
        "params": {**PARAMS, "steps": STEPS}}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c = ctx.bars("1h")["close"][MAJORS]
    ret = c.pct_change(p["window_h"], fill_method=None)
    market = ret.mean(axis=1)
    hold = f"{p['hold_h']}h"
    level = sum(((market < -t * p["depth"]).astype(float).rolling(hold, min_periods=1).max() > 0).astype(float)
                for t in STEPS) / len(STEPS)
    pick = ret.rank(axis=1, ascending=True, method="first") <= p["n_coins"]
    share = pick.astype(float).div(pick.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    w = share.mul(level, axis=0)
    w = w.where(level.ne(level.shift(1)), np.nan, axis=0)          # a row only when the step count changes
    return w.loc[w.index >= pd.Timestamp("2020-09-28", tz="UTC")]
