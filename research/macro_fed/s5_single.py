"""Sweep 5: the three fed_liq inputs alone, in pairs and together on the majors spot long/flat trend,
a wider set of look-backs, and dial floor 0 / 0.5 (5-minute account, 2020-10 to H)."""
import itertools
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.score import evaluate, log_sweep, halves
from strategies.macro_fed._signals import signal
from strategies.macro_fed._trend import long_trend

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
L = long_trend(ctx, MAJORS)
L.index = L.index + pd.Timedelta("5min")
L = L.loc[(L.index >= u("2020-09-25")) & (L.index <= ctx.end)]
NS = [21, 42, 63, 90, 126, 180, 252]
names = ("no_hike", "netliq_up", "m2_growth_up")
S = {(x, n): signal(ctx, x, n, days) for x in names for n in NS}
rows, curves = [], {}
for k in (1, 2, 3):
    for combo in itertools.combinations(names, k):
        for n in NS:
            for floor in (0.0, 0.5):
                g = sum(S[(x, n)] for x in combo) / k
                gv = floor + (1 - floor) * g.reindex(L.index.floor("1D")).to_numpy()
                ev = evaluate(L * gv[:, None], ctx, stress=False)
                b, h = ev["base"], halves(ev["_result"])
                d = ev["_result"].daily()
                x22 = d.loc["2022-01-01":].pct_change().dropna()
                lab = f"{'+'.join(combo)}_{n}_{floor}"
                rows.append({"name": lab, "inputs": "+".join(combo), "n": n, "floor": floor, "cagr": b["cagr"],
                             "mdd": b["mdd_intrabar"], "calmar": b["calmar"], "sharpe": b["sharpe"],
                             "cal1": h["first"]["calmar"], "cal2": h["second"]["calmar"],
                             "sh22": x22.mean() / x22.std() * np.sqrt(365)})
                curves[lab] = d
ev = evaluate(L, ctx, stress=False)
x22 = ev["_result"].daily().loc["2022-01-01":].pct_change().dropna()
print("ungated", round(ev["base"]["sharpe"], 2), round(ev["base"]["calmar"], 2), "sh22+", round(x22.mean() / x22.std() * np.sqrt(365), 2))
t = pd.DataFrame(rows)
line = log_sweep("macro_fed", "s5_fedliq_parts", t, what="no_hike / netliq_up / m2_growth_up alone, pairs, all three; look-back 21..252; floor 0/0.5; on 7 spot long/flat plain trend", curves=curves)
pd.set_option("display.width", 200)
g = t[t.floor == 0].pivot_table(index="inputs", columns="n", values="calmar")
print("calmar floor0"); print(g.round(2).to_string())
print("sharpe floor0"); print(t[t.floor == 0].pivot_table(index="inputs", columns="n", values="sharpe").round(2).to_string())
print("sharpe 2022+"); print(t[t.floor == 0].pivot_table(index="inputs", columns="n", values="sh22").round(2).to_string())
print("median", {k: round(v, 2) for k, v in line["median"].items()}, "wf", {k: round(v, 2) for k, v in line["wf"]["stats"].items() if k != "by_year"}, "avg", {k: round(float(v), 2) for k, v in line["wf"]["average_of_all"].items()})
print(line["wf"]["picks"])
