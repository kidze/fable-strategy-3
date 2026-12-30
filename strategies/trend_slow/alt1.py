"""BTC alone, spot long / flat, the same slow trend rule, on the long daily history from 2012.

The Bitstamp candle is published five minutes after the day ends, so a decision is stamped 00:05. The
daily grid cannot fill at 00:05: it fills at the NEXT day's open. These figures are therefore one whole
day late (conservative); a bot would in fact trade minutes after midnight."""
import pandas as pd

from lab.longhist import long_grid
from strategies.trend_slow._common import SPEEDS, band_filter, targets

PARAMS = {"speeds": SPEEDS, "vol_target": 0.5, "vol_days": 30, "smooth_days": 5, "band": 0.2, "btc_gate": 0}
NEIGHBOURS = {"speeds": [(7, 15, 35, 75, 150, 225), (15, 30, 75, 150, 300, 365)], "vol_target": [0.35, 0.7],
              "vol_days": [20, 60], "smooth_days": [3, 7], "band": [0.1, 0.3]}
META = {"family": "trend_slow", "name": "alt1",
        "desc": "BTC spot long/flat: net vote of 12 SMA+momentum rules (10-300d), vol-scaled, 5-day tranches, 20% band",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}
START = "2012-06-01"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = targets(ctx, ["btc"], p)
    w = band_filter(w.loc[w.index >= pd.Timestamp("2012-05-25", tz="UTC")], p["band"])
    w.columns = ["btc:spot"]
    w.index = w.index + pd.Timedelta("5min")
    last_day = (ctx.T if ctx.scope == "full" else ctx.H).floor("1D")      # the grid's last daily bar ends here
    return w.loc[w.index <= min(ctx.end, last_day)]
