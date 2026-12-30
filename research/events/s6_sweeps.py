"""Step 6: full-account sweeps of each sleeve (all variants logged with curves; walk-forward pick in the ledger)."""
import itertools

import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, halves, log_sweep
from strategies.events import _core as C

ctx = Ctx()


def run(holdings, cost_mult=1.0, delay=1):
    return simulate(C.build(ctx, holdings), ctx, start=DEV_START, cost_mult=cost_mult, delay=delay)


def sweep(name, fn, grid, what):
    rows, curves = [], {}
    keys = list(grid)
    for vals in itertools.product(*grid.values()):
        p = dict(zip(keys, vals))
        res = run(fn(ctx, **p))
        st, h = res.stats, halves(res)
        label = "|".join(f"{k}={v}" for k, v in p.items())
        rows.append({**p, "cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"], "sharpe": st["sharpe"],
                     "cagr_x2": run(fn(ctx, **p), cost_mult=2.0).stats["cagr"],
                     "calmar_first": h["first"]["calmar"], "calmar_second": h["second"]["calmar"]})
        curves[label] = res.daily()
    t = pd.DataFrame(rows)
    line = log_sweep("events", name, t, what=what, curves=curves)
    wf = line.get("wf", {})
    print(f"== {name}: n={len(t)} median cagr {100 * t.cagr.median():.1f}% calmar {t.calmar.median():.2f} "
          f"sharpe {t.sharpe.median():.2f} share>0 {(t.cagr > 0).mean():.2f}")
    print("   wf", {k: round(v, 3) for k, v in (wf.get("stats") or {}).items() if isinstance(v, float)}, wf.get("error", ""))
    print("   avg-of-all", {k: round(v, 3) for k, v in (wf.get("average_of_all") or {}).items() if isinstance(v, float)})
    print(t.sort_values("sharpe", ascending=False).head(4).round(3).to_string(index=False))
    t.to_csv(f"scratch/events/{name}.csv", index=False)


sweep("fomc_reaction", C.sleeve_reaction,
      {"first_min": [15, 30, 60, 120], "hold_h": [12, 24, 48, 72, 96], "universe": ["btc", "btc_eth", "majors"]},
      "after a scheduled FOMC statement hold the sign of the first N minutes until H hours after it; gross 1")
sweep("pre_expiry_short", C.sleeve_expiry,
      {"hours": [1, 2, 3, 4, 6, 8, 12, 24], "universe": ["btc", "btc_eth", "majors"]},
      "short from N hours before the last-Friday 08:00 UTC expiry until it; gross 1")
sweep("pre_fomc_long", C.sleeve_pre_fomc,
      {"hours": [2, 4, 8, 12, 24, 48], "universe": ["btc", "btc_eth", "majors"]},
      "long from N hours before a scheduled FOMC statement until 10 minutes before it; gross 1")
for ev in ("cpi", "nfp"):
    sweep(f"{ev}_reaction", lambda c, _e=ev, **p: C.sleeve_reaction(c, events=_e, **p),
          {"first_min": [30, 60], "hold_h": [12, 24, 48, 72], "universe": ["btc", "majors"], "side": [1.0, -1.0]},
          f"after a {ev.upper()} release follow (side 1) or fade (side -1) the first N minutes until H hours after; gross 1")
