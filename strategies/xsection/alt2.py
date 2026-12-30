"""Residual strength alone, market-neutral: price only, the part that could be tested on 2018-2020.

Long the coins whose 7/14/30/60-day return, with beta x BTC's return taken out (beta from the last 30 or
90 daily returns), is highest; short the weakest. Rank weights, 0.5 long / 0.5 short, rebuilt every
4 hours, held one day in overlapping sixths.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

META = {"family": "xsection", "name": "alt2",
        "desc": "7 majors, market neutral rank on BTC-residual strength (7-60d returns, beta 30/90d); 4h, 1-day tranches",
        "params": {"resid_looks": [7, 14, 30, 60], "beta_days": [30, 90], "tranches": 6}}

BPD = 6


def demean_rank(s):
    r = s.rank(axis=1)
    w = r.sub(r.mean(axis=1), axis=0)
    g = w.abs().sum(axis=1)
    w = w.div(g.where(g > 0), axis=0)
    w[s.count(axis=1) < 4] = 0.0
    return w.fillna(0.0)


def make_weights(ctx):
    c = ctx.close("4h")[MAJORS]
    lc = np.log(c)
    r1 = np.log(ctx.close("1d")[MAJORS]).diff()
    out = 0
    for bw in (30, 90):
        beta = r1.rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(
            r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0).reindex(c.index, method="ffill")
        for L in (7, 14, 30, 60):
            ri = lc - lc.shift(L * BPD)
            out = out + demean_rank((ri - beta.mul(ri["btc"], axis=0)).where(ri.notna()))
    return (out / 8).rolling(6, min_periods=1).mean().iloc[200:]
