"""Benchmark on the long daily history: hold spot BTC while it closes above its 200-day mean, else cash."""
import pandas as pd

from lab.longhist import long_bars, long_grid

META = {"family": "_baselines", "name": "btc_200d_long",
        "desc": "spot BTC above its 200-day mean, else cash; daily; long history from 2012", "params": {"n": 200}}
START = "2012-06-01"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx):
    c = long_bars(ctx, ["btc"])["close"]["btc"]
    on = (c > c.rolling(200).mean()).astype(float)
    return pd.DataFrame({"btc:spot": on}).iloc[200:]
