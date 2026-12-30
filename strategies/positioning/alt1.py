"""Positioning family, a different idea: FOLLOW the aggressive flow (not the crowd of accounts).

Once a day at 01:00 UTC, each of the seven majors on its own (long or short):
  * taker flow: the share of the day's perpetual dollars bought by takers;
  * premium: the daily mean of the perpetual's premium over its index;
  * each is averaged over 1, 3, 7 and 14 days and z-scored against its trailing 30, 90 and 180 days;
    all twelve are averaged, then the two halves (taker, premium) are averaged;
  * unusually strong buying / premium = long, unusually weak = short; 1/7 of the account per coin at most.

The price twin of this rule (the same formula on daily returns) does not make money, see the report.
The direction for the premium (follow, not fade) was settled by testing both: that is a hindsight choice.
Klines and premium index reach back to 2020, so the window is the lab's usual 2020-10 to H.
"""
import numpy as np
import pandas as pd

from lab.tools import tradable
from strategies.positioning import _data as D

PARAMS = {"smooth_days": (1, 3, 7, 14), "windows": (30, 90, 180), "premium_share": 0.5, "cap": 1.5, "hold": 1}
NEIGHBOURS = {"smooth_days": [(1, 2, 5, 10), (2, 5, 10, 21)],
              "windows": [(20, 60, 120), (45, 135, 270)],
              "premium_share": [0.25, 0.75],
              "cap": [1.0, 2.5],
              "hold": [2, 4]}

META = {"family": "positioning", "name": "alt1",
        "desc": "seven majors, each long or short, daily: follow taker buy share and perp premium, each as a "
                "trailing z (smooth 1/3/7/14d x window 30/90/180d averaged)",
        "params": PARAMS}


def flow_z(x, smooth_days, windows):
    out = 0.0
    for n in smooth_days:
        for w in windows:
            out = out + D.level_z(x, w, n).clip(-3, 3)
    return out / (len(smooth_days) * len(windows))


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    share = p["premium_share"]
    z = (1.0 - share) * flow_z(D.taker(ctx), p["smooth_days"], p["windows"]) \
        + share * flow_z(D.premium(ctx), p["smooth_days"], p["windows"])
    cols = list(z.columns)
    ok = tradable(ctx)[cols].reindex(z.index, method="ffill").fillna(False).astype(bool)
    w = (z.round(10).clip(-p["cap"], p["cap"]) / p["cap"] / len(cols)).fillna(0.0)
    if p["hold"] > 1:
        w = w.rolling(p["hold"], min_periods=1).mean()
    w = w.where(ok, 0.0)
    return w.loc[w.index >= pd.Timestamp("2020-07-01", tz="UTC")]
