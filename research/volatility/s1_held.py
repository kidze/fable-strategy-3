"""Volatility-managed exposure on BTC held and on the equal-weight majors held."""
import numpy as np, pandas as pd
from research.volatility.common import *

b = daily()
c = b["close"]
r = np.log(c).diff()
rv1h = rv_daily_from_bars("1h")

def vol_est(kind):
    if kind.startswith("cc"):
        n = int(kind[2:]); return r.rolling(n, min_periods=max(3, n // 2)).std() * ANN
    if kind.startswith("ew"):
        h = int(kind[2:]); return r.ewm(halflife=h, min_periods=5).std() * ANN
    if kind.startswith("iv"):   # realised from 1h bars
        n = int(kind[2:]); return np.sqrt(rv1h.rolling(n, min_periods=max(1, n // 2)).mean() * 365.0).reindex(c.index)
    if kind == "har":
        d = rv1h; return np.sqrt((d + d.rolling(7).mean() + d.rolling(30).mean()) / 3 * 365.0).reindex(c.index)
    raise ValueError(kind)

KINDS = ["cc10", "cc20", "cc30", "cc60", "cc90", "ew5", "ew10", "ew20", "iv1", "iv3", "iv7", "iv30", "har"]
for uni, coins in (("btc", ["btc"]), ("eq7", MAJORS)):
    V = {}
    base = c[coins].notna().astype(float)
    base = base.div(base.sum(axis=1), axis=0).fillna(0.0)
    V["constant"] = (base * 0.5).iloc[100:]
    for k in KINDS:
        v = vol_est(k)[coins]
        w = (0.3 / v).clip(upper=1.5) * base
        V[k] = w.where(c[coins].notna()).fillna(0.0).iloc[100:]
    # DVOL (implied) as the estimate; BTC index for BTC, BTC+ETH mean as the market's
    iv = dvol("btc", c.index)
    ivm = (iv + dvol("eth", c.index)) / 2 if uni == "eq7" else iv
    V["dvol"] = base.mul((0.4 / ivm).clip(upper=1.5), axis=0).fillna(0.0).loc["2021-03-26":]
    sweep(f"held_{uni}", f"{uni} held, weight = 0.3/vol (cap 1.5) by vol estimate; constant = 0.5 held", V,
          sized=True)
