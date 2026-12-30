"""Sweep 3: cycle trades on BTC: valuation decides the ENTRY, valuation or trend decides the EXIT.

 entry : reading percentile < lo (optionally also price above its 50-day mean)
 exit  : rich      = reading percentile > hi
         trend200  = price under its 200-day mean, once it has been above it since the entry
         rich+fast = after the reading has been above hi since entry, price under its 50-day mean
         either    = rich or trend200
 'plus trend' variants hold the larger of the cycle position and half / all of the trend yardstick.
"""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.score import log_sweep
from research.cycle_value.lib import panel, indicators, pct, trend, vol, Scorer, show

ctx = Ctx()
p = panel(ctx)
x = indicators(p)
q = pct(x)
q["comp4"] = q[["mvrv_now", "mayer", "wma200", "puell"]].mean(axis=1, skipna=False)
px = p["px"]
S = Scorer(ctx)
size = (0.6 / vol(px, 30)).clip(upper=1.0)
base = trend(px) * size
ma50, ma200 = px.rolling(50).mean(), px.rolling(200).mean()


def machine(v, lo, hi, exit_kind, confirm):
    a, m50, m200 = px.to_numpy(float), ma50.to_numpy(float), ma200.to_numpy(float)
    r = v.to_numpy(float)
    out = np.zeros(len(a))
    on = False
    above = armed = False
    for i in range(len(a)):
        if not on:
            if r[i] < lo and (not confirm or a[i] > m50[i]):
                on, above, armed = True, False, False
        else:
            above = above or a[i] > m200[i]
            armed = armed or r[i] > hi
            x_rich = r[i] > hi
            x_tr = above and a[i] < m200[i]
            stop = {"rich": x_rich, "trend200": x_tr, "either": x_rich or x_tr,
                    "rich+fast": armed and a[i] < m50[i]}[exit_kind]
            if stop:
                on = False
        out[i] = float(on)
    return pd.Series(out, index=px.index)


def W(w):
    return pd.DataFrame({"btc:spot": w.fillna(0.0).clip(0, 1)})


rows, curves = [], {}
for c in ("mvrv_now", "mayer", "wma200", "puell", "comp4"):
    for lo in (0.1, 0.2, 0.3):
        for hi in (0.8, 0.9):
            for ex in ("rich", "trend200", "either", "rich+fast"):
                for conf in (0, 1):
                    st = machine(q[c], lo, hi, ex, conf)
                    for mix in ("alone", "plus_half_trend", "plus_trend"):
                        if mix == "alone":
                            w = st
                        elif mix == "plus_half_trend":
                            w = np.maximum(st * size, 0.5 * base)
                        else:
                            w = np.maximum(st * size * 0.5, base)
                        lab = f"{c} lo{lo} hi{hi} {ex} c{conf} {mix}"
                        row, cv = S(W(w), curve=True)
                        rows.append({"label": lab, "ind": c, "lo": lo, "hi": hi, "exit": ex, "conf": conf, "mix": mix, **row})
                        curves[lab] = cv
t = pd.DataFrame(rows)
line = log_sweep("cycle_value", "cycle_trade", t, curves=curves,
                 what="BTC spot state machine: enter when reading percentile < lo (+50d confirm), exit rich / 200d / "
                      "either / rich-then-50d; alone or floored on the trend yardstick")
wf = line.get("wf", {})
st = wf.get("stats", {})
print(f"n={len(t)} median cagr {100*t.cagr.median():.0f}% calmar {t.calmar.median():.2f} c_calmar {t.c_calmar.median():.2f}")
print("walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st})
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_calmar", "h2_calmar", "c_cagr", "c_mdd", "c_calmar"]
for key in ("mix", "exit", "conf", "ind", "lo"):
    g = t.groupby(["mix", key] if key != "mix" else ["mix"])[cols].median().reset_index()
    show(g)
