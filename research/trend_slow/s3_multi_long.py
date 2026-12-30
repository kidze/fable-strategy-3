"""Sweep 3: is a multi-coin long / flat spot book better than BTC alone? Long daily grid 2018-06 .. H
(includes the 2018 bear), leave-one-coin-out, BTC-gate on the alts, against simply holding the same coins."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.config import MAJORS
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
S = lib.MULTI_LONG_START
rows, curves = [], {}


def add(label, W, coins, **tags):
    res = lib.run_long(ctx, W, coins=coins, start=S)
    rows.append({"label": label, **tags, **lib.measures(res)})
    curves[label] = res.daily()


sets = {"btc": ["btc"], "btceth": ["btc", "eth"], "maj7": list(MAJORS),
        "alts6": [c for c in MAJORS if c != "btc"], "noDOGE": [c for c in MAJORS if c != "doge"],
        "noSOL": [c for c in MAJORS if c != "sol"], "noBNB": [c for c in MAJORS if c != "bnb"],
        "noDOGEnoSOLnoBNB": ["btc", "eth", "xrp", "ada"]}
for name, coins in sets.items():
    for bl in ["fast", "mid", "slow", "all"]:
        for vt in [None, 0.5]:
            W = lib.build(ctx, coins=coins, kinds=("sma", "tsmom"), speeds=lib.BLENDS[bl], mode="lf",
                          vol_target=vt, cap=1.0, start=S - pd.Timedelta("1D"))
            add(f"{name}_{bl}_vt{vt or 0}", W, coins, uni=name, blend=bl, vt=vt or 0, kind="trend")
    W = lib.build(ctx, coins=coins, mode="hold", start=S - pd.Timedelta("1D"))
    add(f"{name}_hold", W, coins, uni=name, blend="hold", vt=0, kind="hold")
# BTC decides for everything: alts are held only while BTC itself trends up
for bl in ["mid", "all"]:
    for vt in [None, 0.5]:
        c = lib.closes(ctx, MAJORS)
        sig = lib.blend_signal(c, ("sma", "tsmom"), lib.BLENDS[bl]).clip(lower=0)
        gate = sig["btc"]
        for gname, s2 in {"and_btc": sig.mul(gate, axis=0), "btc_only_signal": c.notna().astype(float).mul(gate, axis=0).where(c.notna())}.items():
            W = lib.size_signal(c, s2, vol_target=vt, vol_days=30, cap=1.0)
            W = W.loc[W.index >= S - pd.Timedelta("1D")]
            W.columns = [f"{x}:spot" for x in W.columns]
            add(f"maj7_{gname}_{bl}_vt{vt or 0}", W, list(MAJORS), uni=f"maj7_{gname}", blend=bl, vt=vt or 0, kind="gate")
t = pd.DataFrame(rows)
line = log_sweep("trend_slow", "s3_multi_long", t, curves=curves,
                 what="spot long/flat 2018-06..H: coin sets (incl. leave-out), speed blends, vol scaling, BTC gate, held")
t.to_csv(r"C:\fable-strategy-3\scratch\trend_slow\s3.csv", index=False)
print("WF", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"})
pd.options.display.width = 220
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "y2018", "y2019", "y2022", "y2024", "y2025"]
print(t.groupby(["kind", "uni"])[cols].mean().round(2).to_string())
