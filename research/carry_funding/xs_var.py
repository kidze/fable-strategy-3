import sys
import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3\research\carry_funding")
sys.path.insert(0, r"C:\fable-strategy-3\scratch\carry_funding")
import signal_lib as sl
from xs_diag import ctx, show
from lab.data import Ctx
from lab.score import log_sweep

K = (1, 3, 7, 14)
rows, curves = [], {}


def add(label, W):
    r = show(label, W)
    s = r.stats
    rows.append({"label": label, "cagr": s["cagr"], "mdd": s["mdd"], "calmar": s["calmar"], "sharpe": s["sharpe"]})
    curves[label] = r.daily()
    return r


def mom(days):
    """price momentum book (winner long): minus the price twin"""
    return -sl.xs_weights(ctx, days=days, smooth=3, source="price")


level = sl.xs_weights(ctx, days=K, smooth=3)
rel = sl.xs_weights(ctx, days=K, smooth=3, source="funding_rel")
m30 = mom((14, 30, 60))
add("level", level)
add("rel90", rel)
add("half_level_half_rel", 0.5 * level + 0.5 * rel)
add("momentum_only", m30)
add("half_level_half_mom", 0.5 * level + 0.5 * m30)
add("third_each", (level + rel + m30) / 3)
for sm in (1, 5, 10):
    add(f"level_s{sm}", sl.xs_weights(ctx, days=K, smooth=sm))
for bd in (0.1, 0.2):
    add(f"level_band{int(bd * 100)}", sl.xs_weights(ctx, days=K, smooth=3, band=bd))
log_sweep("carry_funding", "xs_variants", pd.DataFrame(rows),
          what="ensemble k 1/3/7/14 rank book: level, own-normal, with price momentum, smoothing, band", curves=curves)

# shape of the level book: beta to BTC and overlap with the plain trend book
d = curves["level"].pct_change().dropna()
btc = ctx.close("1d")["btc"].pct_change().reindex(d.index)
print("beta to BTC", round(float(np.cov(d, btc.fillna(0))[0, 1] / np.var(btc.fillna(0))), 3),
      "corr", round(float(d.corr(btc)), 3))
import importlib.util
spec = importlib.util.spec_from_file_location("tp", r"C:\fable-strategy-3\strategies\_baselines\trend_plain.py")
tp = importlib.util.module_from_spec(spec); spec.loader.exec_module(tp)
from lab.engine import simulate
from lab.score import DEV_START
t = simulate(tp.make_weights(ctx), ctx, start=DEV_START).daily().pct_change()
for k_ in ("level", "rel90", "momentum_only"):
    x = curves[k_].pct_change()
    print(k_, "corr with trend book", round(float(x.corr(t.reindex(x.index))), 3))
print("corr level vs momentum", round(float(curves["level"].pct_change().corr(curves["momentum_only"].pct_change())), 3))
