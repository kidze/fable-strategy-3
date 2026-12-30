"""Sweep 1: the clock alone on BTC spot, every calibration method (walk-forward by cycle). Long grid + perp window."""
import itertools
import sys

import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.longhist import long_grid
from lab.score import log_sweep, DEV_START
from strategies.cycle_clock import _clock as K

ctx = Ctx()
cl = K.Clock(ctx)
grid = long_grid(ctx, ["btc"])
START = pd.Timestamp("2016-07-10", tz="UTC")


def run(sig, start=START, col="btc:spot", **kw):
    W = pd.DataFrame({col: sig.dropna()})
    return simulate(W, ctx, grid=grid, start=start, delay=0, **kw)


def row(label, sig):
    a = run(sig)
    b = run(sig, start=DEV_START)
    s, c = a.stats, b.stats
    r = {"label": label, "cagr": s["cagr"], "mdd": s["mdd"], "calmar": s["calmar"], "sharpe": s["sharpe"],
         "in_mkt": float(sig.loc[START:].mean()), "switches": int(sig.loc[START:].diff().abs().sum()),
         "cagr20": c["cagr"], "mdd20": c["mdd"], "calmar20": c["calmar"], "sharpe20": c["sharpe"]}
    return r, a.daily()


def variants():
    out = {}
    for half, unit in itertools.product((15, 30, 45, 60, 90, 135), ("days", "frac")):
        out[f"tpl h{half} {unit}"] = lambda h=half, u=unit: K.template(cl, half=h, unit=u)
    for fw, unit in itertools.product((30, 60, 90, 180), ("days", "frac")):
        out[f"tpl fwd{fw} {unit}"] = lambda f=fw, u=unit: K.template(cl, forward=f, unit=u)
    for thr in (-0.25, 0.25):
        out[f"tpl h45 days thr{thr}"] = lambda t=thr: K.template(cl, half=45, thr=t)
    out["tpl h45 next-aligned"] = lambda: K.template(cl, half=45, align="next")
    out["tpl h90 next-aligned"] = lambda: K.template(cl, half=90, align="next")
    out["tpl h45 last cycle only"] = lambda: K.template(cl, half=45, use="last")
    out["tpl h90 last cycle only"] = lambda: K.template(cl, half=90, use="last")
    for unit in ("days", "frac"):
        out[f"worst stretch {unit}"] = lambda u=unit: K.worst_stretch(cl, unit=u)
    for agg, m in itertools.product(("mean", "min", "last"), (0, 30, 60)):
        out[f"topbot {agg} m{m}"] = lambda a=agg, mm=m: K.top_bottom_days(cl, agg=a, margin=mm)
    out["topbot mean m0 naive-top"] = lambda: K.top_bottom_days(cl, agg="mean", top_frac=1.0)
    for m in (0, 30, 60):
        out[f"top+wait mean m{m}"] = lambda mm=m: K.top_then_wait(cl, margin=mm)
    for b in (90, 180, 270, 365):
        out[f"bucket {b}d"] = lambda bb=b: K.buckets(cl, size=bb)
    out["calendar year of 4"] = lambda: K.calendar_year(cl)
    return out


if __name__ == "__main__":
    rows, curves = [], {}
    for name, fn in variants().items():
        sig = fn()
        r, d = row(name, sig)
        rows.append(r)
        curves[name] = d
    tab = pd.DataFrame(rows)
    line = log_sweep("cycle_clock", "clock_alone", tab, curves=curves,
                     what="BTC spot long/flat by halving clock alone, many calibration methods (walk-forward by cycle), long grid from 2016-07")
    hold = run(pd.Series(1.0, index=cl.idx).loc[START:]).stats
    pd.set_option("display.width", 200)
    print(tab.sort_values("calmar", ascending=False).round(2).to_string(index=False))
    print("median", tab.median(numeric_only=True).round(2).to_dict())
    print("hold from 2016-07", {k: round(hold[k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")})
    print("wf", line.get("wf", {}).get("stats", {}).get("cagr"), line["wf"]["stats"].get("calmar"),
          line["wf"]["stats"].get("sharpe"), line["wf"]["picks"])
