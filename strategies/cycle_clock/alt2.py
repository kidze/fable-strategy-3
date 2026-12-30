"""primary.py plus a BTC perpetual short in the clock's weak phase, only as far as the trend is down.

long   spot: clock x trend x vol size (exactly primary.py)
short  perp: short_size x (1 - clock) x (1 - trend) x vol size
On the long daily grid the perp has no funding (none existed before 2019); the 2020-10 window uses real funding.
"""
import pandas as pd

from lab.longhist import long_grid
from strategies.cycle_clock import _clock as K

PARAMS = {"half": 90, "fast": 20, "vol_target": 0.6, "vol_days": 30, "short_size": 0.5}
NEIGHBOURS = {"half": [60, 120], "fast": [15, 30], "vol_target": [0.4, 0.9], "vol_days": [20, 60],
              "short_size": [0.25, 0.75]}
META = {"family": "cycle_clock", "name": "alt2",
        "desc": "BTC: primary's spot long, plus a half-size perp short while the halving clock is off and trend is down",
        "params": PARAMS}
START = "2016-07-10"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    cl = K.Clock(ctx)
    c = cl.c
    clock = sum(K.template(cl, half=int(round(p["half"] * m))) for m in (0.5, 1.0, 1.5)) / 3.0
    f = p["fast"]
    tr = K.trend(c, (f, int(round(f * 2.5)), f * 5))
    size = K.vol_size(c, p["vol_target"], p["vol_days"], cap=1.5)
    W = pd.DataFrame({"btc:spot": clock * tr * size,
                      "btc": -p["short_size"] * (1 - clock) * (1 - tr) * size}).dropna()
    return K.banded(W, 0.1)
