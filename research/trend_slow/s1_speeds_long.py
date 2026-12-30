"""Sweep 1: which speed carried spot BTC long / flat since 2012, rule by rule; with and without
volatility scaling. Long daily grid."""
import sys

import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
rows, curves = [], {}
for kind in ["sma", "tsmom", "cross", "ema", "brk", "brkx"]:
    for n in [10, 20, 30, 50, 75, 100, 150, 200, 250, 300, 365]:
        for vt in [None, 0.5]:
            W = lib.build(ctx, coins=["btc"], kinds=(kind,), speeds=(n,), mode="lf", vol_target=vt, cap=1.0)
            res = lib.run_long(ctx, W)
            m = lib.measures(res, eras=True)
            rows.append({"kind": kind, "n": n, "vt": vt or 0, **m})
            curves[f"{kind}_{n}_vt{vt or 0}"] = res.daily()
# the yardstick: BTC held all the time
res = lib.run_long(ctx, lib.build(ctx, coins=["btc"], mode="hold"))
hold = lib.measures(res, eras=True)
t = pd.DataFrame(rows)
line = log_sweep("trend_slow", "s1_btc_speeds_long", t, curves=curves,
                 what="spot BTC long/flat 2012-06..H: 6 trend rules x 11 speeds x vol scaling on/off (cap 1x)",
                 note="long daily grid")
print("n", len(t), "median calmar", round(t.calmar.median(), 2), "median sharpe", round(t.sharpe.median(), 2))
print("WF", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in line["wf"]["stats"].items() if k != "by_year"})
print("avg of all", {k: round(v, 3) for k, v in line["wf"]["average_of_all"].items()})
print("HOLD", {k: round(hold[k], 2) for k in ["cagr", "mdd", "calmar", "sharpe", "e2012_16_sharpe", "e2017_20_sharpe", "e2021_25_sharpe"]})
pd.options.display.width = 200
g = t.groupby("n")[["e2012_16_sharpe", "e2017_20_sharpe", "e2021_25_sharpe", "sharpe", "calmar", "e2021_25_calmar"]].mean()
print("by speed (mean over rules and vol settings)\n", g.round(2).to_string())
g = t.groupby("kind")[["e2012_16_sharpe", "e2017_20_sharpe", "e2021_25_sharpe", "sharpe", "calmar", "orders_per_week"]].mean()
print(g.round(2).to_string())
g = t.groupby("vt")[["e2012_16_sharpe", "e2017_20_sharpe", "e2021_25_sharpe", "sharpe", "calmar", "cagr", "mdd"]].mean()
print(g.round(3).to_string())
