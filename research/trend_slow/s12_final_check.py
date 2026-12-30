"""Sweep 12: the candidate spec with and without the BTC gate, on both windows, with neighbouring gate
lengths and speed sets. Spot long / flat."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.config import MAJORS
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
pd.options.display.width = 220
SPEEDS = {"base": (10, 20, 50, 100, 200, 300), "quick": (7, 15, 35, 75, 150, 225),
          "slower": (15, 30, 75, 150, 300, 365), "no_slow": (10, 20, 50, 100), "no_fast": (50, 100, 200, 300)}


def target(coins, speeds, gate, start, vt=0.5):
    c = lib.closes(ctx, coins)
    sig = lib.blend_signal(c, ("sma", "tsmom"), speeds).clip(lower=0)
    w = lib.size_signal(c, sig, vol_target=vt, vol_days=30, cap=1.0)
    if gate:
        g = (c["btc"] > c["btc"].rolling(gate).mean()).astype(float)
        wg = w.mul(g, axis=0)
        wg["btc"] = w["btc"]
        w = wg
    w = w.rolling(5, min_periods=1).mean()
    w = lib.apply_band(w.loc[w.index >= start], 0.2)
    w.columns = [f"{x}:spot" for x in coins]
    return w


for window in ["5min_2020", "long_2018"]:
    rows, curves = [], {}
    for sname, sp in SPEEDS.items():
        for gate in [0, 50, 100, 200]:
            if window == "5min_2020":
                res = lib.run_perp(ctx, target(MAJORS, sp, gate, lib.DEV_START - pd.Timedelta("8D")))
            else:
                S = lib.MULTI_LONG_START
                res = lib.run_long(ctx, target(MAJORS, sp, gate, S - pd.Timedelta("8D")), coins=list(MAJORS), start=S)
            rows.append({"speeds": sname, "gate": gate, **lib.measures(res)})
            curves[f"{sname}_g{gate}"] = res.daily()
    t = pd.DataFrame(rows)
    line = log_sweep("trend_slow", f"s12_gate_{window}", t, curves=curves,
                     what=f"maj7 spot long/flat candidate: speed sets x BTC gate on alts ({window})")
    print(window, "WF", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"})
    cols = ["cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "h1_calmar", "h2_calmar"]
    print(t.groupby("gate")[cols].mean().round(2).to_string())
    print(t.groupby("speeds")[cols].mean().round(2).to_string())
