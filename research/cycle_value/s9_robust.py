"""Robustness of the ensemble ratchet: every setting moved, the history start moved, the same rule on
ETH (not used while building it), and a placebo for the on-chain-only pair."""
import itertools
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.longhist import long_bars
from lab.score import log_sweep
from research.cycle_value.lib import panel, indicators, trend, vol, Scorer, show

ctx = Ctx()
P = {c: panel(ctx, c) for c in ("btc", "eth")}
X = {c: indicators(P[c]) for c in P}


def ratchet(a, m, r, lo, hi, days):
    out = np.zeros(len(a))
    w, armed = 0.0, False
    for i in range(len(a)):
        if r[i] < lo and a[i] > m[i]:
            w, armed = min(1.0, w + 1.0 / days), False
        armed = armed or r[i] > hi
        if armed and a[i] < m[i]:
            w = max(0.0, w - 1.0 / days)
        out[i] = w
    return out


def ens(coin="btc", reads=("mvrv_now", "wma200", "puell"), lv=((0.1, 0.9), (0.2, 0.8), (0.3, 0.7)), days=(30, 90),
        ma=50, minp=365, hist=None, px=None, q_from=None):
    x = X[q_from or coin]
    if hist:
        x = x.loc[hist:]
    q = x[list(reads)].expanding(min_periods=minp).rank(pct=True)
    price = (P[coin]["px"] if px is None else px)
    q = q.reindex(price.index)
    a = price.to_numpy(float)
    m = price.rolling(ma).mean().to_numpy(float)
    parts = [ratchet(a, m, q[c].to_numpy(float), lo, hi, d) for c, (lo, hi), d in itertools.product(reads, lv, days)]
    return pd.Series(np.mean(parts, axis=0), index=price.index)


S = Scorer(ctx)


def W(w, col="btc:spot"):
    return pd.DataFrame({col: w.fillna(0.0).clip(0, 1)})


cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "c_cagr", "c_mdd", "c_calmar", "c_sharpe", "gross"]
variants = {"base": {}, "ma30": {"ma": 30}, "ma100": {"ma": 100}, "ma20": {"ma": 20},
            "days1": {"days": (1,)}, "days14": {"days": (14,)}, "days180": {"days": (180,)}, "days365": {"days": (365,)},
            "lv_tight": {"lv": ((0.05, 0.95), (0.1, 0.9), (0.15, 0.85))},
            "lv_wide": {"lv": ((0.3, 0.7), (0.4, 0.6), (0.5, 0.5))},
            "lv_asym_cheap": {"lv": ((0.1, 0.8), (0.2, 0.7), (0.3, 0.6))},
            "lv_asym_rich": {"lv": ((0.2, 0.9), (0.3, 0.9), (0.4, 0.8))},
            "minp730": {"minp": 730}, "minp1460": {"minp": 1460},
            "hist2012": {"hist": "2012-01-01"}, "hist2013": {"hist": "2013-01-01"}, "hist2015": {"hist": "2015-01-01"},
            "mvrv_only": {"reads": ("mvrv_now",)}, "puell_only": {"reads": ("puell",)},
            "wma_only": {"reads": ("wma200",)}, "mvrv_raw": {"reads": ("mvrv",)},
            "no_mvrv": {"reads": ("wma200", "puell")}, "no_puell": {"reads": ("mvrv_now", "wma200")},
            "no_wma": {"reads": ("mvrv_now", "puell")}, "plus_nvt": {"reads": ("mvrv_now", "wma200", "puell", "nvt")}}
rows, curves = [], {}
for name, kw in variants.items():
    row, cv = S(W(ens(**kw)), curve=True)
    rows.append({"label": name, **row})
    curves[name] = cv
t = pd.DataFrame(rows)
log_sweep("cycle_value", "ratchet_robust", t, curves=curves, what="ensemble ratchet with one setting moved at a time")
show(t[["label"] + cols], 40)

# weight and return by year for the base
w = ens()
r = curves["base"].pct_change()
yr = (1 + r).groupby(r.index.year).prod() - 1
hold = P["btc"]["px"].loc["2012-06-01":].pct_change()
hy = (1 + hold).groupby(hold.index.year).prod() - 1
print("\nyear  ratchet  BTC  mean-weight")
for y in yr.index:
    print(f"{y} {100*yr[y]:+7.0f}% {100*hy.get(y, np.nan):+6.0f}%   {w[w.index.year == y].mean():.2f}")

# replication on ETH (ETH's own readings; no Puell: ETH issuance changed with proof of stake in 2022)
eth_px = long_bars(ctx, ["eth"])["close"]["eth"]
full = P["eth"]["px"].copy()
full.loc[eth_px.dropna().index.intersection(full.index)] = eth_px.dropna().reindex(eth_px.dropna().index.intersection(full.index))
SE = Scorer(ctx, coins=("eth",), start="2018-09-01")
rows = []
for name, kw in {"eth own mvrv+wma": {"reads": ("mvrv_now", "wma200")}, "eth own mvrv": {"reads": ("mvrv_now",)},
                 "eth own wma": {"reads": ("wma200",)},
                 "eth traded on BTC readings": {"q_from": "btc"}}.items():
    w_e = ens("eth", px=full, **kw)
    rows.append({"label": name, **SE(W(w_e, "eth:spot"))})
    rows.append({"label": name + " / constant", **SE(W(pd.Series(w_e.loc['2018-09-01':].mean(), index=w_e.index), "eth:spot"))})
t2 = pd.DataFrame(rows)
log_sweep("cycle_value", "ratchet_eth", t2, what="the BTC ratchet applied to ETH (replication) with constant-weight controls")
show(t2[["label"] + cols], 40)

# placebo for the on-chain pair
p = P["btc"]
q = X["btc"][["mvrv_now", "puell"]].expanding(min_periods=365).rank(pct=True)
px = p["px"]
a, m = px.to_numpy(float), px.rolling(50).mean().to_numpy(float)
first = int(px.index.searchsorted(pd.Timestamp("2012-06-01", tz="UTC")))
rng = np.random.default_rng(7)
pl = []
for k in range(300):
    sh = int(rng.integers(180, len(px) - first - 180))
    parts = []
    for c in q.columns:
        z = q[c].to_numpy(float).copy()
        z[first:] = np.roll(z[first:], sh)
        parts += [ratchet(a, m, z, lo, hi, d) for (lo, hi) in ((0.1, 0.9), (0.2, 0.8), (0.3, 0.7)) for d in (30, 90)]
    pl.append(S(W(pd.Series(np.mean(parts, axis=0), index=px.index))))
pl = pd.DataFrame(pl)
log_sweep("cycle_value", "placebo_onchain_pair", pl, what="CONTROL: ratchet on MVRV+Puell shifted to wrong dates")
real = S(W(ens(reads=("mvrv_now", "puell"))))
for k in ("calmar", "sharpe", "h2_sharpe", "c_calmar", "c_sharpe"):
    print(f"placebo onchain pair {k:9s} real {real[k]:5.2f} median {pl[k].median():5.2f} p90 {pl[k].quantile(.9):5.2f} "
          f"beaten {float((pl[k] < real[k]).mean()):.0%}")
