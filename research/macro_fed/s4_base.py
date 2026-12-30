"""Sweep 4: which side of the book the macro score should touch (5-minute account, 2020-10 to H)."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.score import evaluate, log_sweep, halves
from strategies.macro_fed._signals import signal, NO_SETTING
from strategies.macro_fed._trend import long_trend
from strategies._baselines import trend_plain
from research.macro_fed.s1_names import NAMES, NS

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
one = lambda nm, ns: sum(signal(ctx, nm, n or 63, days) for n in ([0] if nm in NO_SETTING else ns)) / (1 if nm in NO_SETTING else len(ns))
G = {"fed_liq": sum(one(x, [63, 126]) for x in ("no_hike", "netliq_up", "m2_growth_up")) / 3,
     "all30": sum(one(nm, NS) for nm in NAMES) / len(NAMES)}
T = trend_plain.make_weights(ctx)
L = long_trend(ctx, MAJORS)
L.index = L.index + pd.Timedelta("5min")
L = L.loc[(L.index >= u("2020-09-25")) & (L.index <= ctx.end)]
rows, curves = [], {}


def go(label, W):
    ev = evaluate(W, ctx)
    b = ev["base"]
    h = halves(ev["_result"])
    rows.append({"name": label, "cagr": b["cagr"], "mdd": b["mdd_intrabar"], "calmar": b["calmar"], "sharpe": b["sharpe"],
                 "cal1": h["first"]["calmar"], "cal2": h["second"]["calmar"], "x2": ev["cost2"]["cagr"], "late": ev["late"]["cagr"],
                 "size25": None})
    curves[label] = ev["_result"].daily()


def g_on(W, name):
    return G[name].reindex(W.index.floor("1D")).fillna(1.0).to_numpy()[:, None]


go("trend_plain", T)
go("long7spot", L)
for nm in G:
    v = T.to_numpy(float)
    lo, sh = np.maximum(v, 0), np.minimum(v, 0)
    x = g_on(T, nm)
    for lab, out in (("both_sides", v * x), ("longs_only_scaled", lo * x + sh), ("tilt", lo * x + sh * (1 - x)),
                     ("long_side", lo * x)):
        go(f"tp_{nm}_{lab}", pd.DataFrame(out, index=T.index, columns=T.columns))
    go(f"long7spot_{nm}", L * g_on(L, nm))
t = pd.DataFrame(rows).drop(columns="size25")
log_sweep("macro_fed", "s4_sides", t[~t.name.isin(["trend_plain", "long7spot"])],
          what="fed_liq and all30 scores applied to longs/shorts of trend_plain and to long/flat spot majors trend", curves={k: v for k, v in curves.items() if k not in ("trend_plain", "long7spot")})
print(t.round(2).to_string(index=False))
