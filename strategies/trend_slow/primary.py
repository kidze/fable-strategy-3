"""Seven majors, spot long / flat, slow trend (rule in _common.py). 2020-10 window, 5-minute account."""
import pandas as pd

from lab.config import MAJORS
from strategies.trend_slow._common import SPEEDS, band_filter, targets

PARAMS = {"speeds": SPEEDS, "vol_target": 0.5, "vol_days": 30, "smooth_days": 5, "band": 0.2, "btc_gate": 0}
NEIGHBOURS = {"speeds": [(7, 15, 35, 75, 150, 225), (15, 30, 75, 150, 300, 365)], "vol_target": [0.35, 0.7],
              "vol_days": [20, 60], "smooth_days": [3, 7], "band": [0.1, 0.3]}
META = {"family": "trend_slow", "name": "primary",
        "desc": "7 majors spot long/flat: net vote of 12 SMA+momentum rules (10-300d), vol-scaled, 5-day tranches, 20% band",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}
FIRST = pd.Timestamp("2020-09-23", tz="UTC")


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = targets(ctx, MAJORS, p)
    w = band_filter(w.loc[w.index >= FIRST], p["band"])
    w.columns = [f"{c}:spot" for c in w.columns]
    w.index = w.index + pd.Timedelta("5min")          # the daily candle is published a few minutes after 00:00
    return w.loc[w.index <= ctx.end]
