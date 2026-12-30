import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *
P = perp_close()
cap = capit_w(P, thr=(0.07, 0.10, 0.13), step=1, hold=24)
tr = trend_plain_w()
full = tr.index.union(cap.index)
t = tr.reindex(full).ffill(); k = cap[MAJORS].ffill().fillna(0).reindex(full).ffill()
changed = full.isin(tr.index) | full.isin(cap.dropna(how="all").index)
V = {}
for a in (0.5, 1.0):
    for b in (0.0, 0.5, 1.0, 2.0):
        W = (a * t.fillna(0) + b * k.fillna(0)).loc[changed]
        V[f"trend{a}_capit{b}"] = W.loc["2020-09-20":]
sweep("capit_plus_trend", "plain trend book + capitulation sleeve in one account (diversification check)", V, sized=True)
