"""BTC only, long daily history from 2012: spot long/flat plain trend sized by the Fed-and-liquidity score."""
import pandas as pd

from lab.longhist import long_grid
from strategies.macro_fed._gate import INPUTS, dial
from strategies.macro_fed._trend import long_trend

PARAMS = {"inputs": INPUTS, "lookbacks": (63, 126), "floor": 0.0}
NEIGHBOURS = {"lookbacks": [(42, 90), (90, 180)], "floor": [0.25, 0.5],
              "inputs": [("no_hike", "netliq_up"), ("no_hike", "m2_growth_up"), ("netliq_up", "m2_growth_up")]}
META = {"family": "macro_fed", "name": "alt2",
        "desc": "spot BTC long/flat trend (20/50/100d) x Fed-and-liquidity score (63/126d), long history 2012 to H",
        "params": {"inputs": list(INPUTS), "lookbacks": [63, 126], "floor": 0.0}}
START = "2012-06-01"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = long_trend(ctx, ["btc"])
    return w.mul(dial(ctx, w.index, p["inputs"], p["lookbacks"], p["floor"]), axis=0)
