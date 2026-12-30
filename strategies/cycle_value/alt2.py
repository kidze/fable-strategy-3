"""The valuation ratchet of primary.py on two coins, half the account each: BTC and ETH (spot)."""
import pandas as pd

from lab.longhist import long_grid
from strategies.cycle_value._core import ensemble, weights

BTC_READS = ("mvrv", "wma200", "puell")
ETH_READS = ("mvrv", "wma200")           # no Puell for ETH: its issuance changed with proof of stake (2022)
PARAMS = {"ma": 50, "level": 0.2, "slice_days": 60, "min_history": 365, "eth_own": 0.5}
NEIGHBOURS = {"ma": [30, 75], "level": [0.15, 0.25], "slice_days": [40, 90], "min_history": [270, 540],
              "eth_own": [0.25, 0.75]}
META = {"family": "cycle_value", "name": "alt2",
        "desc": "spot BTC and ETH, half each, long or cash: the valuation ratchet; ETH follows the average of its own "
                "readings and BTC's cycle state",
        "params": PARAMS}
START = "2018-09-01"
GRID = lambda ctx: long_grid(ctx, ["btc", "eth"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    k = {x: p[x] for x in ("ma", "level", "slice_days", "min_history")}
    btc = ensemble(ctx, "btc", BTC_READS, **k)
    own = ensemble(ctx, "eth", ETH_READS, **k)
    on_btc = ensemble(ctx, "eth", BTC_READS, state_of="btc", **k)
    eth = p["eth_own"] * own + (1.0 - p["eth_own"]) * on_btc
    return pd.concat([weights(ctx, 0.5 * btc, "btc:spot"), weights(ctx, 0.5 * eth, "eth:spot")], axis=1)
