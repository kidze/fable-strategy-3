"""Benchmark: buy spot BTC once and hold."""
import pandas as pd

META = {"family": "_baselines", "name": "btc_hold", "desc": "buy spot BTC at the start and hold", "params": {}}


def make_weights(ctx):
    idx = ctx.close("1d").index
    w = pd.DataFrame({"btc:spot": 1.0}, index=idx[:1])
    return w
