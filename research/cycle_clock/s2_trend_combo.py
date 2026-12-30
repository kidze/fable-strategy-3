"""Sweep 2: a simple trend rule alone, the clock alone, and the two combined. Sweep 3: month / quarter seasons."""
import itertools

import numpy as np
import pandas as pd

from lab.score import log_sweep
from strategies.cycle_clock import _clock as K
from research.cycle_clock.s1_clock import cl, ctx, grid, run, row, START

pd.set_option("display.width", 220)
c = cl.c

TRENDS = {"ma200": (200,), "ma100": (100,), "ma150": (150,), "ma50-100-200": (50, 100, 200), "ma20-50-100": (20, 50, 100),
          "ma100-200": (100, 200), "ma50": (50,)}
CLOCKS = {"calyear": lambda: K.calendar_year(cl), "tpl90": lambda: K.template(cl, half=90),
          "tpl45": lambda: K.template(cl, half=45), "tpl135frac": lambda: K.template(cl, half=135, unit="frac"),
          "bucket180": lambda: K.buckets(cl, 180), "topbot": lambda: K.top_bottom_days(cl),
          "topwait": lambda: K.top_then_wait(cl), "worst": lambda: K.worst_stretch(cl)}


def table(vs):
    rows, curves = [], {}
    for name, fn in vs.items():
        r, d = row(name, fn())
        rows.append(r)
        curves[name] = d
    return pd.DataFrame(rows), curves


def show(tab, line, n=12):
    print(tab.sort_values("calmar", ascending=False).head(n).round(2).to_string(index=False))
    print("median", tab.median(numeric_only=True).round(2).to_dict())
    w = line["wf"]
    print("wf", {k: round(w["stats"][k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")}, "avg-of-all",
          {k: round(v, 2) for k, v in w["average_of_all"].items()})


if __name__ == "__main__":
    # trend alone (first decision 2016-07 as the clock, so the windows match)
    vs = {f"trend {n}": (lambda m=m: K.trend(c, m).loc[START:]) for n, m in TRENDS.items()}
    tab, curves = table(vs)
    line = log_sweep("cycle_clock", "trend_alone", tab, curves=curves,
                     what="yardstick: BTC spot long/flat on moving averages only, long grid from 2016-07")
    print("== trend alone"); show(tab, line)

    vs = {}
    for (cn, cf), tn, how in itertools.product(CLOCKS.items(), ("ma200", "ma50-100-200", "ma20-50-100"), ("and", "avg", "or", "tilt")):
        vs[f"{cn} {how} {tn}"] = (lambda cf=cf, tn=tn, how=how: K.combine(cf(), K.trend(c, TRENDS[tn]), how))
    tab, curves = table(vs)
    line = log_sweep("cycle_clock", "clock_x_trend", tab, curves=curves,
                     what="BTC spot: 8 clocks x 3 trend rules x 4 ways to combine (and / average / or / half size off-clock)")
    print("== combined"); show(tab, line, 15)
    g = tab.label.str.split(" ", expand=True)
    for col, name in ((0, "clock"), (1, "how"), (2, "trend")):
        print("by", name); print(tab.groupby(g[col])[["cagr", "mdd", "calmar", "sharpe", "calmar20", "sharpe20"]].median().round(2).to_string())

    vs = {}
    for what, my, stat in itertools.product(("month", "quarter"), (3, 5), ("mean", "median", "hit")):
        vs[f"{what} min{my}y {stat}"] = (lambda what=what, my=my, stat=stat: K.seasonal(cl, what, my, stat).loc[START:])
    tab, curves = table(vs)
    line = log_sweep("cycle_clock", "seasonality", tab, curves=curves,
                     what="BTC spot long in a month / quarter whose past same-season returns were positive (expanding)")
    print("== seasonality"); show(tab, line)
