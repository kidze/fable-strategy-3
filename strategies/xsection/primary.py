"""Seven majors ranked against each other on two things, market-neutral (0.5 long / 0.5 short).

1. Funding carry: long the coins whose summed funding over the last 3/7/14/30 days is lowest, short the
   highest (rank weights, the four windows averaged).
2. Residual strength: long the coins whose 7/14/30/60-day return, with beta x BTC's return taken out
   (beta from the last 30 or 90 daily returns), is highest; short the weakest.
Half of each. Rebuilt every 4 hours; a sixth of the book turns over each time (held one day, overlapping).
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

META = {"family": "xsection", "name": "primary",
        "desc": "7 majors, market neutral: half funding-carry rank (3-30d), half BTC-residual strength rank (7-60d); 4h, 1-day tranches",
        "params": {"carry_days": [3, 7, 14, 30], "resid_looks": [7, 14, 30, 60], "beta_days": [30, 90], "tranches": 6}}

BPD = 6


def demean_rank(s):
    r = s.rank(axis=1)
    w = r.sub(r.mean(axis=1), axis=0)
    g = w.abs().sum(axis=1)
    w = w.div(g.where(g > 0), axis=0)
    w[s.count(axis=1) < 4] = 0.0
    return w.fillna(0.0)


def carry_leg(ctx, c):
    f = ctx.funding()[MAJORS].fillna(0.0)
    f4 = f.groupby(f.index.ceil("4h")).sum().reindex(c.index).fillna(0.0).where(c.notna())
    out = 0
    for n in (3, 7, 14, 30):
        out = out + demean_rank(-f4.rolling(n * BPD, min_periods=n * BPD).sum().where(c.notna()))
    return out / 4


def resid_leg(ctx, c):
    lc = np.log(c)
    r1 = np.log(ctx.close("1d")[MAJORS]).diff()
    out = 0
    for bw in (30, 90):
        beta = r1.rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(
            r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0).reindex(c.index, method="ffill")
        for L in (7, 14, 30, 60):
            ri = lc - lc.shift(L * BPD)
            out = out + demean_rank((ri - beta.mul(ri["btc"], axis=0)).where(ri.notna()))
    return out / 8


def make_weights(ctx):
    c = ctx.close("4h")[MAJORS]
    w = (carry_leg(ctx, c) + resid_leg(ctx, c)) / 2
    return w.rolling(6, min_periods=1).mean().iloc[200:]
