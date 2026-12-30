"""volatility / alt1: the plain daily trend book with a capitulation override on top.

Daily at 00:00 UTC the plain trend book of the lab (strategies/_baselines/trend_plain.py, unchanged: 7 majors,
sign of close vs 20/50/100-day mean, equal risk, long and short). At any hour a market or coin crash (the rule
of volatility/primary) adds its long position on top, which covers shorts or adds longs for about a day.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from lab.config import MAJORS

_here = Path(__file__).resolve().parent


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_cap = _load(_here / "primary.py", "vol_primary")
_trend = _load(_here.parent / "_baselines" / "trend_plain.py", "vol_trend_plain")

PARAMS = {"sleeve": 1.0, "hold_h": 24, "depth": 1.0, "window_h": 24}
NEIGHBOURS = {"sleeve": [0.6, 1.5], "hold_h": [18, 36], "depth": [0.85, 1.15], "window_h": [18, 30]}
META = {"family": "volatility", "name": "alt1",
        "desc": "plain 20/50/100-day trend book plus a crash-buying override (volatility/primary rule) in one account",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    trend = _trend.make_weights(ctx)[MAJORS]
    cap = _cap.targets(ctx, window_h=p["window_h"], hold_h=p["hold_h"], check_h=1, depth=p["depth"])
    cap_changed = cap.ne(cap.shift(1)).any(axis=1)
    idx = trend.index.union(cap.index)
    t = trend.reindex(idx).ffill().fillna(0.0)
    k = cap.reindex(idx).ffill().fillna(0.0)
    send = idx.isin(trend.index) | idx.isin(cap.index[cap_changed])     # the daily rebalance, or a crash step on / off
    w = (t + p["sleeve"] * k)[send]
    return w.loc[w.index >= pd.Timestamp("2020-09-28", tz="UTC")]
