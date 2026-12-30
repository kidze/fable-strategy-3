"""The primary (neutral carry + residual strength book) with a market tilt: while BTC is in an up-trend the
book also holds an equal basket of the seven majors.

Tilt size = 0.5 x the BTC trend score when that score is positive, else nothing. The score is the mean
sign of BTC's daily close against its 20-, 50- and 100-day mean (values -1, -1/3, +1/3, +1).
The same tilt WITHOUT any ranking is its price-only twin (research/xsection/REPORT.md).
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

META = {"family": "xsection", "name": "alt1",
        "desc": "primary plus a long equal basket of the 7 majors (0.5 x BTC trend score) while BTC trends up",
        "params": {"carry_days": [3, 7, 14, 30], "resid_looks": [7, 14, 30, 60], "beta_days": [30, 90],
                   "tilt": 0.5, "btc_means": [20, 50, 100], "tranches": 6}}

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
    btc = ctx.close("1d")["btc"]
    trend = sum(np.sign(btc / btc.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
    trend = trend.reindex(c.index, method="ffill").fillna(0.0)
    basket = c.notna().astype(float).div(c.notna().sum(axis=1), axis=0)
    w = w + basket.mul(0.5 * trend.clip(lower=0.0), axis=0)
    return w.rolling(6, min_periods=1).mean().iloc[200:]
