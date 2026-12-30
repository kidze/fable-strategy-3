"""BTC spot: half the plain trend yardstick, half the valuation ratchet (entries from cheapness, exits from trend)."""
import pandas as pd

from lab.longhist import long_grid
from strategies.cycle_value._core import ensemble, weights, prices, trend_sized

READS = ("mvrv", "wma200", "puell")
PARAMS = {"share": 0.5, "target_vol": 0.6, "ma": 50, "level": 0.2, "slice_days": 60, "min_history": 365}
NEIGHBOURS = {"share": [0.35, 0.65], "target_vol": [0.45, 0.8], "ma": [30, 75], "level": [0.15, 0.25],
              "slice_days": [40, 90]}
META = {"family": "cycle_value", "name": "alt1",
        "desc": "spot BTC: 50% trend (share of 20/50/100/200d means the price is above, vol target 60%) + 50% the "
                "valuation ratchet of primary.py",
        "params": PARAMS}
START = "2012-06-01"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    cheap = ensemble(ctx, "btc", READS, ma=p["ma"], level=p["level"], slice_days=p["slice_days"],
                     min_history=p["min_history"])
    tr = trend_sized(prices(ctx, "btc"), p["target_vol"])
    w = (1.0 - p["share"]) * tr + p["share"] * cheap
    return weights(ctx, w)
