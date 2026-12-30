"""Audit of the entries: when is the clock off, years, per coin, leave-one-out, size for a 25% drop."""
import json

import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.engine import simulate
from lab.longhist import long_grid
from lab.run import load_strategy
from lab.score import DEV_START
from lab.tools import size_for_drop
from strategies.cycle_clock import _clock as K

pd.set_option("display.width", 220)
ctx = Ctx()
cl = K.Clock(ctx)
grid = long_grid(ctx, MAJORS)
START = pd.Timestamp("2016-07-10", tz="UTC")

clock = sum(K.template(cl, half=h) for h in (45, 90, 135)) / 3.0
on = (clock.loc[START:] >= 0.5).astype(int)
ch = on[on.diff().fillna(0) != 0]
print("clock ensemble crosses 0.5:", [(str(t.date()), int(v)) for t, v in ch.items()])
print("clock at end of research:", round(float(clock.iloc[-1]), 2), "phase", int(cl.phase[-1]))

mods = {n: load_strategy(f"strategies/cycle_clock/{n}.py") for n in ("primary", "alt1")}
refs = {n: load_strategy(f"research/cycle_clock/{n}.py") for n in
        ("ref_btc_clock_only", "ref_btc_trend_only", "ref_alt_clock_only", "ref_alt_trend_only")}
out = {}
years = {}
for n, m in {**mods, **refs}.items():
    W = m.make_weights(ctx)
    g = m.GRID(ctx)
    a = simulate(W, ctx, grid=g, start=START, delay=0)
    years[n] = a.stats["by_year"]
    for label, kw in (("long", {"grid": g, "start": START, "delay": 0}), ("perpwin", {"start": DEV_START})):
        sc, st = size_for_drop(lambda s: simulate(W, ctx, scale=s, **kw).stats, 0.25, lo=0.05, hi=3.0)
        out[f"{n} {label}"] = {"scale": round(sc, 2), "cagr25": round(st["cagr"], 3), "dd": round(st["mdd_intrabar"], 3),
                               "sharpe": round(st["sharpe"], 2)}
print(pd.DataFrame(years).T.round(2).to_string())
for k, v in out.items():
    print(k, v)

# leave one coin out / only subsets for alt1
W = mods["alt1"].make_weights(ctx)
def sub(cols, name):
    w = W[[f"{c}:spot" for c in cols]]
    w = w * (len(MAJORS) / len(cols))
    for label, kw in (("long", {"grid": grid, "start": START, "delay": 0}), ("perpwin", {"start": DEV_START})):
        s = simulate(w.clip(upper=2), ctx, **kw).stats
        print(f"  {name:22s} {label:7s} cagr {s['cagr']:+.2f} dd {s['mdd']:+.2f} calmar {s['calmar']:.2f} sharpe {s['sharpe']:.2f}")
for c in MAJORS:
    sub([x for x in MAJORS if x != c], f"without {c}")
sub([x for x in MAJORS if x not in ("sol", "doge")], "without sol,doge")
sub(["btc", "eth"], "btc+eth only")
a = simulate(W, ctx, grid=grid, start=START, delay=0)
by = a.by_instrument
print("alt1 price pnl share by coin", (by.pnl_price / by.pnl_price.sum()).round(2).to_dict())
