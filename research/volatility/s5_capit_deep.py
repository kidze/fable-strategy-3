import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *

P, S = perp_close(), spot_bars()["close"]

def both(label, **kw):
    a = row(run(capit_w(P, **kw)))
    s = row(spot_run(capit_w(S, **kw)))
    return {"variant": label, **{k: a[k] for k in ("cagr", "mdd", "mddib", "calmar", "sharpe", "h1s", "h2s", "ordw", "gross")},
            "s_cagr": s["cagr"], "s_mddib": s["mddib"], "s_calmar": s["calmar"], "s_sharpe": s["sharpe"]}, run(capit_w(P, **kw)).daily()

def grid_sweep(name, what, variants, show=True):
    rows, curves = [], {}
    for lab, kw in variants.items():
        r, cur = both(lab, **kw)
        rows.append(r); curves[lab] = cur
    t = pd.DataFrame(rows)
    line = log_sweep("volatility", name, t, what=what, curves=curves)
    if show:
        print("==", name)
        cols = ["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s", "s_cagr", "s_mddib", "s_sharpe"]
        print(t[cols].to_string(index=False, float_format=lambda x: f"{x:5.2f}"))
        print(" mean calmar", round(t.calmar.mean(), 2), "mean sharpe", round(t.sharpe.mean(), 2), "spot mean sharpe",
              round(t.s_sharpe.mean(), 2), "share+", round((t.cagr > 0).mean(), 2), "spot share+", round((t.s_cagr > 0).mean(), 2),
              "| wf", {k: round(v, 2) for k, v in (line.get("wf", {}).get("stats") or {}).items() if k in ("cagr", "mdd", "calmar", "sharpe")})
    return t

V = {f"thr{int(th*100)}_h{h}": dict(thr=(th,), hold=h) for th in (0.05, 0.07, 0.10, 0.13) for h in (12, 24, 48, 72)}
grid_sweep("capit_thr_hold", "market 24h fall > thr, checked every 4h -> 7 majors 1.0x for h hours; perps 2020-25 and spot 2017-20", V)

V = {f"win{w}_thr{int(th*100)}": dict(thr=(th,), win=w, hold=24) for w, ths in ((8, (0.05, 0.07, 0.09)), (12, (0.05, 0.07, 0.10)), (24, (0.07, 0.10, 0.13)), (48, (0.10, 0.14, 0.18)), (72, (0.12, 0.17, 0.22))) for th in ths}
grid_sweep("capit_window", "fall window x threshold, hold 24h", V)

V = {f"step{s}_off{o}": dict(thr=(0.07, 0.10, 0.13), hold=24, step=s, offset=o) for s, offs in ((1, (0,)), (4, (0, 1, 2, 3)), (8, (0, 4)), (12, (0, 6)), (24, (0, 6, 12, 18))) for o in offs}
grid_sweep("capit_clock", "3-step thresholds 7/10/13, hold 24h, by checking clock", V)

ladders = {"l5_7_10": (0.05, 0.07, 0.10), "l7_10_13": (0.07, 0.10, 0.13), "l7_9_11": (0.07, 0.09, 0.11),
           "l5_9_13": (0.05, 0.09, 0.13), "l8_12_16": (0.08, 0.12, 0.16), "l10_13_16": (0.10, 0.13, 0.16)}
V = {f"{n}_h{h}": dict(thr=l, hold=h) for n, l in ladders.items() for h in (24, 48)}
grid_sweep("capit_ladder", "graded position: a third per threshold crossed", V)

V = {f"sig{k}_h{h}": dict(thr=(k,), kind="sig", hold=h) for k in (1.5, 2.0, 2.5, 3.0, 4.0) for h in (12, 24, 48)}
V.update({f"sigL_h{h}": dict(thr=(2.0, 3.0, 4.0), kind="sig", hold=h) for h in (24, 48)})
grid_sweep("capit_sigma_h", "fall measured in trailing sigmas", V)
