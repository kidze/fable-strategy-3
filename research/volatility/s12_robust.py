import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *
P, S = perp_close(), spot_bars()["close"]

def per_coin(c, thr=(0.08, 0.12, 0.16), hold=24, total=1.0, win=24, step=1):
    r = c.pct_change(win, fill_method=None)
    r = r[r.index.hour % step == 0]
    lvl = 0.0
    for t in thr:
        lvl = lvl + ((r < -t).astype(float).rolling(f"{hold}h", min_periods=1).max() > 0).astype(float)
    W = lvl / len(thr) * total / 7
    return W.mask(~W.ne(W.shift(1)))

def mkt(c, thr=(0.07, 0.10, 0.13), **kw):
    return capit_w(c, thr=thr, step=kw.pop("step", 1), hold=kw.pop("hold", 24), **kw)

def blend(a, b):
    idx = a.index.union(b.index)
    W = 0.5 * a.ffill().fillna(0).reindex(idx).ffill() + 0.5 * b.ffill().fillna(0).reindex(idx).ffill()
    return W.mask(~W.ne(W.shift(1)))

V = {"market": (mkt(P), mkt(S)), "percoin": (per_coin(P), per_coin(S))}
V["blend"] = (blend(mkt(P), per_coin(P)), blend(mkt(S), per_coin(S)))
curves = {}
for k, (wp, ws) in V.items():
    for lab, res in (("perp", run(wp)), ("spot1720", spot_run(ws)), ("spot_delay1h", spot_run(ws, delay=1))):
        a = row(res)
        print(f"{k:8s} {lab:12s} cagr {a['cagr']:5.2f} mddib {a['mddib']:5.2f} calmar {a['calmar']:5.2f} sharpe {a['sharpe']:5.2f} h {a['h1s']:4.2f}/{a['h2s']:4.2f}",
              {y[1:]: round(v, 2) for y, v in a.items() if y.startswith('y')})
        if lab == "perp":
            curves[k] = res.daily().pct_change()
            # episodes: from first non-zero target to back to flat
            eq = res.equity; g = res.gross > 0.001
            st = g & ~g.shift(1, fill_value=False); eid = st.cumsum().where(g)
            ret = eq.pct_change().fillna(0.0)
            ep = ret.groupby(eid).apply(lambda x: np.prod(1 + x) - 1)
            top = ep.sort_values(ascending=False)
            tot = np.log1p(ep).sum()
            print(f"   episodes {len(ep)} mean {100*ep.mean():.2f}% median {100*ep.median():.2f}% win {(ep>0).mean():.2f} t {ep.mean()/ep.std()*np.sqrt(len(ep)):.2f} "
                  f"worst {100*ep.min():.1f}% | log growth {tot:.2f}, without best 5 {tot-np.log1p(top[:5]).sum():.2f}, without best 10 {tot-np.log1p(top[:10]).sum():.2f}, without best 20 {tot-np.log1p(top[:20]).sum():.2f}")
            d = res.daily(); dd = d / d.cummax() - 1
            print("   worst dd trough", str(dd.idxmin())[:10])
print(pd.DataFrame(curves).corr().round(2).to_string())
