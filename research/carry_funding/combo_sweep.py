import itertools
import sys

import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3\research\carry_funding")
sys.path.insert(0, r"C:\fable-strategy-3\scratch\carry_funding")
import signal_lib as sl
from xs_diag import ctx
from lab.engine import simulate
from lab.score import DEV_START, halves, log_sweep

F = {"f1_3": (1, 3), "f3_7": (3, 7), "f1_14": (1, 3, 7, 14), "f7_30": (7, 14, 30), "f30_90": (30, 90)}
M = {"m7_30": (7, 14, 30), "m14_60": (14, 30, 60), "m30_90": (30, 60, 90), "m14": (14,), "m30": (30,), "m60": (60,)}
fund = {k: sl.xs_weights(ctx, days=v, smooth=3) for k, v in F.items()}
mom = {k: -sl.xs_weights(ctx, days=v, smooth=3, source="price") for k, v in M.items()}
rows, curves = [], {}
for (fk, fw), (mk, mw), mix in itertools.product(fund.items(), mom.items(), [0.0, 0.25, 0.5, 0.75]):
    if mix == 0.0 and fk != "f1_14":
        continue                                      # momentum alone needs one row per momentum set
    W = (mix * fw + (1 - mix) * mw).iloc[30:]
    r = simulate(W, ctx, start=DEV_START)
    s, h = r.stats, halves(r)
    label = f"{fk if mix else 'none'}_{mk}_mix{int(mix * 100)}"
    rows.append({"label": label, "f": fk if mix else "none", "m": mk, "mix": mix, "cagr": s["cagr"], "mdd": s["mdd"],
                 "calmar": s["calmar"], "sharpe": s["sharpe"], "sh1": h["first"]["sharpe"], "sh2": h["second"]["sharpe"],
                 "funding_x": s["pnl_funding_x"], **{f"y{y}": v for y, v in s["by_year"].items()}})
    curves[label] = r.daily()
t = pd.DataFrame(rows)
line = log_sweep("carry_funding", "xs_funding_momentum", t, curves=curves,
                 what="cross-section: mix of the funding rank book (low long) and a price momentum rank book")
print(len(t), "variants")
print(t.groupby("mix")[["cagr", "mdd", "calmar", "sharpe", "sh1", "sh2"]].median().round(2))
print(t.groupby("m")[["cagr", "calmar", "sharpe"]].median().round(2))
print(t.groupby("f")[["cagr", "calmar", "sharpe"]].median().round(2))
w = line["wf"]
print("wf", {k: round(v, 3) for k, v in w["stats"].items() if k != "by_year"}, w["picks"])
print("wf years", {y: round(v, 3) for y, v in w["stats"]["by_year"].items()})
print("avg of all", {k: round(v, 3) for k, v in w["average_of_all"].items()})
print("share>0", (t.cagr > 0).mean(), "share years", {c: round(float((t[c] > 0).mean()), 2) for c in t.columns if c.startswith("y")})
