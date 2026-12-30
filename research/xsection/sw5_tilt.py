"""Sweep 12: a market tilt on top of the neutral book, each beside the same tilt with NO ranking (its twin)."""
from common import *
from signals import *

low_priority()
d = D()
c = d.c
ew = c.notna().astype(float).div(c.notna().sum(axis=1), axis=0)          # equal basket, gross 1
trend = w_trend_btc(d)
bases = {"carry": w_carry(d), "resid": w_resid(d), "carry+resid": (w_carry(d) + w_resid(d)) / 2}
bases["none"] = bases["carry"] * 0.0                                     # the twin: tilt alone

TILTS = {"flat": lambda w: w}
for k in (0.25, 0.5, 1.0):
    TILTS[f"trend_add_{k}"] = lambda w, k=k: w + ew.mul(k * trend, axis=0)
for m in (0.25, 0.5):
    TILTS[f"long_bias_{m}"] = lambda w, m=m: w + ew * m
    TILTS[f"trend_only_up_{m}"] = lambda w, m=m: w + ew.mul(m * trend.clip(lower=0), axis=0)

vs = []
for bn, b in bases.items():
    for tn, f in TILTS.items():
        vs.append(({"base": bn, "tilt": tn}, tranche(f(b).loc[b.index], 6)))
t, wf, cur = sweep(d, "market_tilt", vs,
                   what="neutral carry / residual books with a BTC-trend or constant-long overlay on the equal basket; base 'none' is the overlay alone (price-only twin)")
print(brief("market_tilt", t, wf))
print(t[["base", "tilt", "cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "avg_net"]].round(2).to_string(index=False))
