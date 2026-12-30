"""Step 9: account-level placebos of the finished rules, and sweeps over the choices made for the entries."""
import itertools

import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, halves, log_sweep
from strategies.events import _core as C

ctx = Ctx()
run = lambda h, **kw: simulate(C.build(ctx, h), ctx, start=DEV_START, **kw)


def ensemble(times=None, first_mins=(15, 30, 60), hold_h=72, universe="btc_eth", sign_from="btc", size=1.0):
    out, n = [], len(first_mins) * 3
    for f in first_mins:
        for h in (hold_h - 24, hold_h, hold_h + 24):
            out += C.sleeve_reaction(ctx, first_min=f, hold_h=h, universe=universe, sign_from=sign_from,
                                     size=size / n, times=times)
    return out


f = ctx.ext("macro", "fomc_events")
fomc = pd.DatetimeIndex(f[(f.scheduled == 1) & (f.ts >= DEV_START)]["ts"]).sort_values()
real = run(ensemble()).stats
print("real ensemble: cagr %.3f sharpe %.2f" % (real["cagr"], real["sharpe"]))
print("shifted by k weeks:", {k: (round(s["cagr"], 3), round(s["sharpe"], 2)) for k in (-3, -2, -1, 1, 2, 3)
                              for s in [run(ensemble(fomc + pd.Timedelta(weeks=k))).stats]})
days = pd.date_range("2020-10-01", "2025-12-18", freq="D", tz="UTC")
near = np.array([(np.abs((fomc - (d + pd.Timedelta(hours=18))).total_seconds()) < 3 * 86400).any() for d in days])
rng = np.random.default_rng(3)
need = pd.Series(fomc.year).value_counts().to_dict()
for label, pool in (("random Wednesdays", days[(days.dayofweek == 2) & ~near]), ("random weekdays", days[(days.dayofweek < 5) & ~near])):
    sh, cg = [], []
    for _ in range(300):
        t = []
        for y, k in need.items():
            g = pool[pool.year == y]
            t += list(g[rng.choice(len(g), k, replace=False)] + pd.Timedelta(hours=18))
        s = run(ensemble(pd.DatetimeIndex(t))).stats
        sh.append(s["sharpe"]); cg.append(s["cagr"])
    print(label, "300 draws: sharpe median %.2f p95 %.2f max %.2f | cagr median %.3f p95 %.3f | share >= real sharpe %.3f"
          % (np.median(sh), np.quantile(sh, .95), max(sh), np.median(cg), np.quantile(cg, .95), np.mean(np.array(sh) >= real["sharpe"])))

# expiry short against the same short on other Fridays of the month / other weekdays of the expiry week
exp = C.expiry_calendar(DEV_START, ctx.end)
w = {"btc": -0.5, "eth": -0.5}
M5 = pd.Timedelta(minutes=5)
print("expiry short on shifted days (days from the last Friday): cagr/sharpe")
out = {}
for off in (-21, -14, -7, -4, -3, -2, -1, 0, 1, 2, 3, 4, 7):
    h = [(t + pd.Timedelta(days=off) - pd.Timedelta(hours=4) - M5, t + pd.Timedelta(days=off) - M5, w) for t in exp]
    s = run(h).stats
    out[off] = (round(s["cagr"], 3), round(s["sharpe"], 2))
print(out)


def sweep(name, grid, fn, what):
    rows, curves = [], {}
    for vals in itertools.product(*grid.values()):
        p = dict(zip(grid, vals))
        res = run(fn(**p))
        st, hv = res.stats, halves(res)
        label = "|".join(f"{k}={v}" for k, v in p.items())
        rows.append({**{k: str(v) for k, v in p.items()}, "cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"],
                     "sharpe": st["sharpe"], "mdd_inbar": st["mdd_intrabar"],
                     "calmar_first": hv["first"]["calmar"], "calmar_second": hv["second"]["calmar"]})
        curves[label] = res.daily()
    t = pd.DataFrame(rows)
    line = log_sweep("events", name, t, what=what, curves=curves)
    wf = line.get("wf", {})
    print(f"== {name}: n={len(t)} median cagr {100 * t.cagr.median():.1f}% calmar {t.calmar.median():.2f} sharpe {t.sharpe.median():.2f} share>0 {(t.cagr > 0).mean():.2f}")
    print("   wf", {k: round(v, 3) for k, v in (wf.get("stats") or {}).items() if isinstance(v, float)})
    print("   avg-of-all", {k: round(v, 3) for k, v in (wf.get("average_of_all") or {}).items() if isinstance(v, float)})


sweep("fomc_ensemble", {"first_mins": [(10, 15, 30), (15, 30, 60), (30, 60, 120), (60, 120, 240)], "hold_h": [48, 72, 96],
                        "universe": ["btc", "btc_eth", "majors"], "sign_from": ["own", "btc"]},
      lambda **p: ensemble(**p),
      "FOMC reaction ensembles: three first-move windows x holds -24/0/+24h; universe and whose first move")


def book(expiry_size, pre_size, expiry_hours, pre_hours, universe):
    h = ensemble(universe=universe)
    if expiry_size:
        h += C.sleeve_expiry(ctx, hours=expiry_hours, universe=universe, size=expiry_size)
    if pre_size:
        h += C.sleeve_pre_fomc(ctx, hours=pre_hours, universe=universe, size=pre_size)
    return h


sweep("event_book", {"expiry_size": [0, 1.0, 2.0, 3.0], "pre_size": [0, 0.5, 1.0], "expiry_hours": [2, 4, 8],
                     "pre_hours": [8, 12, 24], "universe": ["btc", "btc_eth", "majors"]},
      book, "FOMC reaction (gross 1) + expiry short + pre-FOMC long: sleeve sizes, hours, universe")
