"""Sweep 2 (2020-10 .. H, 5-minute account, daily decisions): universe x long/flat spot, long/flat perp,
long/short perp, short only x speed blend x volatility scaling."""
import sys

import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
rows, curves = [], {}
MODES = {"lf_spot": dict(mode="lf", spot=True), "lf_perp": dict(mode="lf", spot=False),
         "ls_perp": dict(mode="ls", spot=False), "lsh_perp": dict(mode="ls", spot=False, short_frac=0.5),
         "so_perp": dict(mode="so", spot=False)}
BL = ["fast", "mid", "slow", "plain", "midslow", "wide", "all"]
for uni, coins in lib.UNIVERSE.items():
    for mname, mk in MODES.items():
        for bl in BL:
            for vt in [None, 0.4]:
                W = lib.build(ctx, coins=coins, kinds=("sma", "tsmom"), speeds=lib.BLENDS[bl],
                              vol_target=vt, cap=1.5, start=lib.DEV_START - pd.Timedelta("1D"), **mk)
                res = lib.run_perp(ctx, W)
                rows.append({"uni": uni, "mode": mname, "blend": bl, "vt": vt or 0, **lib.measures(res)})
                curves[f"{uni}_{mname}_{bl}_vt{vt or 0}"] = res.daily()
    print(uni, "done", flush=True)
t = pd.DataFrame(rows)
line = log_sweep("trend_slow", "s2_universe_mode", t, curves=curves,
                 what="2020-10..H perps/spot: universe x lf-spot/lf-perp/ls/half-short/short-only x 7 speed blends x vol target")
t.to_csv(r"C:\fable-strategy-3\scratch\trend_slow\s2.csv", index=False)
print("WF", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"})
print("WF picks", line["wf"]["picks"])
print("avg of all", {k: round(v, 3) for k, v in line["wf"]["average_of_all"].items()})
pd.options.display.width = 220
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "orders_per_week", "pnl_price_x", "pnl_funding_x", "pnl_cost_x"]
for key in ["uni", "mode", "blend", "vt"]:
    print(t.groupby(key)[cols].mean().round(2).to_string())
print(t.groupby(["uni", "mode"])[["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "pnl_funding_x", "pnl_cost_x"]].mean().round(2).to_string())
