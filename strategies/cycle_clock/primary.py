"""BTC spot: halving-cycle clock AND a plain trend rule, sized by volatility. Long / cash.

clock  for today's day-since-halving, the average next-day return of the COMPLETED past cycles at that day, smoothed
       over +-half days: 1 when positive, else 0; three widths (half x 0.5, 1, 1.5) averaged. First value 2016-07-09.
trend  share of the 20 / 50 / 100 day means the close is above (the lab's plain trend windows).
size   clock x trend x min(1.5, vol_target / 30-day volatility).
"""
import pandas as pd

from lab.longhist import long_grid
from strategies.cycle_clock import _clock as K

PARAMS = {"half": 90, "fast": 20, "vol_target": 0.6, "vol_days": 30}
NEIGHBOURS = {"half": [60, 120], "fast": [15, 30], "vol_target": [0.4, 0.9], "vol_days": [20, 60]}
META = {"family": "cycle_clock", "name": "primary",
        "desc": "BTC spot: walk-forward halving clock x 20/50/100-day trend, 60% vol target, long/cash, daily",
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
    w = clock * tr * K.vol_size(c, p["vol_target"], p["vol_days"], cap=1.5)
    W = pd.DataFrame({"btc:spot": w}).dropna()
    return K.banded(W, 0.1)
