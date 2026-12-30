"""Implied volatility (DVOL) standalone: exposure dials on BTC+ETH held, DVOL-spike buying. From 2021-05."""
import numpy as np, pandas as pd
from research.volatility.common import *

start = pd.Timestamp("2021-05-01", tz="UTC")
d = daily(); c = d["close"][["btc", "eth"]]
r = np.log(c).diff()
iv = pd.DataFrame({k: dvol(k, c.index) for k in ("btc", "eth")})
rv30 = r.rolling(30).std() * ANN
rv7 = r.rolling(7).std() * ANN
ivp = iv.expanding(min_periods=60).rank(pct=True)
gap = iv - rv30
gp = gap.expanding(min_periods=60).rank(pct=True)
vov = (np.log(iv).diff()).rolling(30).std()
vovp = vov.expanding(min_periods=60).rank(pct=True)
half = 0.5

def W(on):
    return (on * half).where(iv.notna() & c.notna()).fillna(0.0).loc["2021-04-20":]

V = {"held_const": W(c.notna().astype(float))}
V["iv_low"] = W((ivp < 0.5).astype(float))
V["iv_high"] = W((ivp >= 0.5).astype(float))
V["iv_inverse"] = W((0.7 / iv).clip(upper=2.0))
V["gap_high"] = W((gp >= 0.5).astype(float))
V["gap_low"] = W((gp < 0.5).astype(float))
V["gap_pos"] = W((gap > 0).astype(float))
V["gap_neg"] = W((gap < 0).astype(float))
V["iv_falling7"] = W((iv < iv.shift(7)).astype(float))
V["iv_rising7"] = W((iv > iv.shift(7)).astype(float))
V["vov_low"] = W((vovp < 0.5).astype(float))
V["vov_high"] = W((vovp >= 0.5).astype(float))
for j in (0.05, 0.10, 0.15):
    for H in (1, 3, 5):
        trig = (iv / iv.shift(1) - 1) > j
        V[f"spike{int(j*100)}_h{H}_long"] = W((trig.astype(float).rolling(H, min_periods=1).max()))
for j in (0.15, 0.25):
    for H in (3, 5):
        trig = (iv / iv.shift(3) - 1) > j
        V[f"spike3d{int(j*100)}_h{H}_long"] = W((trig.astype(float).rolling(H, min_periods=1).max()))
t, _ = sweep("dvol_standalone", "BTC+ETH (0.5 each) exposure switched by DVOL state; DVOL spike buying", V, start=start)
