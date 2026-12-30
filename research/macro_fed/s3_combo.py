"""Sweep 3: combinations (shown only after each input alone), year-by-year gain, and a placebo for trend gates.
all30    = plain average of all 30 inputs (each averaged over its look-backs): no choosing at all
textbook = one textbook input per theme, equal votes: policy rate (no_hike), expected path (zq_easing),
           liquidity (netliq_up), dollar (dollar_weak), risk appetite (stocks_up); look-backs 63 / 126 / both
fed_liq  = no_hike + netliq_up + m2_growth_up (CHOSEN AFTER seeing sweeps 1-2)"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.longhist import long_grid
from lab.engine import simulate
from lab.score import log_sweep
from strategies.macro_fed._signals import signal, NO_SETTING
from strategies.macro_fed._trend import long_trend
from strategies._baselines import trend_plain
from research.macro_fed.s1_names import NAMES, NS

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
S = {(nm, n): signal(ctx, nm, n or 63, days) for nm in NAMES for n in ([0] if nm in NO_SETTING else NS)}
one = lambda nm, ns: sum(S[(nm, n)] for n in ([0] if nm in NO_SETTING else ns)) / (1 if nm in NO_SETTING else len(ns))
comps = {"all30": sum(one(nm, NS) for nm in NAMES) / len(NAMES)}
for lab, ns in (("63", [63]), ("126", [126]), ("both", [63, 126])):
    comps[f"textbook{lab}"] = sum(one(x, ns) for x in ("no_hike", "zq_easing", "netliq_up", "dollar_weak", "stocks_up")) / 5
    comps[f"fed_liq{lab}"] = sum(one(x, ns) for x in ("no_hike", "netliq_up", "m2_growth_up")) / 3

W_A = long_trend(ctx, ["btc"]).loc[u("2012-06-01"):]
hold = pd.DataFrame({"btc:spot": 1.0}, index=W_A.index)
surf = {"H": dict(W=hold, grid=long_grid(ctx, ["btc"]), start=u("2012-06-01"), delay=0),
        "A": dict(W=W_A, grid=long_grid(ctx, ["btc"]), start=u("2012-06-01"), delay=0),
        "B": dict(W=long_trend(ctx, MAJORS).loc[u("2018-01-01"):], grid=long_grid(ctx, MAJORS), start=u("2018-01-01"), delay=0),
        "C": dict(W=trend_plain.make_weights(ctx), grid=None, start=u("2020-10-01"), delay=1)}


def run(s, g=None, a=0.0):
    W = s["W"]
    if g is not None:
        x = g.reindex(W.index.floor("1D")).fillna(1.0).to_numpy()
        W = W * (a + (1 - a) * x)[:, None]
    r = simulate(W, ctx, grid=s["grid"], start=s["start"], delay=s["delay"])
    d = r.daily()
    st = r.stats
    return dict(cagr=st["cagr"], mdd=st["mdd_intrabar"], calmar=st["cagr"] / abs(st["mdd_intrabar"]), sharpe=st["sharpe"]), d, st


rows, curves = [], {}
for k, s in surf.items():
    m, d, st = run(s)
    rows.append({"name": "ungated", "surf": k, "a": 1.0, **m})
    print(k, "ungated  ", {a: round(float(b), 2) for a, b in m.items()}, {y: round(v, 2) for y, v in st["by_year"].items()})
    for nm, g in comps.items():
        for a in (0.0, 0.5):
            m2, d2, st2 = run(s, g, a)
            rows.append({"name": nm, "surf": k, "a": a, **m2})
            curves[f"{k}_{nm}_{a}"] = d2
    for nm, g in (("no_hike63", S[("no_hike", 63)]), ("netliq_up63", S[("netliq_up", 63)]), ("m2_growth126", S[("m2_growth_up", 126)]),
                  ("y2_below63", S[("y2_below_mean", 63)]), ("fed_liqboth", comps["fed_liqboth"])):
        m2, d2, st2 = run(s, g, 0.0)
        print(k, f"{nm:12s}", {a: round(float(b), 2) for a, b in m2.items()}, {y: round(v, 2) for y, v in st2["by_year"].items()})
t = pd.DataFrame(rows)
t.to_csv("scratch/macro_fed/s3_combo.csv", index=False)
log_sweep("macro_fed", "s3_combos", t[t.name != "ungated"], what="composites of macro inputs (all30, textbook, fed_liq), dial floor 0 / 0.5, on hold, two long trend books and trend_plain", curves=curves)
for k in surf:
    print(k)
    print(t[t.surf == k][["name", "a", "cagr", "mdd", "calmar", "sharpe"]].round(2).to_string(index=False))

# placebo for the trend gates: same on/off pattern shifted in time (fast daily account, 11 bps a fill)
print("placebo share of time-shifts doing at least as well (Sharpe), gate flat-when-off")
for k in ("H", "A", "B"):
    s = surf[k]
    o = s["grid"]["open"]
    idx = pd.DatetimeIndex(pd.to_datetime(s["grid"]["ts"], utc=True))
    close_t = idx + pd.Timedelta("1D")
    ret = pd.DataFrame(o, index=close_t).shift(-2) / pd.DataFrame(o, index=close_t).shift(-1) - 1.0   # evaluation only
    R = ret.reindex(s["W"].index).fillna(0.0).to_numpy()
    V = s["W"].to_numpy(float)

    def sh(g):
        P = V * g[:, None]
        p = (P * R).sum(1) - 11e-4 * np.abs(np.diff(P, axis=0, prepend=0.0)).sum(1)
        return p.mean() / p.std() * np.sqrt(365)

    for nm, g in (("no_hike63", S[("no_hike", 63)]), ("netliq_up63", S[("netliq_up", 63)]), ("m2_growth126", S[("m2_growth_up", 126)]),
                  ("y2_below63", S[("y2_below_mean", 63)]), ("fed_liqboth", comps["fed_liqboth"]), ("all30", comps["all30"]),
                  ("textbookboth", comps["textbookboth"])):
        x = g.reindex(s["W"].index.floor("1D")).fillna(1.0).to_numpy()
        real = sh(x)
        v = np.array([sh(np.roll(x, j)) for j in range(120, len(x) - 120, 11)])
        print(f"  {k} {nm:13s} real {real:5.2f} shifted median {np.median(v):5.2f}  p {np.mean(v >= real):.2f}")
