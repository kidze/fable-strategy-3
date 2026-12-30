"""Seven majors on BITCOIN's halving clock (no lag), each coin with its own trend and volatility size. Spot, long / cash.

clock  BTC's walk-forward clock as in primary.py, moved `lag` days (0 = the alts follow the same day).
coin   share of its 20 / 50 / 100 day means the close is above, x min(1.5, vol_target / 30-day volatility).
size   clock x coin, divided by the number of coins listed (100+ days of history).
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.longhist import long_bars, long_grid
from strategies.cycle_clock import _clock as K

PARAMS = {"half": 90, "fast": 20, "vol_target": 0.8, "vol_days": 30, "lag": 0}
NEIGHBOURS = {"half": [60, 120], "fast": [15, 30], "vol_target": [0.6, 1.1], "vol_days": [20, 60], "lag": [-45, 45]}
META = {"family": "cycle_clock", "name": "alt1",
        "desc": "7 majors spot: BTC's walk-forward halving clock x each coin's trend, vol sized, equal share, daily",
        "params": PARAMS}
START = "2016-07-10"
GRID = lambda ctx: long_grid(ctx, MAJORS)


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    cl = K.Clock(ctx)
    clock = sum(K.template(cl, half=int(round(p["half"] * m))) for m in (0.5, 1.0, 1.5)) / 3.0
    bars = long_bars(ctx, MAJORS)["close"]
    lag = int(p["lag"])
    if lag >= 0:
        s = clock.copy()
        s.index = s.index + pd.Timedelta(days=lag)
    else:
        s = clock.shift(lag).ffill()        # alts leading: the clock is a calendar, its values are known ahead
    s = s.reindex(bars.index)
    f = p["fast"]
    listed = bars.rolling(100, min_periods=100).count() >= 100
    n = listed.sum(axis=1).replace(0, np.nan)
    W = {}
    for c in MAJORS:
        px = bars[c]
        w = K.trend(px, (f, int(round(f * 2.5)), f * 5)) * K.vol_size(px, p["vol_target"], p["vol_days"], cap=1.5)
        W[f"{c}:spot"] = (s * w.where(listed[c], 0.0).fillna(0.0)) / n
    W = pd.DataFrame(W).loc[clock.dropna().index[0]:]
    W = W.where(s.reindex(W.index).notna(), np.nan).fillna(0.0)
    return K.banded(W, 0.02)
