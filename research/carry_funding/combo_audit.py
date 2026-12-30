import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3\research\carry_funding")
sys.path.insert(0, r"C:\fable-strategy-3\scratch\carry_funding")
import signal_lib as sl
from xs_diag import ctx, show
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START

F, M = (1, 3, 7, 14), (14, 30, 60)


def combo(c=None, mix=0.5, smooth=3, offset="1h"):
    c = c or ctx
    old = sl._daily.__defaults__
    f = sl.xs_weights(c, days=F, smooth=smooth, offset=offset)
    m = -sl.xs_weights(c, days=M, smooth=smooth, source="price", offset=offset)
    return (mix * f + (1 - mix) * m).iloc[30:]


if __name__ == "__main__":
    W = combo()
    r = show("combo", W)
    by = r.by_instrument
    print((by[["pnl_price", "pnl_funding", "pnl_cost"]] / 1e5).round(2).T.to_string())
    print("mean weight", W.mean().round(3).to_dict(), "| mean gross", round(float(W.abs().sum(axis=1).mean()), 2),
          "max gross", round(float(W.abs().sum(axis=1).max()), 2), "max |w|", round(float(W.abs().max().max()), 2),
          "mean net", round(float(W.sum(axis=1).mean()), 3))
    for off in ("5h", "9h", "13h", "17h", "21h"):
        show(f"decide at {off}", combo(offset=off))
    full = list(sl.MAJORS)
    for c in full + ["bnb+sol", "bnb+doge"]:
        sl.MAJORS = [x for x in full if x not in c.split("+")]
        show(f"without {c}", combo())
    sl.MAJORS = ["btc", "eth", "xrp", "ada", "bnb"]
    sl.MAJORS = full
    # before the window (fewer coins listed): 2020-01 to 2020-10
    r2 = simulate(W if False else combo(), ctx, start=pd.Timestamp("2020-01-01", tz="UTC"), end=DEV_START)
    print("2020-01..2020-10:", {k: round(r2.stats[k], 3) for k in ("cagr", "mdd", "sharpe")}, "first weights", str(combo().index[0])[:10])
    # long and short side apart
    for side, fn in (("longs only", lambda x: x.clip(lower=0)), ("shorts only", lambda x: x.clip(upper=0))):
        show(side, fn(W))
