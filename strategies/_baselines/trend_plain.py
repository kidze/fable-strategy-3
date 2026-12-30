"""Benchmark: the plainest multi-coin trend book, untuned. The bar every new idea has to clear.

Seven majors, perps. Once a day at 00:00 UTC each coin gets the average sign of its close against
its 20-, 50- and 100-day mean (+1 long, -1 short), scaled to the same risk (30-day volatility),
one seventh of the account's risk each.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

META = {"family": "_baselines", "name": "trend_plain",
        "desc": "7 majors, sign of close vs 20/50/100-day mean, equal risk, long and short, daily",
        "params": {"means": [20, 50, 100], "vol_days": 30, "risk_per_coin": 0.5}}


def make_weights(ctx):
    c = ctx.close("1d")[MAJORS]
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
    vol = np.log(c).diff().rolling(30).std() * np.sqrt(365.0)
    w = sig * (0.5 / vol) / len(MAJORS)
    w = w.clip(-0.5, 0.5).where(c.notna()).fillna(0.0)
    return w.iloc[100:]
