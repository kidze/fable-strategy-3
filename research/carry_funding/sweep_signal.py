"""Sweeps of the funding signals. Every variant goes to the ledger with its curve."""
import itertools
import sys

import numpy as np
import pandas as pd

from lab.config import ROOT
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, halves, log_sweep

sys.path.insert(0, str(ROOT / "research" / "carry_funding"))
from signal_lib import ts_weights, xs_weights  # noqa: E402

ctx = Ctx()


def one(label, fn, kw):
    r = simulate(fn(ctx, **kw), ctx, start=DEV_START)
    s, h = r.stats, halves(r)
    row = {"label": label, **{k: (str(v) if isinstance(v, (tuple, list)) else v) for k, v in kw.items()},
           "cagr": s["cagr"], "mdd": s["mdd"], "mdd_intrabar": s["mdd_intrabar"], "calmar": s["calmar"],
           "sharpe": s["sharpe"], "cagr_h1": h["first"]["cagr"], "cagr_h2": h["second"]["cagr"],
           "sharpe_h1": h["first"]["sharpe"], "sharpe_h2": h["second"]["sharpe"],
           "funding_x": s["pnl_funding_x"], "price_x": s["pnl_price_x"], "cost_x": s["pnl_cost_x"],
           "orders_per_week": s["orders_per_week"], "gross": s["avg_gross"]}
    for y, v in s["by_year"].items():
        row[f"y{y}"] = v
    return row, r.daily()


def run(name, what, fn, variants):
    rows, curves = [], {}
    for label, kw in variants:
        row, d = one(label, fn, kw)
        rows.append(row)
        curves[label] = d
    t = pd.DataFrame(rows)
    line = log_sweep("carry_funding", name, t, what=what, curves=curves)
    wf = line.get("wf", {}).get("stats", {})
    print(f"== {name}: {len(t)} variants | median cagr {t.cagr.median():+.2%} calmar {t.calmar.median():.2f} "
          f"sharpe {t.sharpe.median():.2f} | share>0 {(t.cagr > 0).mean():.0%} | wf cagr {wf.get('cagr', 0):+.2%} "
          f"calmar {wf.get('calmar', 0):.2f} sharpe {wf.get('sharpe', 0):.2f}")
    cols = ["label", "cagr", "mdd", "calmar", "sharpe", "sharpe_h1", "sharpe_h2", "funding_x", "price_x", "cost_x"]
    print(t.sort_values("sharpe", ascending=False)[cols].head(6).to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    return t


if __name__ == "__main__":
    which = sys.argv[1]
    if which in ("xs", "xsprice"):
        src = "funding" if which == "xs" else "price"
        v = []
        for k, sm, n in itertools.product([1, 3, 7, 14, 30], [1, 3, 7], [0, 1, 2, 3]):
            v.append((f"k{k}_s{sm}_n{n}", dict(days=(k,), smooth=sm, n=n, source=src)))
        run(f"xs_{src}", f"cross-section: long low / short high trailing {src}, rank or n per side, daily", xs_weights, v)
    elif which == "ts":
        v = []
        for k, low, hold in itertools.product([1, 3, 7], [0.0, -0.05, -0.10, -0.20], [3, 7, 14, 30]):
            v.append((f"k{k}_low{int(low * 100)}_h{hold}", dict(days=k, low=low, hold=hold)))
        run("ts_rebound", "long a major after its funding was below a negative level", ts_weights, v)
        run("ts_rebound_price_twin", "same count of signals from the price return alone", ts_weights,
            [(a, dict(b, source="price")) for a, b in v])
    elif which == "tshigh":
        v = []
        for k, high, hold in itertools.product([1, 3, 7, 30], [0.20, 0.35, 0.50], [3, 7, 14, 30]):
            v.append((f"k{k}_high{int(high * 100)}_h{hold}", dict(days=k, low=-np.inf, high=high, hold=hold)))
        run("ts_hot_short", "short a major after its funding was above a high level", ts_weights, v)
