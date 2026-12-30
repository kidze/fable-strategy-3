"""Sweep 4: BTC + ETH spot. Trend yardstick per coin, with valuation dials (own reading or BTC's),
and a relative-value tilt towards whichever of the two is cheaper against its own history."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.longhist import long_bars
from lab.score import log_sweep
from research.cycle_value.lib import panel, indicators, pct, trend, vol, Scorer, show

ctx = Ctx()
days = pd.date_range(pd.Timestamp("2010-08-01", tz="UTC"), ctx.end.floor("1D"), freq="1D")
P, Q = {}, {}
for c in ("btc", "eth"):
    p = panel(ctx, c)
    x = indicators(p)
    q = pct(x)
    q["comp"] = q[["mvrv_now", "mayer", "wma200"]].mean(axis=1, skipna=False)
    P[c], Q[c] = p, q.reindex(days)
px = {c: long_bars(ctx, ["btc", "eth"])["close"][c].reindex(days) for c in ("btc", "eth")}
px["btc"] = P["btc"]["px"].reindex(days)
size = {c: (0.6 / vol(px[c], 30)).clip(upper=1.0) for c in px}
tr = {c: trend(px[c]) for c in px}
base = {c: (tr[c] * size[c]).fillna(0.0) for c in px}
S = Scorer(ctx, coins=("btc", "eth"), start="2018-09-01")


def book(wb, we):
    return pd.DataFrame({"btc:spot": wb.fillna(0.0).clip(0, 1), "eth:spot": we.fillna(0.0).clip(0, 1)})


rows, curves = [], {}


def add(lab, info, W):
    row, cv = S(W, curve=True)
    rows.append({"label": lab, **info, **row})
    curves[lab] = cv


add("yard_half_each", {"kind": "yardstick"}, book(0.5 * base["btc"], 0.5 * base["eth"]))
add("yard_btc_only", {"kind": "yardstick_btc"}, book(base["btc"], 0 * base["eth"]))
for src in ("own", "btc"):
    for c in ("mvrv_now", "wma200", "comp"):
        qs = {k: Q[k][c] if src == "own" else Q["btc"][c] for k in px}
        for hi in (0.8, 0.9):
            for cut in (0.5, 1.0):
                w = {k: 0.5 * base[k] * (1 - cut * (qs[k] > hi)) for k in px}
                add(f"rich {src} {c}>{hi} cut{cut}", {"kind": f"rich_{src}"}, book(w["btc"], w["eth"]))
        for lo in (0.1, 0.2):
            for f in (0.5, 1.0):
                gate = {k: (px[k] > px[k].rolling(50).mean()).astype(float) for k in px}
                w = {k: 0.5 * np.maximum(base[k], f * size[k] * (qs[k] < lo) * gate[k]) for k in px}
                add(f"floor {src} {c}<{lo} f{f}", {"kind": f"floor_{src}"}, book(w["btc"], w["eth"]))
# relative value: split the trend book towards the coin whose reading is lower
for c in ("mvrv_now", "wma200", "comp", "mvrv"):
    for k in (0.5, 1.0, 2.0, -1.0):
        gap = (Q["eth"][c] - Q["btc"][c]).fillna(0.0)          # positive = ETH richer than BTC
        sh_e = (0.5 - 0.5 * k * gap).clip(0.0, 1.0)
        add(f"rel {c} k{k}", {"kind": "relative" if k > 0 else "relative_control"},
            book((1 - sh_e) * base["btc"], sh_e * base["eth"]))

t = pd.DataFrame(rows)
line = log_sweep("cycle_value", "two_coins", t, curves=curves,
                 what="BTC+ETH spot: trend vt60 per coin with rich cut / cheap floor (own or BTC reading), "
                      "and a relative-value split; window from 2018-09")
st = line.get("wf", {}).get("stats", {})
print(f"n={len(t)} median cagr {100*t.cagr.median():.0f}% calmar {t.calmar.median():.2f} c_calmar {t.c_calmar.median():.2f}")
print("walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st})
g = t.groupby("kind", sort=False)[["cagr", "mdd", "calmar", "sharpe", "h1_calmar", "h2_calmar", "c_cagr", "c_mdd", "c_calmar", "c_sharpe"]].median()
show(g.reset_index())
