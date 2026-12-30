"""Sweep 4: a perp short in the clock's weak phase. Sweep 5: volatility sizing and a no-trade band."""
import itertools

import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.score import log_sweep, DEV_START
from strategies.cycle_clock import _clock as K
from research.cycle_clock.s1_clock import cl, ctx, grid, START

pd.set_option("display.width", 220)
c = cl.c
CLOCKS = {"calyear": K.calendar_year(cl), "tpl135frac": K.template(cl, half=135, unit="frac"),
          "tpl90": K.template(cl, half=90), "bucket180": K.buckets(cl, 180)}
TR = K.trend(c, (20, 50, 100))


def score(W):
    """long grid (perp short on it pays no funding) and the 5-minute perp window (real funding)."""
    a = simulate(W, ctx, grid=grid, start=START, delay=0)
    b = simulate(W, ctx, start=DEV_START)
    s, f = a.stats, b.stats
    return ({"cagr": s["cagr"], "mdd": s["mdd"], "calmar": s["calmar"], "sharpe": s["sharpe"], "cagr20": f["cagr"],
             "mdd20": f["mdd"], "mdd20_bar": f["mdd_intrabar"], "calmar20": f["calmar"], "sharpe20": f["sharpe"],
             "ordwk20": f["orders_per_week"]}, a.daily())


def show(tab, line, n=14):
    print(tab.sort_values("calmar", ascending=False).head(n).round(2).to_string(index=False))
    print("median", tab.median(numeric_only=True).round(2).to_dict())
    w = line["wf"]
    print("wf", {k: round(w["stats"][k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")}, "avg-of-all",
          {k: round(v, 2) for k, v in w["average_of_all"].items()})


if __name__ == "__main__":
    # shorts: in the clock's weak phase, short the perp (always, or only while the trend is down)
    rows, curves = [], {}
    for (cn, s), mode, size in itertools.product(CLOCKS.items(), ("trend-down", "always"), (0.0, 0.5, 1.0)):
        if size == 0.0 and mode == "always":
            continue
        long_ = (s * TR)
        short = (1 - s) * ((1 - TR) if mode == "trend-down" else 1.0) * size
        W = pd.DataFrame({"btc:spot": long_, "btc": -short}).dropna()
        W = K.banded(W, 0.05)
        r, d = score(W.loc[START:])
        label = f"{cn} short{size} {mode}"
        rows.append({"label": label, **r})
        curves[label] = d
    tab = pd.DataFrame(rows)
    line = log_sweep("cycle_clock", "weak_phase_short", tab, curves=curves,
                     what="clock AND trend long spot; plus perp short of size 0 / 0.5 / 1 while the clock is off (always or trend-down)")
    print("== shorts"); show(tab, line, 20)

    rows, curves = [], {}
    for (cn, s), tv, days, how in itertools.product(CLOCKS.items(), (0.0, 0.4, 0.6, 0.9), (30, 90), ("and", "avg")):
        if tv == 0.0 and days == 90:
            continue
        sig = K.combine(s, TR, how)
        w = (sig * K.vol_size(c, tv, days, cap=1.5)).loc[START:]
        W = K.banded(pd.DataFrame({"btc:spot": w}).dropna(), 0.1 if tv else 0.0)
        r, d = score(W)
        label = f"{cn} {how} tv{tv} d{days}"
        rows.append({"label": label, **r})
        curves[label] = d
    tab = pd.DataFrame(rows)
    line = log_sweep("cycle_clock", "vol_sizing", tab, curves=curves,
                     what="clock + trend (and / average) with volatility targeting (0, 40, 60, 90% a year; 30 / 90 day vol), cap 1.5x")
    print("== vol sizing"); show(tab, line)
    tab["tv"] = tab.label.str.extract(r"tv([\d.]+)")[0]
    print(tab.groupby("tv")[["cagr", "mdd", "calmar", "sharpe", "calmar20", "sharpe20"]].median().round(2))
