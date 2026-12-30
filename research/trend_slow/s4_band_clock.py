"""Sweep 4: no-trade band, weekly instead of daily decisions (each weekday), signal families,
volatility target / window / cap. 2020-10 .. H, 5-minute account."""
import sys

import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
S = lib.DEV_START - pd.Timedelta("8D")
pd.options.display.width = 220
BOOKS = {"btc_lfspot": dict(coins=["btc"], mode="lf", spot=True),
         "maj7_lfspot": dict(coins=lib.UNIVERSE["maj7"], mode="lf", spot=True),
         "maj7_lsperp": dict(coins=lib.UNIVERSE["maj7"], mode="ls", spot=False)}
BASE = dict(kinds=("sma", "tsmom"), speeds=lib.BLENDS["all"], vol_target=0.5, cap=1.0)


def sweep(name, variants, what, group):
    rows, curves = [], {}
    for label, tags, kw in variants:
        res = lib.run_perp(ctx, lib.build(ctx, start=S, **kw))
        rows.append({"label": label, **tags, **lib.measures(res)})
        curves[label] = res.daily()
    t = pd.DataFrame(rows)
    line = log_sweep("trend_slow", name, t, curves=curves, what=what)
    t.to_csv(rf"C:\fable-strategy-3\scratch\trend_slow\{name}.csv", index=False)
    print(name, "WF", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"},
          "avg", {k: round(v, 3) for k, v in line["wf"]["average_of_all"].items()})
    cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "orders_per_week", "pnl_cost_x", "pnl_funding_x"]
    print(t.groupby(group)[cols].mean().round(3).to_string())
    return t


v = []
for bk, b in BOOKS.items():
    for band in [0.0, 0.1, 0.2, 0.3, 0.5]:
        for wd in [None, 0, 1, 2, 3, 4, 5, 6]:
            v.append((f"{bk}_b{band}_wd{wd}", {"book": bk, "band": band, "clock": "daily" if wd is None else "weekly",
                                                "wd": -1 if wd is None else wd},
                      {**BASE, **b, "band": band, "weekday": wd}))
t = sweep("s4_band_clock", v, "no-trade band 0..50% x daily or weekly (7 weekdays), 3 books", ["book", "clock", "band"])

v = []
for bk, b in BOOKS.items():
    for kind in ["sma", "tsmom", "cross", "ema", "brk", "brkx"]:
        for bl in ["mid", "midslow", "wide", "all"]:
            v.append((f"{bk}_{kind}_{bl}", {"book": bk, "kind": kind, "blend": bl},
                      {**BASE, **b, "kinds": (kind,), "speeds": lib.BLENDS[bl], "band": 0.2}))
sweep("s5_rules", v, "rule family (6) x speed blend (4), 3 books, band 0.2", ["book", "kind"])

v = []
for bk, b in BOOKS.items():
    for vt, cap in [(None, 1.0), (0.3, 1.0), (0.5, 1.0), (0.8, 1.0), (0.5, 1.5), (0.8, 2.0)]:
        for vd in [10, 20, 30, 60, 90]:
            if vt is None and vd != 30:
                continue
            v.append((f"{bk}_vt{vt}_cap{cap}_vd{vd}", {"book": bk, "vt": vt or 0, "cap": cap, "vd": vd},
                      {**BASE, **b, "vol_target": vt, "cap": cap, "vol_days": vd, "band": 0.2}))
sweep("s6_vol", v, "volatility target / cap / window, 3 books, band 0.2", ["book", "vt", "cap"])
