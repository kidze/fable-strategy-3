"""How much of it is just the market's rise? Fixed share of BTC (rebalanced daily), size for a 25% in-bar
drop, regression of each book's daily returns on BTC's, speeds by calendar year, coins left out."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.config import MAJORS
from lab.data import Ctx
from lab.metrics import stats
from lab.score import log_sweep
from lab.tools import size_for_drop
from research.trend_slow import lib

ctx = Ctx()
S = lib.DEV_START - pd.Timedelta("8D")
pd.options.display.width = 220


def trend(coins, mode="lf", spot=True, speeds=lib.BLENDS["all"], sm=5, band=0.2, **kw):
    w = lib.build(ctx, coins=coins, kinds=("sma", "tsmom"), speeds=speeds, mode=mode, spot=spot,
                  vol_target=0.5, cap=1.0, **kw)
    w = w.rolling(sm, min_periods=1).mean()
    return lib.apply_band(w.loc[w.index >= S], band)


def hold(coins, share):
    c = lib.closes(ctx, coins)
    w = c.notna().astype(float) * share / len(coins)
    w = w.loc[w.index >= S]
    w.columns = [f"{x}:spot" for x in coins]
    return w


books = {"hold_btc_25pct": hold(["btc"], 0.25), "hold_btc_40pct": hold(["btc"], 0.4),
         "hold_maj7_40pct": hold(MAJORS, 0.4),
         "lf_btc": trend(["btc"]), "lf_btceth": trend(["btc", "eth"]), "lf_maj7": trend(MAJORS),
         "lf_maj4_btc_eth_xrp_ada": trend(["btc", "eth", "xrp", "ada"]),
         "lf_alts6": trend([c for c in MAJORS if c != "btc"]),
         "lf_noDOGE": trend([c for c in MAJORS if c != "doge"]), "lf_noSOL": trend([c for c in MAJORS if c != "sol"]),
         "lf_noBNB": trend([c for c in MAJORS if c != "bnb"]),
         "ls_maj7_perp": trend(MAJORS, mode="ls", spot=False), "ls_btc_perp": trend(["btc"], mode="ls", spot=False),
         "lf_maj7_perp": trend(MAJORS, spot=False), "so_maj7_perp": trend(MAJORS, mode="so", spot=False)}
btc_d = lib.closes(ctx, ["btc"])["btc"].pct_change()
rows, curves, rets = [], {}, {}
for name, W in books.items():
    res = lib.run_perp(ctx, W)
    d = res.daily()
    r = d.pct_change().dropna()
    x = btc_d.reindex(r.index)
    ok = x.notna()
    beta = np.cov(r[ok], x[ok])[0, 1] / x[ok].var()
    alpha = (r[ok] - beta * x[ok]).mean() * 365
    resid = r[ok] - beta * x[ok]
    scale, st = size_for_drop(lambda s: lib.run_perp(ctx, W, scale=s).stats, target=0.25, lo=0.05, hi=6.0)
    no21 = r[(r.index.year != 2020) & (r.index.year != 2021)]
    rows.append({"label": name, "cagr": res.stats["cagr"], "mdd": res.stats["mdd"], "calmar": res.stats["calmar"],
                 "sharpe": res.stats["sharpe"], "beta_btc": beta, "alpha_ann": alpha,
                 "alpha_t": resid.mean() / resid.std() * np.sqrt(len(resid)) if resid.std() > 0 else 0,
                 "size25": scale, "cagr_at25": st["cagr"], "mdd_at25": st["mdd"],
                 "sharpe_2022_25": no21.mean() / no21.std() * np.sqrt(365),
                 "cagr_2022_25": (1 + no21).prod() ** (365 / len(no21)) - 1,
                 **{f"y{y}": v for y, v in res.stats["by_year"].items()}})
    curves[name] = d
    rets[name] = r
t = pd.DataFrame(rows)
log_sweep("trend_slow", "s10_bench", t, curves=curves, what="books vs a fixed share of BTC held; sized to 25% drop; leave-outs")
t.to_csv(r"C:\fable-strategy-3\scratch\trend_slow\s10.csv", index=False)
print(t.set_index("label")[["cagr", "mdd", "calmar", "sharpe", "beta_btc", "alpha_ann", "alpha_t", "size25", "cagr_at25", "sharpe_2022_25", "cagr_2022_25"]].round(2).to_string())
print(t.set_index("label")[[c for c in t.columns if c.startswith("y2")]].round(2).to_string())
R = pd.DataFrame(rets)
print("corr", R[["lf_maj7", "lf_btc", "ls_maj7_perp", "so_maj7_perp", "hold_btc_40pct"]].corr().round(2).to_string())

# speeds by calendar year (multi-coin and BTC), one speed at a time
rows = []
for uni, coins in [("btc", ["btc"]), ("maj7", MAJORS)]:
    for n in [10, 20, 30, 50, 75, 100, 150, 200, 300, 365]:
        res = lib.run_perp(ctx, trend(coins, speeds=(n,)))
        rows.append({"uni": uni, "n": n, **lib.measures(res)})
t2 = pd.DataFrame(rows)
log_sweep("trend_slow", "s11_single_speed_2020", t2, what="single speed (sma+tsmom) spot long/flat, 2020-10..H, btc and maj7")
print(t2.set_index(["uni", "n"])[["sharpe", "calmar", "h1_sharpe", "h2_sharpe"] + [c for c in t2.columns if c.startswith("y2")]].round(2).to_string())
