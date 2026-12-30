"""Sweep 7: the ensemble ratchet (average over readings, levels and slice lengths: nothing picked) alone,
vol-sized, and blended with the trend yardstick in fixed shares. Plus: what the ratchet actually did."""
import itertools
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.score import log_sweep
from research.cycle_value.lib import panel, indicators, pct, trend, vol, Scorer, show

ctx = Ctx()
p = panel(ctx)
x = indicators(p)
px = p["px"]
S = Scorer(ctx)
base_q = pct(x)
ma50 = px.rolling(50).mean()


def ratchet(v, lo, hi, days, confirm=True):
    a, m50, r = px.to_numpy(float), ma50.to_numpy(float), v.to_numpy(float)
    out = np.zeros(len(a))
    w, armed = 0.0, False
    for i in range(len(a)):
        if r[i] < lo and (not confirm or a[i] > m50[i]):
            w, armed = min(1.0, w + 1.0 / days), False
        armed = armed or r[i] > hi
        if armed and a[i] < m50[i]:
            w = max(0.0, w - 1.0 / days)
        out[i] = w
    return pd.Series(out, index=px.index)


READS = ["mvrv_now", "wma200", "puell", "mayer", "nvt"]
LV = [(0.1, 0.9), (0.2, 0.8), (0.3, 0.7)]
DAYS = [30, 90]
parts = {(c, l, d): ratchet(base_q[c], l[0], l[1], d) for c, l, d in itertools.product(READS, LV, DAYS)}
ens = {k: sum(parts[(c, l, d)] for c in cs for l in LV for d in DAYS) / (len(cs) * len(LV) * len(DAYS))
       for k, cs in {"e3": ["mvrv_now", "wma200", "puell"], "e4": ["mvrv_now", "wma200", "puell", "mayer"],
                     "e5": READS, "e2": ["mvrv_now", "wma200"]}.items()}
v30 = vol(px, 30)
sizes = {"none": pd.Series(1.0, index=px.index), "vt60": (0.6 / v30).clip(upper=1.0), "vt80": (0.8 / v30).clip(upper=1.0)}
tr = trend(px)


def W(w):
    return pd.DataFrame({"btc:spot": w.fillna(0.0).clip(0, 1)})


rows, curves = [], {}
for (en, e), (sn, s), share in itertools.product(ens.items(), sizes.items(), (0.0, 0.25, 0.5, 0.75, 1.0)):
    t_part = tr * (0.6 / v30).clip(upper=1.0)
    w = (1 - share) * t_part + share * e * s
    lab = f"{en} {sn} share{share}"
    row, cv = S(W(w), curve=True)
    rows.append({"label": lab, "ens": en, "size": sn, "share": share, **row})
    curves[lab] = cv
t = pd.DataFrame(rows)
line = log_sweep("cycle_value", "ratchet_blend", t, curves=curves,
                 what="ensemble ratchet (not picked) x sizing rule, blended with trend-vt60 in fixed shares")
st = line.get("wf", {}).get("stats", {})
print("walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st},
      " picks:", line["wf"]["picks"])
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_calmar", "h2_calmar", "h1_sharpe", "h2_sharpe", "c_cagr", "c_mdd", "c_calmar", "c_sharpe"]
show(t.groupby("share")[cols].median().reset_index())
show(t[t.share == 1.0][["label"] + cols], 40)
show(t[(t.share == 0.5) & (t["size"] == "vt60")][["label"] + cols], 40)

a = curves["e4 vt60 share1.0"].pct_change()
b = curves["e4 vt60 share0.0"].pct_change()
print("daily corr ratchet vs trend: %.2f;  since 2020-10: %.2f" % (a.corr(b), a.loc["2020-10-01":].corr(b.loc["2020-10-01":])))

e = ens["e4"].loc["2012-06-01":]
print("\nensemble e4 ratchet weight at month ends where it changed by > 0.1:")
m = e.resample("MS").first()
last = -1
for d_, v_ in m.items():
    if abs(v_ - last) > 0.15:
        print(f"{d_:%Y-%m} {v_:.2f} px={px.loc[d_]:.0f}", end="; ")
        last = v_
print("\nweight at H:", round(float(e.iloc[-1]), 2))
