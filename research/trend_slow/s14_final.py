"""Final numbers for the entries: size for a 25% in-bar drop, the multi-coin rules on the long history
from 2018 (includes the 2018 bear), by coin, correlations; and the plain trend book with a no-trade band."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.config import MAJORS
from lab.data import Ctx
from lab.run import load_strategy
from lab.score import evaluate, log_sweep, DEV_START
from lab.tools import size_for_drop
from research.trend_slow import lib
from strategies.trend_slow._common import targets, band_filter

ctx = Ctx()
R = r"C:\fable-strategy-3\strategies"
mods = {n: load_strategy(rf"{R}\trend_slow\{n}.py") for n in ["primary", "alt1", "alt2"]}
mods["trend_plain"] = load_strategy(rf"{R}\_baselines\trend_plain.py")
mods["btc_200d_long"] = load_strategy(rf"{R}\_baselines\btc_200d_long.py")
curves = {}
for name, m in mods.items():
    W = m.make_weights(ctx)
    grid = m.GRID(ctx) if hasattr(m, "GRID") else None
    start = pd.Timestamp(getattr(m, "START", None) or DEV_START)
    start = start.tz_localize("UTC") if start.tzinfo is None else start
    fn = lambda s: evaluate(W, ctx, grid=grid, start=start, scale=s, stress=False)["base"]
    scale, st = size_for_drop(fn, target=0.25, lo=0.05, hi=6.0)
    res = evaluate(W, ctx, grid=grid, start=start, stress=False)["_result"]
    curves[name] = res.daily()
    by = res.by_instrument[["pnl_price", "pnl_cost"]].sum(axis=1)
    print(f"{name:14s} size25 {scale:.2f} cagr_at25 {st['cagr']:+.3f} sharpe {st['sharpe']:.2f}",
          "coins", {k.split(':')[0]: round(float(v / by.sum()), 2) for k, v in by.items()} if len(by) > 1 else "")
rets = pd.DataFrame({k: v.pct_change() for k, v in curves.items()})
rets = rets[rets.index >= DEV_START]
print(rets.corr().round(2).to_string())

# multi-coin entries on the long grid from 2018-06 (daily marks, no publication shift)
S = lib.MULTI_LONG_START
for name, gate in [("primary", 0), ("alt2", 100)]:
    p = {**mods["primary"].PARAMS, "btc_gate": gate}
    w = targets(ctx, MAJORS, p)
    w = band_filter(w.loc[w.index >= S - pd.Timedelta("8D")], p["band"])
    w.columns = [f"{c}:spot" for c in MAJORS]
    res = lib.run_long(ctx, w, coins=list(MAJORS), start=S)
    m = lib.measures(res)
    fn = lambda s: lib.run_long(ctx, w, coins=list(MAJORS), start=S, scale=s).stats
    scale, st = size_for_drop(fn, target=0.25, lo=0.05, hi=6.0)
    print("LONG2018", name, {k: round(float(m[k]), 2) for k in ["cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "h1_calmar", "h2_calmar"]},
          "years", {k: round(float(v), 2) for k, v in m.items() if k.startswith("y2")}, "at25", round(st["cagr"], 3), round(scale, 2))

# the plain trend book with a no-trade band / smoothing, long and short vs long only
base = mods["trend_plain"].make_weights(ctx)
rows, cv = [], {}
for side in ["ls", "lf"]:
    for sm in [1, 5]:
        for band in [0.0, 0.1, 0.2, 0.3, 0.5]:
            w = base.clip(lower=0) if side == "lf" else base
            w = lib.apply_band(w.rolling(sm, min_periods=1).mean(), band)
            res = lib.run_perp(ctx, w)
            rows.append({"side": side, "sm": sm, "band": band, **lib.measures(res)})
            cv[f"{side}_sm{sm}_b{band}"] = res.daily()
t = pd.DataFrame(rows)
log_sweep("trend_slow", "s14_plain_book_band", t, curves=cv, what="the baseline trend_plain with smoothing / band / no shorts (perps)")
print(t.set_index(["side", "sm", "band"])[["cagr", "mdd", "calmar", "sharpe", "orders_per_week", "pnl_cost_x", "pnl_funding_x", "pnl_price_x"]].round(2).to_string())
