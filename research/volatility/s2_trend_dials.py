"""Dials on the plain trend book: each multiplies the book (or each coin) by a volatility-state factor."""
import numpy as np, pandas as pd
from research.volatility.common import *

b = daily(); c = b["close"]; hi, lo = b["high"], b["low"]
r = np.log(c).diff()
base = trend_plain_w()
idx = base.index
rv = lambda n: r.rolling(n, min_periods=max(3, n // 2)).std() * ANN
mret = market_return(c)
mrv = lambda n: mret.rolling(n, min_periods=max(3, n // 2)).std() * ANN

def mult(W, m):
    return W.mul(m.reindex(W.index).fillna(1.0), axis=0)

def pct(s, win=365):   # trailing percentile of the latest value
    return s.rolling(win, min_periods=180).rank(pct=True)

# --- 1. estimator of the per-coin sizing
V = {"base_cc30": base}
sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
def book(vol, rp=0.5):
    w = sig * (rp / vol) / len(MAJORS)
    return w.clip(-0.5, 0.5).where(c.notna()).fillna(0.0).iloc[100:]
for n in (5, 10, 20, 60, 90, 180):
    V[f"cc{n}"] = book(rv(n))
for h in (5, 10, 20, 40):
    V[f"ew{h}"] = book(r.ewm(halflife=h, min_periods=5).std() * ANN)
V["max_10_60"] = book(np.maximum(rv(10), rv(60)))
V["park20"] = book(np.sqrt((np.log(hi / lo) ** 2).rolling(20).mean() / (4 * np.log(2))) * ANN)
V["none_flat"] = (sig * 0.6 / len(MAJORS)).where(c.notna()).fillna(0.0).iloc[100:]
sweep("trend_sizing", "plain trend book, per-coin vol estimator used for sizing (and no vol sizing)", V)

# --- 2. market-level dials on the whole book
D = {"base": base}
for name, s in (("mv10", mrv(10)), ("mv30", mrv(30))):
    p = pct(s)
    D[f"{name}_cut_high80"] = mult(base, pd.Series(np.where(p > 0.8, 0.5, 1.0), index=p.index))
    D[f"{name}_cut_low20"] = mult(base, pd.Series(np.where(p < 0.2, 0.5, 1.0), index=p.index))
    D[f"{name}_linear_down"] = mult(base, 1.25 - p)
    D[f"{name}_linear_up"] = mult(base, 0.25 + p)
for a, z in ((3, 30), (5, 60), (10, 90)):
    q = mrv(a) / mrv(z)
    D[f"ratio{a}_{z}_cut_jump"] = mult(base, pd.Series(np.where(q > 1.5, 0.5, 1.0), index=q.index))
    D[f"ratio{a}_{z}_cut_quiet"] = mult(base, pd.Series(np.where(q < 0.75, 0.5, 1.0), index=q.index))
    D[f"ratio{a}_{z}_inverse"] = mult(base, (1.0 / q).clip(0.4, 1.6))
    D[f"ratio{a}_{z}_prop"] = mult(base, q.clip(0.4, 1.6))
vov = mrv(5).rolling(30).std() / mrv(5).rolling(30).mean()
p = pct(vov)
D["vov_cut_high"] = mult(base, pd.Series(np.where(p > 0.8, 0.5, 1.0), index=p.index))
D["vov_cut_low"] = mult(base, pd.Series(np.where(p < 0.2, 0.5, 1.0), index=p.index))
# book's own vol target
pr = (base.shift(1) * c.pct_change(fill_method=None).reindex(base.index)).sum(axis=1)
for n in (20, 60):
    pv = pr.rolling(n, min_periods=n // 2).std() * ANN
    for tgt in (0.2,):
        D[f"bookvol{n}"] = mult(base, (tgt / pv).clip(0.3, 2.0))
sweep("trend_market_dials", "plain trend book x market-vol state dial", D)

# --- 3. implied vol dials (from 2021-03; compare from 2021-04 on)
iv = (dvol("btc", c.index) + dvol("eth", c.index)) / 2
ivb = dvol("btc", c.index)
rvb30 = (r["btc"].rolling(30).std() * ANN + r["eth"].rolling(30).std() * ANN) / 2
gap = iv - rvb30
ivp = iv.expanding(min_periods=120).rank(pct=True)
gp = gap.expanding(min_periods=120).rank(pct=True)
d5 = iv / iv.shift(5) - 1
I = {"base": base}
def f(cond, v=0.5):
    return pd.Series(np.where(cond, v, 1.0), index=c.index)
I["iv_cut_high"] = mult(base, f(ivp > 0.8))
I["iv_cut_low"] = mult(base, f(ivp < 0.2))
I["iv_linear_down"] = mult(base, (1.25 - ivp).fillna(1.0))
I["iv_linear_up"] = mult(base, (0.25 + ivp).fillna(1.0))
I["iv_inverse"] = mult(base, (0.7 / iv).clip(0.4, 1.6))
I["gap_cut_high"] = mult(base, f(gp > 0.8))
I["gap_cut_low"] = mult(base, f(gp < 0.2))
I["gap_neg_cut"] = mult(base, f(gap < 0))
I["gap_pos_cut"] = mult(base, f(gap > 0.1))
I["ivjump_cut"] = mult(base, f(d5 > 0.15))
I["ivfall_cut"] = mult(base, f(d5 < -0.10))
sweep("trend_dvol_dials", "plain trend book x Deribit DVOL state dial, window from 2021-05", I,
      start=pd.Timestamp("2021-05-01", tz="UTC"))

# --- 4. per-coin compression / expansion dials
C = {"base": base}
for n, lb in ((20, 365), (10, 180)):
    width = (c.rolling(n).std() / c.rolling(n).mean())
    wp = width.rolling(lb, min_periods=120).rank(pct=True)
    for nm, fac in (("cut_tight", np.where(wp < 0.25, 0.5, 1.0)), ("cut_wide", np.where(wp > 0.75, 0.5, 1.0)),
                    ("boost_tight", np.where(wp < 0.25, 1.5, 1.0))):
        C[f"bb{n}_{nm}"] = base * pd.DataFrame(fac, index=c.index, columns=c.columns).reindex(base.index)
for a, z in ((3, 30), (10, 90)):
    q = rv(a) / rv(z)
    for nm, fac in (("cut_jump", np.where(q > 1.5, 0.5, 1.0)), ("cut_quiet", np.where(q < 0.75, 0.5, 1.0))):
        C[f"coin{a}_{z}_{nm}"] = base * pd.DataFrame(fac, index=c.index, columns=c.columns).reindex(base.index)
sweep("trend_coin_dials", "plain trend book x per-coin compression / vol-jump dial", C)
