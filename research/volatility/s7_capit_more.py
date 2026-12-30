"""Trend gate neighbourhood, which coins to buy, entry delay, per-coin triggers."""
import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *

P, S = perp_close(), spot_bars()["close"]
B = dict(thr=(0.07, 0.10, 0.13), step=1, hold=24)

def gate(c, kind, n):
    d = c[c.index.hour == 0]; b = d["btc"]
    if kind == "ma":
        return b > b.rolling(n, min_periods=n // 2).mean()
    if kind == "mom":
        return b > b.shift(n)
    mr = (1 + d.pct_change(fill_method=None).mean(axis=1).fillna(0)).cumprod()
    return mr > mr.rolling(n, min_periods=n // 2).mean()

def table(name, what, items):
    rows, curves = [], {}
    for lab, (wp, ws) in items.items():
        res = run(wp); a = row(res)
        s = row(spot_run(ws)) if ws is not None else {}
        rows.append({"variant": lab, **{k: a[k] for k in ("cagr", "mdd", "mddib", "calmar", "sharpe", "h1s", "h2s", "gross")},
                     "s_cagr": s.get("cagr"), "s_mddib": s.get("mddib"), "s_sharpe": s.get("sharpe")})
        curves[lab] = res.daily()
    t = pd.DataFrame(rows)
    line = log_sweep("volatility", name, t, what=what, curves=curves)
    print("==", name)
    print(t.to_string(index=False, float_format=lambda x: f"{x:5.2f}"))
    print(" mean sharpe", round(t.sharpe.mean(), 2), "wf", {k: round(v, 2) for k, v in (line.get("wf", {}).get("stats") or {}).items() if k in ("cagr", "mdd", "calmar", "sharpe")})

# 1. trend gate
items = {}
for kind in ("ma", "mom", "mkt"):
    for n in (50, 75, 100, 150, 200):
        items[f"{kind}{n}"] = (capit_w(P, **B, gate=gate(P, kind, n)), capit_w(S, **B, gate=gate(S, kind, n)))
table("capit_trendgate", "ladder capitulation rule x trend gate", items)

# 2. which coins: the biggest fallers / the smallest fallers
def pick_w(c, mode, k, gate_=None):
    W = capit_w(c, **B, gate=gate_)
    r24 = c.pct_change(24, fill_method=None).reindex(W.index)
    rk = r24.rank(axis=1, ascending=(mode == "losers"))
    sel = (rk <= k)
    lvl = W.sum(axis=1, min_count=1)
    base = sel.astype(float).div(sel.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    out = base.mul(lvl, axis=0)
    return out.where(lvl.notna(), np.nan, axis=0)
items = {"all7": (capit_w(P, **B), capit_w(S, **B))}
for mode in ("losers", "holders"):
    for k in (2, 3, 4):
        items[f"{mode}{k}"] = (pick_w(P, mode, k), pick_w(S, mode, k))
table("capit_coins", "which coins to buy at a market-wide fall", items)

# 3. entry delay (knife filter): the same decisions, taken d hours later
items = {}
for d in (0, 1, 2, 4, 8, 12):
    def shift(c):
        W = capit_w(c, **B); W.index = W.index + pd.Timedelta(hours=d)
        return W[W.index <= ctx.end]
    items[f"delay{d}h"] = (shift(P), shift(S))
table("capit_delay", "capitulation entry and exit d hours later", items)

# 4. per-coin trigger instead of market-wide
def per_coin(c, thr, hold=24, total=1.0):
    r = c.pct_change(24, fill_method=None)
    lvl = 0.0
    for t in thr:
        lvl = lvl + ((r < -t).astype(float).rolling(hold, min_periods=1).max() > 0).astype(float)
    W = lvl / len(thr) * total / 7
    return W.mask(~W.ne(W.shift(1)))
items = {}
for thr in ((0.08, 0.12, 0.16), (0.10, 0.14, 0.18), (0.07, 0.10, 0.13), (0.12, 0.16, 0.20)):
    for tot in (1.0, 2.0):
        items[f"coin{'_'.join(str(int(x*100)) for x in thr)}_x{tot}"] = (per_coin(P, thr, total=tot), per_coin(S, thr, total=tot))
table("capit_percoin", "each coin bought on its own 24h fall (1/7 slot)", items)
