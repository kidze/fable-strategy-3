"""BTC spot valuation ratchet: accumulate in slices while cheap, lighten in slices after rich. See _core.py."""
import pandas as pd

from lab.longhist import long_grid
from strategies.cycle_value._core import ensemble, weights

READS = ("mvrv", "wma200", "puell")
PARAMS = {"ma": 50, "level": 0.2, "slice_days": 60, "min_history": 365}
NEIGHBOURS = {"ma": [30, 75], "level": [0.15, 0.25], "slice_days": [40, 90], "min_history": [270, 540]}
META = {"family": "cycle_value", "name": "primary",
        "desc": "spot BTC, long or cash: buy a slice on each cheap day (MVRV / 200-week / Puell expanding percentile, "
                "price above 50d mean), sell a slice on each day under the 50d mean once rich; average of 18 ratchets",
        "params": PARAMS}
START = "2012-06-01"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = ensemble(ctx, "btc", READS, **p)
    return weights(ctx, w)
