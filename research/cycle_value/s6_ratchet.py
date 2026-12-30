"""Sweep 6: the investing ratchet on BTC. Buy a slice each day the reading is cheap, sell a slice each day
it is rich (or the trend is broken after it was rich), otherwise hold what is there. Also the same cycle
trade with a trailing 4-year percentile instead of the expanding one (shrinking swings)."""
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
size = (0.6 / vol(px, 30)).clip(upper=1.0)
base = trend(px) * size
ma50 = px.rolling(50).mean()
QS = {"exp": pct(x), "r1460": pct(x, "1460")}
for q in QS.values():
    q["comp3"] = q[["mvrv_now", "wma200", "puell"]].mean(axis=1, skipna=False)


def ratchet(v, lo, hi, days, sell, confirm):
    a, m50, r = px.to_numpy(float), ma50.to_numpy(float), v.to_numpy(float)
    out = np.zeros(len(a))
    w, armed = 0.0, False
    for i in range(len(a)):
        if r[i] < lo and (not confirm or a[i] > m50[i]):
            w, armed = min(1.0, w + 1.0 / days), False
        armed = armed or r[i] > hi
        if sell == "rich" and r[i] > hi:
            w = max(0.0, w - 1.0 / days)
        elif sell == "rich+fast" and armed and a[i] < m50[i]:
            w = max(0.0, w - 1.0 / days)
        out[i] = w
    return pd.Series(out, index=px.index)


def W(w):
    return pd.DataFrame({"btc:spot": w.fillna(0.0).clip(0, 1)})


rows, curves = [], {}
for mode, q in QS.items():
    for c in ("mvrv_now", "wma200", "puell", "comp3"):
        for lo, hi in ((0.1, 0.9), (0.2, 0.8), (0.3, 0.7)):
            for days in (1, 30, 90):
                for sell in ("rich", "rich+fast"):
                    for conf in (0, 1):
                        r = ratchet(q[c], lo, hi, days, sell, conf)
                        for mix in ("alone", "plus_trend"):
                            w = r if mix == "alone" else np.maximum(r * size * 0.5, base)
                            lab = f"{mode} {c} {lo}/{hi} d{days} {sell} c{conf} {mix}"
                            row, cv = S(W(w), curve=True)
                            rows.append({"label": lab, "mode": mode, "ind": c, "lo": lo, "days": days, "sell": sell,
                                         "conf": conf, "mix": mix, **row})
                            curves[lab] = cv
t = pd.DataFrame(rows)
for mix in ("alone", "plus_trend"):
    sub = t[t.mix == mix]
    line = log_sweep("cycle_value", f"ratchet_{mix}", sub, curves={k: curves[k] for k in sub.label},
                     what=f"BTC spot accumulate/lighten ratchet ({mix}): percentile mode x reading x levels x "
                          "slice days x sell rule x 50d confirm")
    st = line.get("wf", {}).get("stats", {})
    print(f"{mix}: n={len(sub)} median cagr {100*sub.cagr.median():.0f}% calmar {sub.calmar.median():.2f} "
          f"c_calmar {sub.c_calmar.median():.2f}  wf:",
          {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st})
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_calmar", "h2_calmar", "c_cagr", "c_mdd", "c_calmar"]
for key in ("mode", "ind", "days", "sell", "conf", "lo"):
    show(t.groupby(["mix", key])[cols].median().reset_index())
