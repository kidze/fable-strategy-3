"""Round-2 final of xsection/primary: the audited rule, no setting changed.

Seven majors ranked against each other on two things, market-neutral (0.5 long / 0.5 short).

1. Funding carry: long the coins whose summed funding over the last 3/7/14/30 days is lowest, short the
   highest (rank weights, the four windows averaged).
2. Residual strength: long the coins whose 7/14/30/60-day return, with beta x BTC's return taken out
   (beta from the last 30 or 90 daily returns), is highest; short the weakest.
Half of each. Rebuilt every 4 hours; a sixth of the book turns over each time (held one day, overlapping).

The only changes against primary.py (PROTOCOL, Additions, round 2):
  * liquidity rule (lab.tools.tradable): only tradable coins are ranked; a coin that is not tradable has
    a zero target at once (also in the older sixths); with fewer than 4 tradable coins nothing is held;
  * the ranked quantity is rounded to 10 decimals and ties share their average rank;
  * the settings are exposed for the judge.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.tools import tradable

BPD = 6                  # 4-hour bars per day
MIN_COINS = 4            # a market-neutral rank book needs at least this many coins

PARAMS = {"carry_days": [3, 7, 14, 30], "resid_looks": [7, 14, 30, 60], "beta_days": [30, 90],
          "tranches": 6, "carry_share": 0.5}
NEIGHBOURS = {"carry_days": [[2, 5, 10, 20], [5, 10, 21, 45]],
              "resid_looks": [[5, 10, 20, 40], [10, 21, 45, 90]],
              "beta_days": [[20, 60], [45, 135]],
              "tranches": [3, 9],
              "carry_share": [0.25, 0.75]}

META = {"family": "xsection", "name": "final",
        "desc": "primary + lab liquidity rule + averaged ties: market neutral, half funding-carry rank (3-30d), "
                "half BTC-residual strength rank (7-60d); 4h, 1-day tranches",
        "params": PARAMS}


def demean_rank(s):
    r = s.round(10).rank(axis=1, method="average")
    w = r.sub(r.mean(axis=1), axis=0)
    g = w.abs().sum(axis=1)
    w = w.div(g.where(g > 0), axis=0)
    w[s.count(axis=1) < MIN_COINS] = 0.0
    return w.fillna(0.0)


def carry_leg(ctx, c, ok, carry_days):
    f = ctx.funding()[MAJORS].fillna(0.0)
    f4 = f.groupby(f.index.ceil("4h")).sum().reindex(c.index).fillna(0.0).where(c.notna())
    out = 0
    for n in carry_days:
        out = out + demean_rank((-f4.rolling(n * BPD, min_periods=n * BPD).sum()).where(c.notna() & ok))
    return out / len(carry_days)


def resid_leg(ctx, c, ok, resid_looks, beta_days):
    lc = np.log(c)
    r1 = np.log(ctx.close("1d")[MAJORS]).diff()
    out = 0
    for bw in beta_days:
        beta = r1.rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(
            r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0).reindex(c.index, method="ffill")
        for L in resid_looks:
            ri = lc - lc.shift(L * BPD)
            out = out + demean_rank((ri - beta.mul(ri["btc"], axis=0)).where(ri.notna() & ok))
    return out / (len(beta_days) * len(resid_looks))


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c = ctx.close("4h")[MAJORS]
    # tradable at the decision time (index of tradable() = day ends, known then)
    ok = tradable(ctx)[MAJORS].astype(float).reindex(c.index, method="ffill").fillna(0.0) > 0.5
    share = p["carry_share"]
    w = (share * carry_leg(ctx, c, ok, p["carry_days"])
         + (1.0 - share) * resid_leg(ctx, c, ok, p["resid_looks"], p["beta_days"]))
    w = w.rolling(p["tranches"], min_periods=1).mean()
    w = w.where(ok, 0.0)                               # the older sixths may still carry a coin that dropped out
    w[ok.sum(axis=1) < MIN_COINS] = 0.0
    return w.iloc[200:]
