"""Sweep 6: the macro gate against its price-only twin (BTC above its own n-day mean), and both together."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.longhist import long_bars, long_grid
from lab.engine import simulate
from lab.score import log_sweep
from strategies.macro_fed._signals import signal, NO_SETTING
from strategies.macro_fed._trend import long_trend
from research.macro_fed.s1_names import NAMES, NS

ctx = Ctx()
u = lambda s: pd.Timestamp(s, tz="UTC")
days = pd.date_range(u("2012-01-01"), u(str(ctx.end.date())), freq="1D")
one = lambda nm, ns: sum(signal(ctx, nm, n or 63, days) for n in ([0] if nm in NO_SETTING else ns)) / (1 if nm in NO_SETTING else len(ns))
fed = sum(one(x, [63, 126]) for x in ("no_hike", "netliq_up", "m2_growth_up")) / 3
all30 = sum(one(nm, NS) for nm in NAMES) / len(NAMES)
hike = one("no_hike", [63])
c = long_bars(ctx, ["btc"])["close"]["btc"]
P = {f"px{n}": (c > c.rolling(n).mean()).astype(float).reindex(days).ffill() for n in (100, 150, 200, 300)}
G = {"none": None, "fed_liq": fed, "all30": all30, "no_hike": hike, **P,
     "fed_liq*px200": fed * P["px200"], "fed_liq+px200": (fed + P["px200"]) / 2}

M = long_trend(ctx, MAJORS)
M5 = M.copy()
M5.index = M5.index + pd.Timedelta("5min")
M5 = M5.loc[(M5.index >= u("2020-09-25")) & (M5.index <= ctx.end)]
surf = {"A_btc2012": (long_trend(ctx, ["btc"]).loc[u("2012-06-01"):], long_grid(ctx, ["btc"]), u("2012-06-01"), 0),
        "B_maj2018": (M.loc[u("2018-01-01"):], long_grid(ctx, MAJORS), u("2018-01-01"), 0),
        "M_maj2020_5m": (M5, None, u("2020-10-01"), 1)}
rows = []
curves = {}
for k, (W, grid, start, delay) in surf.items():
    for nm, g in G.items():
        Wg = W if g is None else W * g.reindex(W.index.floor("1D")).fillna(1.0).to_numpy()[:, None]
        r = simulate(Wg, ctx, grid=grid, start=start, delay=delay)
        st = r.stats
        d = r.daily()
        curves[f"{k}_{nm}"] = d
        x = d.loc["2022-01-01":].pct_change().dropna()
        rows.append({"surf": k, "name": nm, "cagr": st["cagr"], "mdd": st["mdd_intrabar"], "calmar": st["cagr"] / abs(st["mdd_intrabar"]),
                     "sharpe": st["sharpe"], "sh22": x.mean() / x.std() * np.sqrt(365), "gross": st.get("avg_gross")})
t = pd.DataFrame(rows)
log_sweep("macro_fed", "s6_price_twin", t[t.name != "none"], what="macro gates vs price-only gates (BTC above n-day mean) on long/flat trend books", curves={k: v for k, v in curves.items() if not k.endswith("_none")})
for k in surf:
    print(k)
    print(t[t.surf == k].drop(columns="surf").round(2).to_string(index=False))
