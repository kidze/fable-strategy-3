"""The entries and the yardsticks at the official size (worst in-bar drop 25%), both windows; plan figures."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.run import load_strategy
from lab.tools import size_for_drop
from strategies.cycle_value._core import prices, trend_sized, weights

ctx = Ctx()
files = {n: load_strategy(f"strategies/cycle_value/{n}.py") for n in ("primary", "alt1", "alt2")}
books = {n: (m.make_weights(ctx), m.GRID(ctx), m.START) for n, m in files.items()}
tr = weights(ctx, trend_sized(prices(ctx, "btc"), 0.6))
books["yard_btc_trend_vt60"] = (tr, files["primary"].GRID(ctx), "2012-06-01")
books["yard_btc_constant"] = (weights(ctx, pd.Series(0.41, index=tr.index)), files["primary"].GRID(ctx), "2012-06-01")
tp = load_strategy("strategies/_baselines/trend_plain.py")
curves = {}
for name, (W, grid, start) in books.items():
    for win, g, s in (("long", grid, start), ("2020-10", None, "2020-10-01")):
        s = pd.Timestamp(s, tz="UTC")
        d = 0 if g is not None else 1
        scale, st = size_for_drop(lambda k: simulate(W, ctx, grid=g, start=s, delay=d, scale=k).stats, 0.25, hi=1.0 if name != "x" else 3)
        base = simulate(W, ctx, grid=g, start=s, delay=d)
        if win == "2020-10":
            curves[name] = base.daily()
        sh = st["sharpe"]
        print(f"{name:22s} {win:8s} size {scale:4.2f}  at 25% drop: CAGR {100*st['cagr']:+5.1f}%  Sharpe {sh:4.2f}  vol {100*st['vol']:4.1f}%  "
              f"| at size 1: CAGR {100*base.stats['cagr']:+5.1f}% DD {100*base.stats['mdd_intrabar']:+5.1f}%  "
              f"plan(Sharpe x0.25 / x0.45) {100*(np.exp(0.25*sh*st['vol']-st['vol']**2/2)-1):+4.1f}% / {100*(np.exp(0.45*sh*st['vol']-st['vol']**2/2)-1):+4.1f}%")
t = simulate(tp.make_weights(ctx), ctx, start=pd.Timestamp("2020-10-01", tz="UTC")).daily()
r = pd.DataFrame({k: v.pct_change() for k, v in curves.items()}).assign(trend_majors=t.pct_change())
print("\ndaily correlation since 2020-10:")
print(r.corr().round(2).to_string())

print("\nfrom 2019-01 (after MVRV / Puell / 200-week had been published), long grid, size 1 and at 25% drop:")
from lab.metrics import stats
for name, (W, grid, start) in books.items():
    s = pd.Timestamp("2019-01-01", tz="UTC")
    b = simulate(W, ctx, grid=grid, start=s, delay=0).stats
    scale, st = size_for_drop(lambda k: simulate(W, ctx, grid=grid, start=s, delay=0, scale=k).stats, 0.25, hi=1.0)
    print(f"{name:22s} CAGR {100*b['cagr']:+5.1f}% DD {100*b['mdd_intrabar']:+5.1f}% Calmar {b['calmar']:4.2f} Sharpe {b['sharpe']:4.2f} | size {scale:4.2f} -> {100*st['cagr']:+5.1f}%")
