"""Sweep 1: the plain yardsticks, then each valuation reading ALONE: accumulate-when-cheap / lighten-when-rich."""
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
          f"c_calmar {t.c_calmar.median():.2f} share+ {(t.cagr>0).mean():.2f}")
    st, av = wf.get("stats", {}), wf.get("average_of_all") or {}
    print("   walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st},
          " average of all:", {k: round(float(av[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in av})
    return t


# ---- yardsticks ---------------------------------------------------------------------------------
v30 = vol(px, 30)
ys = [("hold", pd.Series(1.0, index=p.index), {}),
      ("t200", trend(px, (200,)), {}),
      ("tens", trend(px), {}),
      ("tens_vt60", trend(px) * (0.6 / v30).clip(upper=1), {}),
      ("tens_vt40", trend(px) * (0.4 / v30).clip(upper=1), {}),
      ("vt60_hold", (0.6 / v30).clip(upper=1), {})]
t = run("yardsticks", ys, "BTC hold, 200d trend, 20/50/100/200 ensemble, vol-targeted versions")
show(t)

# ---- each reading alone -------------------------------------------------------------------------
cols = ["mvrv", "mvrv_now", "mayer", "wma200", "ath", "puell", "nvt", "fng"]
for mode in ("expanding", "1460"):
    q = pct(x, mode)
    cheap, rich = [], []
    for c in cols:
        for lo in (0.1, 0.2, 0.35, 0.5):
            cheap.append((f"{c}<{lo}", (q[c] < lo).astype(float), {"ind": c, "lo": lo}))
        for hi in (0.7, 0.8, 0.9, 0.95):
            rich.append((f"{c}>{hi}", 1.0 - (q[c] > hi).astype(float), {"ind": c, "hi": hi}))
    for name, v in (("accumulate_only", cheap), ("lighten_only", rich)):
        t = run(f"{name}_{mode}", v, f"BTC spot, {name}, percentile mode {mode}, 8 readings x 4 levels")
        g = t.groupby("ind", sort=False)[["cagr", "mdd", "calmar", "sharpe", "c_cagr", "c_mdd", "c_calmar", "gross"]].median()
        show(g.reset_index())
