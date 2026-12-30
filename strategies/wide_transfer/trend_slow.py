"""Twin of strategies/trend_slow/final.py on the wide universe (a measurement; never a finalist)."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from strategies.trend_slow.final import FIRST, NEIGHBOURS, PARAMS, STAMP, band_filter, view
from strategies.wide_transfer._common import at_times, daily_closes, n_tradable, no_orders_in_halts, universe as uni

META = {"family": "wide_transfer", "name": "trend_slow",
        "desc": "trend_slow/final, same settings, on every liquid coin (spot for the 7, perpetuals for the rest)",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    w, coins, ok_days = uni(ctx, universe)
    c = daily_closes(ctx, w, coins)
    ok = at_times(ok_days, c.index + STAMP).set_axis(c.index)
    sig = view(c, p["speeds"])
    vol = np.log(c).diff().rolling(p["vol_days"], min_periods=max(10, p["vol_days"] // 2)).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1) if universe == "majors" else n_tradable(ok)
    x = (sig * (p["vol_target"] / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    x = x.rolling(p["smooth_days"], min_periods=1).mean()
    x = x.where(ok, 0.0)
    x = band_filter(x.loc[x.index >= FIRST], p["band"])
    x.index = x.index + STAMP
    x = x.loc[x.index <= ctx.end]
    x = no_orders_in_halts(w, x)
    x.columns = [f"{k}:spot" if k in MAJORS else k for k in x.columns]
    return x
