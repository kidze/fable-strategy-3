"""Positioning family, the entry to stake: fade the all-account crowd, coin against coin, market-neutral.

Once a day at 01:00 UTC, for each of the seven majors:
  * take the daily mean of log(long accounts / short accounts) on the Binance perpetual;
  * measure how unusual it is for THAT coin: a trailing z-score, averaged over round settings
    (ratio smoothed 1, 3, 7 days; history of 30, 90, 180 days), so nothing is picked from a grid;
  * rank the tradable coins: long the coins whose crowd is least long for its own habit, short the
    coins whose crowd is most long. Half the book long, half short (gross 1);
  * hold the average of the last 3 daily books (each day a third turns over). This was set AFTER the one-day
    version failed the order-size mark on three ADA orders in holiday-thin hours; the one-day version scored
    higher and is reported beside this one.

The z-score matters: the raw ratio is above 1 almost always, so fading its LEVEL is mostly a short
position on the market (tested, research/positioning/REPORT.md). This book has no net position.

Positioning histories start 2021-12 for six of the seven coins: the window is shorter than the lab's usual
one (first positions in spring 2022). Rows the data pack flags as suspect are blanked.
"""
import numpy as np
import pandas as pd

from lab.tools import tradable
from strategies.positioning import _data as D

START = "2022-01-01"

PARAMS = {"smooth_days": (1, 3, 7), "windows": (30, 90, 180), "lag_days": 0, "hold": 3}
NEIGHBOURS = {"smooth_days": [(1, 2, 4), (3, 7, 14)],
              "windows": [(20, 60, 120), (45, 135, 270)],
              "lag_days": [1, 2],
              "hold": [2, 4]}
MIN_COINS = 4            # a market-neutral rank book needs at least this many coins

META = {"family": "positioning", "name": "final",
        "desc": "seven majors, market-neutral, daily: long the coins whose all-account long/short ratio is low for "
                "their own habit, short the high ones (trailing z, smooth 1/3/7d x window 30/90/180d averaged)",
        "params": PARAMS}


def crowd_z(x, smooth_days, windows):
    out = 0.0
    for s in smooth_days:
        for w in windows:
            out = out + D.level_z(x, w, s).clip(-3, 3)
    return out / (len(smooth_days) * len(windows))


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    z = crowd_z(D.crowd(ctx, "ls_acct_ratio"), p["smooth_days"], p["windows"])
    if p["lag_days"]:
        z = z.shift(p["lag_days"])
    ok = tradable(ctx)[list(z.columns)].reindex(z.index, method="ffill").fillna(False).astype(bool)
    x = (-z).where(ok).round(10)
    r = x.rank(axis=1, method="average")
    w = r.sub(r.mean(axis=1), axis=0)
    g = w.abs().sum(axis=1)
    w = w.div(g.where(g > 0), axis=0)
    w = w.where(x.count(axis=1) >= MIN_COINS, 0.0, axis=0).fillna(0.0)
    if p["hold"] > 1:
        w = w.rolling(p["hold"], min_periods=1).mean()
    w = w.where(ok, 0.0)                                   # an older day must not keep a coin that dropped out
    return w.loc[w.index >= pd.Timestamp("2021-12-15", tz="UTC")]
