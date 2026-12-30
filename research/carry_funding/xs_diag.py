import sys
import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3\research\carry_funding")
import signal_lib as sl
from lab.config import MAJORS
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, halves

ctx = Ctx()


def show(tag, W):
    r = simulate(W, ctx, start=DEV_START)
    s, h = r.stats, halves(r)
    print(f"{tag:28s} cagr {s['cagr']:+.3f} dd {s['mdd']:+.3f} cal {s['calmar']:.2f} sh {s['sharpe']:.2f} "
          f"h {h['first']['sharpe']:.2f}/{h['second']['sharpe']:.2f} fund {s['pnl_funding_x']:+.2f} price {s['pnl_price_x']:+.2f} "
          + " ".join(f"{str(y)[2:]}:{100 * v:+.0f}" for y, v in s["by_year"].items()))
    return r


if __name__ == "__main__":
    mode = sys.argv[1]
    base = dict(days=(1, 3, 7, 14), smooth=3)
    if mode == "coins":
        r = show("ensemble", sl.xs_weights(ctx, **base))
        by = r.by_instrument
        print((by[["pnl_price", "pnl_funding", "pnl_cost"]] / 1e5).round(2).to_string())
        W = sl.xs_weights(ctx, **base)
        print("mean weight", W.mean().round(3).to_dict())
        full = sl.MAJORS
        for c in full:
            sl.MAJORS = [x for x in full if x != c]
            show(f"without {c}", sl.xs_weights(ctx, **base))
        for drop in (["bnb", "sol"],):
            sl.MAJORS = [x for x in full if x not in drop]
            show(f"without {drop}", sl.xs_weights(ctx, **base))
        sl.MAJORS = full
