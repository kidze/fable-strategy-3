"""Sweep 1: every input ALONE as an on/off gate on holding spot BTC, long daily grid 2012-06 to H.
Beside each: a placebo (the same on/off pattern shifted in time) and the number of separate 'on' spells."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.longhist import long_bars, long_grid
from lab.engine import simulate
from lab.score import log_sweep
from strategies.macro_fed._signals import signal, NO_SETTING

NAMES = ["no_hike", "rate_cut", "cuts_priced_1y", "cuts_priced_2y", "y2_falling", "y2_below_mean", "path_easing",
         "zq_easing", "curve_10y3m_pos", "curve_10y2y_pos", "curve_steepening", "real_falling", "real_negative",
         "breakeven_rising", "y10_falling", "netliq_up", "walcl_up", "reserves_up", "m2_growth_up", "m2_yoy_high",
         "dollar_weak", "euro_strong", "vix_low", "vix_below_mean", "nfci_loose", "nfci_easing", "stocks_up",
         "stocks_mom", "cpi_falling", "claims_falling"]
NS = [42, 63, 126, 252]
START = "2012-06-01"
COST = 11e-4

ctx = Ctx()
grid = long_grid(ctx, ["btc"])
b = long_bars(ctx, ["btc"])
c = b["close"]["btc"]
idx = c.index[c.index >= pd.Timestamp(START, tz="UTC")]
o = b["open"]["btc"]
ret = (o.shift(-2) / o.shift(-1) - 1.0).reindex(idx).fillna(0.0).to_numpy()   # evaluation only: next open to open


def sh(g):
    d = np.abs(np.diff(g, prepend=0.0))
    p = g * ret - COST * d
    return p.mean() / p.std() * np.sqrt(365.0)


def placebo(g):
    real = sh(g)
    shifts = np.arange(120, len(g) - 120, 11)
    v = np.array([sh(np.roll(g, k)) for k in shifts])
    return float((v >= real).mean()), float(np.median(v))


rows, curves = [], {}
variants = [("hold", 0), ("ma200", 200)] + [(nm, n) for nm in NAMES for n in ([0] if nm in NO_SETTING else NS)]
for nm, n in variants:
    if nm == "hold":
        g = pd.Series(1.0, index=idx)
    elif nm == "ma200":
        g = (c > c.rolling(200).mean()).astype(float).reindex(idx)
    else:
        g = signal(ctx, nm, n or 63, idx)
    W = pd.DataFrame({"btc:spot": g})
    r = simulate(W, ctx, grid=grid, start=pd.Timestamp(START, tz="UTC"), delay=0)
    st = r.stats
    by = st.get("by_year", {})
    d = r.daily()
    mid = d.index[len(d) // 2]
    halves = []
    for part in (d.loc[:mid], d.loc[mid:]):
        x = part.pct_change().dropna()
        halves.append(x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else 0)
    since = {}
    for label, s in (("s15", "2015-01-01"), ("s18", "2018-01-01"), ("s2010", "2020-10-01")):
        x = d.loc[s:].pct_change().dropna()
        since[label] = x.mean() / x.std() * np.sqrt(365)
    gv = g.to_numpy()
    p, med = placebo(gv) if nm != "hold" else (np.nan, np.nan)
    rows.append({"name": nm, "n": n, "cagr": st["cagr"], "mdd": st["mdd_intrabar"], "calmar": st["cagr"] / abs(st["mdd_intrabar"]),
                 "sharpe": st["sharpe"], "sh1": halves[0], "sh2": halves[1], **since, "on": gv.mean(),
                 "spells": int(((np.diff(gv) > 0.5)).sum() + (gv[0] > 0.5)), "placebo_p": p, "placebo_med_sh": med,
                 "years_up": np.mean([v > 0 for v in by.values()])})
    if nm not in ("hold", "ma200"):
        curves[f"{nm}_{n}"] = d
t = pd.DataFrame(rows)
t.to_csv("scratch/macro_fed/s1_alone.csv", index=False)
line = log_sweep("macro_fed", "s1_alone_btc_long", t[~t.name.isin(["hold", "ma200"])],
                 what="each of 30 macro inputs alone as on/off gate on spot BTC, look-back 42/63/126/252 days, long grid 2012-06 to H",
                 curves=curves)
pd.set_option("display.width", 250)
g = t.groupby("name", sort=False)[["cagr", "mdd", "calmar", "sharpe", "sh1", "sh2", "s18", "s2010", "on", "spells", "placebo_p"]].median()
print(g.round(2).to_string())
print("median all", line["median"], "share_pos", line["share_positive"])
print("wf", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"})
print("avg", line["wf"].get("average_of_all"))
