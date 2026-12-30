"""Sweep 8: the entry's own base book (7 majors long/flat trend on perps) with EVERY input x look-back as a gate,
for an honest walk-forward pick; twins (ungated, price gate, all30) at the official 25%-drop size."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.longhist import long_bars
from lab.score import evaluate, log_sweep
from lab.tools import size_for_drop, wf_pick
from lab.engine import simulate
from lab.score import DEV_START
from strategies.macro_fed._signals import signal, NO_SETTING
from strategies.macro_fed import primary, alt1
from research.macro_fed.s1_names import NAMES, NS

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
S = {(nm, n): signal(ctx, nm, n or 63, days) for nm in NAMES for n in ([0] if nm in NO_SETTING else NS)}
base = primary.make_weights(ctx, floor=1.0)        # floor 1 = the gate does nothing
entry = primary.make_weights(ctx)


def on(W, g):
    return W.mul(g.reindex(W.index.floor("1D")).fillna(1.0).to_numpy(), axis=0)


def sized(W):
    s, st = size_for_drop(lambda k: simulate(W, ctx, start=DEV_START, scale=k).stats)
    r = simulate(W, ctx, start=DEV_START, scale=s)
    x = r.daily().pct_change().dropna()
    y = x.loc["2022-01-01":]
    return dict(scale=round(s, 2), cagr=round(r.stats["cagr"], 3), sharpe=round(r.stats["sharpe"], 2),
                sh22=round(y.mean() / y.std() * np.sqrt(365), 2),
                cagr22=round((1 + y).prod() ** (365 / len(y)) - 1, 3), vol=round(x.std() * np.sqrt(365), 3))


c = long_bars(ctx, ["btc"])["close"]["btc"]
px = lambda n: (c > c.rolling(n).mean()).astype(float).reindex(days).ffill()
all30 = sum(sum(S[(nm, n)] for n in ([0] if nm in NO_SETTING else NS)) / (1 if nm in NO_SETTING else 4) for nm in NAMES) / len(NAMES)
for label, W in (("entry", entry), ("ungated", base), ("price200", on(base, px(200))), ("price100", on(base, px(100))),
                 ("all30", on(base, all30)), ("tp_entry", alt1.make_weights(ctx)), ("tp_ungated", alt1.make_weights(ctx, floor=1.0))):
    print(f"{label:11s}", sized(W))
rows, curves = [], {}
for (nm, n), g in S.items():
    ev = evaluate(on(base, g), ctx, stress=False)
    b = ev["base"]
    rows.append({"name": nm, "n": n, "cagr": b["cagr"], "mdd": b["mdd_intrabar"], "calmar": b["calmar"], "sharpe": b["sharpe"]})
    curves[f"{nm}_{n}"] = ev["_result"].daily()
t = pd.DataFrame(rows)
line = log_sweep("macro_fed", "s8_long7perp_all_gates", t, what="every macro input x look-back as on/off gate on 7 majors long/flat perp trend, 2020-10 to H (the entry's base)", curves=curves)
print("median", {k: round(v, 3) for k, v in line["median"].items()}, "share_pos", line["share_positive"])
w = line["wf"]
print("wf", {k: round(v, 3) for k, v in w["stats"].items() if k != "by_year"}, "avg", {k: round(float(v), 3) for k, v in w["average_of_all"].items()})
print(w["picks"])
first = min(w["picks"])
for label, W in (("ungated", base), ("entry", entry)):
    x = evaluate(W, ctx, stress=False)["_result"].daily().loc[f"{first}-01-01":].pct_change().dropna()
    eq = (1 + x).cumprod()
    print(label, "since", first, "sharpe", round(x.mean() / x.std() * np.sqrt(365), 2), "cagr", round(eq.iloc[-1] ** (365 / len(x)) - 1, 3), "dd", round((eq / eq.cummax() - 1).min(), 3))
# correlation of the three entries (daily)
