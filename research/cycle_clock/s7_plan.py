"""Past and plan: size of each entry for a 25% in-bar drop, plan figures, family-wide walk-forward, the clock ahead."""
import glob
import json

import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.run import load_strategy
from lab.score import DEV_START
from lab.tools import size_for_drop, wf_pick
from lab.metrics import stats
from strategies.cycle_clock import _clock as K

ctx = Ctx()
START = pd.Timestamp("2016-07-10", tz="UTC")

# 1. official size and plan
for n in ("primary", "alt1", "alt2"):
    m = load_strategy(f"strategies/cycle_clock/{n}.py")
    W = m.make_weights(ctx)
    g = m.GRID(ctx)
    for label, kw in (("long", {"grid": g, "start": START, "delay": 0}), ("perp window", {"start": DEV_START})):
        sc, st = size_for_drop(lambda s: simulate(W, ctx, scale=s, **kw).stats, 0.25, lo=0.05, hi=3.0)
        vol, sr = st["vol"], st["sharpe"]
        plan = {f: round(float(np.exp(sr * f * vol - vol * vol / 2) - 1), 3) for f in (0.25, 0.45)}
        half = simulate(W, ctx, scale=sc, **kw).equity
        print(f"{n:8s} {label:11s} size {sc:.2f} past {st['cagr']:+.1%} sharpe {sr:.2f} vol {vol:.2f} plan x0.25 {plan[0.25]:+.1%}  x0.45 {plan[0.45]:+.1%}"
              f"  sizes 20/35%: " + " ".join(f"{simulate(W, ctx, scale=sc * r, **kw).stats['cagr']:+.0%}" for r in (0.8, 1.4)))
    W2 = W.copy()

# 2. family-wide walk-forward over every variant of the BTC sweeps (long grid curves)
curves = {}
for f in glob.glob("research/cycle_clock/sweeps/*.curves.parquet"):
    name = f.replace("\\", "/").split("/")[-1].rsplit("_", 1)[0]
    if name in ("placebo_period_anchor", "alts_lag"):
        continue
    d = pd.read_parquet(f)
    for col in d.columns:
        curves[f"{name}:{col}"] = d[col]
for metric in ("sharpe", "calmar"):
    wf = wf_pick(curves, metric=metric, first_year=2018)
    print("family wf", metric, len(curves), "variants", {k: round(v, 2) for k, v in wf["stats"].items() if k != "by_year"},
          "avg-of-all", {k: round(v, 2) for k, v in wf["average_of_all"].items()})
    print("   picks", wf["picks"])

# 3. what the clock (completed cycles only) says ahead of the research end: a pure calendar function
cl = K.Clock(ctx)
fut = pd.date_range(ctx.end.floor("1D"), periods=900, freq="1D")
h_last = K.halvings(ctx)[-1]
phase = ((fut - h_last) // pd.Timedelta("1D")).to_numpy()


class Ahead:
    mean_len = cl.mean_len
    fwd = cl.fwd

    def series(self, per_day):
        return pd.Series(per_day(int(cl.k[-1]))(phase), index=fut)


v = sum(K.template(Ahead(), half=h) for h in (45, 90, 135)) / 3.0
on = (v >= 0.5).astype(int)
print("clock ahead (same halving, completed cycles only); changes:",
      [(str(t.date()), int(x)) for t, x in on[on.diff().fillna(1) != 0].items()][:8])
