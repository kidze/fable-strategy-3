"""Sweep 2: every input as a gate / dial on a plain trend book, on three surfaces.
 A  BTC spot long/flat plain trend, long grid 2012-06 to H
 B  7 majors spot long/flat plain trend, long grid 2018-01 to H
 C  trend_plain (7 majors perps long/short), 5-minute account 2020-10 to H
Modes: off0 = flat when off; off50 = half size when off; dir = on: longs only, off: shorts only (C);
dirh = on: shorts halved, off: longs halved (C)."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.longhist import long_bars, long_grid
from lab.engine import simulate
from lab.score import log_sweep
from strategies.macro_fed._signals import signal, NO_SETTING
from strategies.macro_fed._trend import long_trend
from strategies._baselines import trend_plain
from research.macro_fed.s1_names import NAMES, NS

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
surf = {}
for key, coins, start in (("A", ["btc"], "2012-06-01"), ("B", MAJORS, "2018-01-01")):
    W = long_trend(ctx, coins)
    surf[key] = dict(W=W.loc[u(start):], grid=long_grid(ctx, coins), start=u(start), delay=0)
surf["C"] = dict(W=trend_plain.make_weights(ctx), grid=None, start=u("2020-10-01"), delay=1)
MODES = {"A": ["off0", "off50"], "B": ["off0", "off50"], "C": ["off0", "off50", "dir", "dirh"]}


def apply(W, g, mode):
    g = g.reindex(W.index).fillna(1.0).to_numpy()[:, None]
    v = W.to_numpy(float)
    lo, sh = np.maximum(v, 0), np.minimum(v, 0)
    if mode == "off0":
        out = v * g
    elif mode == "off50":
        out = v * (0.5 + 0.5 * g)
    elif mode == "dir":
        out = lo * g + sh * (1 - g)
    else:
        out = lo * (0.5 + 0.5 * g) + sh * (1 - 0.5 * g)
    return pd.DataFrame(out, index=W.index, columns=W.columns)


def run(s, W):
    r = simulate(W, ctx, grid=s["grid"], start=s["start"], delay=s["delay"])
    d = r.daily()
    st = r.stats
    x = d.pct_change().dropna()
    mid = x.index[len(x) // 2]
    f = lambda y: y.mean() / y.std() * np.sqrt(365) if y.std() > 0 else 0.0
    return dict(cagr=st["cagr"], mdd=st["mdd_intrabar"], calmar=st["cagr"] / abs(st["mdd_intrabar"]),
                sharpe=st["sharpe"], sh1=f(x.loc[:mid]), sh2=f(x.loc[mid:])), d


base = {k: run(s, s["W"])[0] for k, s in surf.items()}
print("base", {k: {a: round(float(b), 2) for a, b in v.items()} for k, v in base.items()})
gates = {}
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
for nm in NAMES:
    for n in ([0] if nm in NO_SETTING else NS):
        gates[(nm, n)] = signal(ctx, nm, n or 63, days)

rows, curves = [], {k: {} for k in surf}
for (nm, n), g in gates.items():
    for k, s in surf.items():
        gi = g.reindex(s["W"].index.floor("1D"))
        gi.index = s["W"].index
        for mode in MODES[k]:
            m, d = run(s, apply(s["W"], gi, mode))
            rows.append({"name": nm, "n": n, "surf": k, "mode": mode, **m,
                         "d_sharpe": m["sharpe"] - base[k]["sharpe"], "d_calmar": m["calmar"] - base[k]["calmar"]})
            curves[k][f"{nm}_{n}_{mode}"] = d
t = pd.DataFrame(rows)
t.to_csv("scratch/macro_fed/s2_trend.csv", index=False)
for k in surf:
    line = log_sweep("macro_fed", f"s2_trend_{k}", t[t.surf == k],
                     what=f"30 macro inputs x look-back 42-252 days as gate/dial on plain trend, surface {k} (see s2_trend.py)",
                     curves=curves[k])
    print(k, "n", line["n_variants"], "median", {a: round(b, 3) for a, b in line["median"].items()}, "share_pos", line["share_positive"])
    print("   wf", {a: round(b, 3) for a, b in line["wf"]["stats"].items() if a != "by_year"},
          "avg", {a: round(float(b), 3) for a, b in line["wf"]["average_of_all"].items()})
pv = t.groupby(["name", "surf"])["d_sharpe"].mean().unstack()
pv["all"] = pv.mean(axis=1)
cm = t.groupby(["name", "surf"])["d_calmar"].mean().unstack()
pv = pv.join(cm.add_prefix("cal_"))
pv["share_up"] = t.groupby("name")["d_sharpe"].apply(lambda s: (s > 0).mean())
print(pv.sort_values("all", ascending=False).round(2).to_string())
pm = t.groupby(["mode", "surf"])["d_sharpe"].mean().unstack()
print(pm.round(3).to_string())
