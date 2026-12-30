"""Sweep 2: valuation as a DIAL on top of the trend yardstick (ensemble trend x volatility target).

 rich     : cut the position by `cut` when the reading is above percentile `hi`
 boost    : multiply the position by 1+`add` when the reading is below percentile `lo`
 floor    : when cheap, hold at least `f` of the vol-sized position (with / without a 20- or 50-day confirmation)
 linear   : position x (1 + k (0.5 - reading percentile))
 speed    : when cheap or rich, follow the fast averages only (quicker in at lows, quicker out at tops)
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
px = p["px"]
S = Scorer(ctx)

q["comp4"] = q[["mvrv_now", "mayer", "wma200", "puell"]].mean(axis=1, skipna=False)
q["comp3"] = q[["mvrv_now", "wma200", "puell"]].mean(axis=1, skipna=False)
q["comp6"] = q[["mvrv_now", "mayer", "wma200", "puell", "ath", "nvt"]].mean(axis=1)
READ = ["mvrv_now", "mayer", "wma200", "puell", "ath", "nvt", "fng", "comp3", "comp4", "comp6"]

v = vol(px, 30)
TV = 0.6
size = (TV / v).clip(upper=1.5)                    # spot weight is clipped to 1 at the end
tr = trend(px)
base = (tr * size)


def W(w):
    return pd.DataFrame({"btc:spot": w.fillna(0.0).clip(0, 1)})


def run(name, variants, what):
    rows, curves = [], {}
    for lab, w, info in variants:
        row, cv = S(W(w), curve=True)
        rows.append({"label": lab, **info, **row})
        curves[lab] = cv
    t = pd.DataFrame(rows)
    line = log_sweep("cycle_value", name, t, what=what, curves=curves)
    wf = line.get("wf", {})
    print(f"\n== {name}: n={len(t)} median cagr {100*t.cagr.median():.0f}% calmar {t.calmar.median():.2f} "
          f"sharpe {t.sharpe.median():.2f} c_calmar {t.c_calmar.median():.2f} c_sharpe {t.c_sharpe.median():.2f}")
    st = wf.get("stats", {})
    print("   walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st})
    key = [c for c in t.columns if c in ("ind", "cut", "hi", "lo", "add", "f", "conf", "k")]
    g = t.groupby("ind", sort=False)[["cagr", "mdd", "calmar", "sharpe", "h2_calmar", "c_cagr", "c_mdd", "c_calmar", "c_sharpe"]].median()
    show(g.reset_index())
    return t


y, _ = S(W(base), curve=True)
print("yardstick tens_vt60:", {k: round(float(y[k]), 2) for k in ("cagr", "mdd", "calmar", "sharpe", "h2_calmar", "c_cagr", "c_mdd", "c_calmar", "c_sharpe")})

V = []
for c in READ:
    for hi in (0.7, 0.8, 0.9):
        for cut in (0.5, 1.0):
            V.append((f"{c}>{hi} cut{cut}", base * (1 - cut * (q[c] > hi)), {"ind": c, "hi": hi, "cut": cut}))
run("dial_rich", V, "trend ensemble vt60 x (1 - cut if reading percentile > hi), BTC spot")

V = []
for c in READ:
    for lo in (0.1, 0.2, 0.35):
        for add in (0.5, 1.0):
            V.append((f"{c}<{lo} add{add}", base * (1 + add * (q[c] < lo)), {"ind": c, "lo": lo, "add": add}))
run("dial_boost", V, "trend ensemble vt60 x (1 + add if reading percentile < lo), BTC spot")

V = []
for c in READ:
    for lo in (0.1, 0.2, 0.35):
        for f in (0.5, 1.0):
            for conf in (0, 20, 50):
                gate = 1.0 if conf == 0 else (px > px.rolling(conf).mean()).astype(float)
                fl = f * size * (q[c] < lo) * gate
                V.append((f"{c}<{lo} f{f} c{conf}", np.maximum(base, fl), {"ind": c, "lo": lo, "f": f, "conf": conf}))
run("dial_floor", V, "max(trend vt60, f x vol size when reading < lo, optionally only above 20/50d mean), BTC spot")

V = []
for c in READ:
    for k in (0.5, 1.0, 1.5, -0.5):
        V.append((f"{c} k{k}", base * (1 + k * (0.5 - q[c])).clip(lower=0), {"ind": c, "k": k}))
run("dial_linear", V, "trend vt60 x (1 + k (0.5 - reading percentile)); k<0 = control with the sign flipped")

fast = trend(px, (10, 20, 50))
V = []
for c in READ:
    for lo, hi in ((0.1, 0.9), (0.2, 0.8), (0.3, 0.7)):
        for side in ("cheap", "rich", "both"):
            m = pd.Series(False, index=p.index)
            if side in ("cheap", "both"):
                m |= q[c] < lo
            if side in ("rich", "both"):
                m |= q[c] > hi
            V.append((f"{c} {side} {lo}", tr.where(~m, fast) * size, {"ind": c, "lo": lo, "conf": side}))
t = run("dial_speed", V, "trend vt60, but fast averages (10/20/50) while the reading is extreme (cheap / rich / both)")
show(t.groupby(["conf"])[["cagr", "mdd", "calmar", "sharpe", "h2_calmar", "c_calmar", "c_sharpe"]].median().reset_index())
# control: the fast set ALL the time (no valuation at all)
for lab, w in (("fast_always", fast * size), ("slow_always", tr * size)):
    r = S(W(w))
    print(lab, {k: round(float(r[k]), 2) for k in ("cagr", "mdd", "calmar", "sharpe", "h2_calmar", "c_calmar", "c_sharpe")})
