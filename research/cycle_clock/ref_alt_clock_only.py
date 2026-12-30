"""Reference (not an entry): alt1.py with the clock leg ONLY, same sizing."""
import numpy as np
import pandas as pd
from lab.config import MAJORS
from lab.longhist import long_bars, long_grid
from strategies.cycle_clock import _clock as K

META = {"family": "cycle_clock", "name": "ref_alt_clock_only", "desc": "alt1 with the clock leg only", "params": {}}
START = "2016-07-10"
GRID = lambda ctx: long_grid(ctx, MAJORS)


def make_weights(ctx):
    cl = K.Clock(ctx)
    clock = sum(K.template(cl, half=h) for h in (45, 90, 135)) / 3.0
    bars = long_bars(ctx, MAJORS)["close"]
    s = clock.reindex(bars.index)
    listed = bars.rolling(100, min_periods=100).count() >= 100
    n = listed.sum(axis=1).replace(0, np.nan)
    W = {}
    for c in MAJORS:
        px = bars[c]
        leg = K.trend(px, (20, 50, 100)) if "clock" == "trend" else s
        w = leg * K.vol_size(px, 0.8, 30, cap=1.5)
        W[f"{c}:spot"] = w.where(listed[c], 0.0).fillna(0.0) / n
    W = pd.DataFrame(W).loc[clock.dropna().index[0]:].fillna(0.0)
    return K.banded(W, 0.02)
