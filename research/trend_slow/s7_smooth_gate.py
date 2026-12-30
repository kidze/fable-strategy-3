"""Sweep 7: (a) weekly tranches (= n-day mean of the daily target) x band, (b) market gates and
book-level volatility targeting, (c) MA hysteresis. 2020-10 .. H, 5-minute account, spot long / flat.
Sweep 8: the hour at which the day is said to close (signals from spot hourly bars)."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.config import MAJORS
from lab.data import Ctx
from lab.score import log_sweep
from research.trend_slow import lib

ctx = Ctx()
S = lib.DEV_START - pd.Timedelta("8D")
pd.options.display.width = 220
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "orders_per_week", "pnl_cost_x"]


def run(rows, curves, label, w, **tags):
    w = w.loc[w.index >= S]
    w.columns = [x if x.endswith(":spot") else f"{x}:spot" for x in w.columns]
    res = lib.run_perp(ctx, w)
    rows.append({"label": label, **tags, **lib.measures(res)})
    curves[label] = res.daily()


def log(name, rows, curves, what, group):
    t = pd.DataFrame(rows)
    line = log_sweep("trend_slow", name, t, curves=curves, what=what)
    t.to_csv(rf"C:\fable-strategy-3\scratch\trend_slow\{name}.csv", index=False)
    print(name, "WF", {k: round(v, 3) for k, v in line["wf"]["stats"].items() if k != "by_year"},
          "avg", {k: round(v, 3) for k, v in line["wf"]["average_of_all"].items()})
    print(t.groupby(group)[cols].mean().round(3).to_string())


def base(coins, speeds=lib.BLENDS["all"], vt=0.5, c=None, vd=30):
    c = lib.closes(ctx, coins) if c is None else c
    sig = lib.blend_signal(c, ("sma", "tsmom"), speeds).clip(lower=0)
    return c, sig, lib.size_signal(c, sig, vol_target=vt, vol_days=vd, cap=1.0)


rows, curves = [], {}
for uni, coins in lib.UNIVERSE.items():
    c, sig, w = base(coins)
    for sm in [1, 3, 5, 7, 10, 14]:
        ws = w.rolling(sm, min_periods=1).mean()
        for band in [0.0, 0.2, 0.3, 0.5]:
            run(rows, curves, f"{uni}_sm{sm}_b{band}", lib.apply_band(ws.loc[ws.index >= S], band),
                uni=uni, sm=sm, band=band)
log("s7_tranche_band", rows, curves, "target = n-day mean of daily target x no-trade band; 3 coin sets; spot long/flat",
    ["uni", "sm"])

rows, curves = [], {}
c, sig, w = base(MAJORS)
r = np.log(c).diff()
gates = {"none": pd.Series(1.0, index=c.index)}
for n in [100, 200]:
    up = (c["btc"] > c["btc"].rolling(n).mean()).astype(float)
    gates[f"btc_ma{n}_alts"] = up
    ab = (c > c.rolling(n).mean()).where(c.rolling(n).mean().notna())
    gates[f"breadth{n}"] = ab.mean(axis=1)
for gname, g in gates.items():
    if gname.startswith("btc_ma"):
        wg = w.mul(g, axis=0)
        wg["btc"] = w["btc"]
    else:
        wg = w.mul(g, axis=0)
    ws = wg.rolling(7, min_periods=1).mean()
    for bv in [None, 0.2, 0.3, 0.4]:
        x = ws
        if bv:
            port = (ws.shift(1) * r).sum(axis=1, min_count=1)          # the book's own past daily returns
            act = port.where(ws.shift(1).abs().sum(axis=1) > 0.02)
            unit = (port / ws.shift(1).abs().sum(axis=1).clip(lower=0.02)).where(act.notna())
            vol_u = unit.rolling(60, min_periods=20).std() * np.sqrt(365)   # vol per unit of gross
            gross_cap = (bv / vol_u).ffill()
            fac = (gross_cap / ws.abs().sum(axis=1).clip(lower=0.02)).clip(upper=1.0).fillna(1.0)
            x = ws.mul(fac, axis=0)
        run(rows, curves, f"maj7_{gname}_bv{bv}", lib.apply_band(x.loc[x.index >= S], 0.2), gate=gname, book_vol=bv or 0)
# hysteresis on the mean: in above mean*(1+h), out below mean*(1-h)
for uni, coins in lib.UNIVERSE.items():
    c = lib.closes(ctx, coins)
    for h in [0.0, 0.01, 0.03, 0.05]:
        parts = []
        for n in [20, 50, 100, 200]:
            m = c.rolling(n).mean()
            raw = pd.DataFrame(np.where(c > m * (1 + h), 1.0, np.where(c < m * (1 - h), 0.0, np.nan)),
                               index=c.index, columns=c.columns)
            parts.append(raw.ffill().where(m.notna()))
        sig = sum(p.fillna(0) for p in parts) / 4
        sig = sig.where(parts[0].notna())
        wh = lib.size_signal(c, sig, vol_target=0.5, vol_days=30, cap=1.0)
        run(rows, curves, f"{uni}_hyst{h}", lib.apply_band(wh.loc[wh.index >= S], 0.2), gate=f"hyst_{uni}_{h}", book_vol=0)
log("s8_gate_bookvol_hyst", rows, curves, "market gates, book-level vol cap, mean hysteresis; spot long/flat", ["gate"])


def off_closes(coins, hours):
    out = {}
    for coin in coins:
        h = ctx.ext("prices", f"spot_{coin}_1h").reset_index()
        t_close = h["ts"] + pd.Timedelta(hours=1)
        day = (t_close - pd.Timedelta(hours=hours)).dt.ceil("1D") + pd.Timedelta(hours=hours)
        g = pd.Series(h["close"].to_numpy(), index=pd.DatetimeIndex(day))
        s = g.groupby(level=0).last()
        out[coin] = s[s.index <= ctx.end]
    d = pd.DataFrame(out).sort_index()
    return d


rows, curves = [], {}
for uni, coins in lib.UNIVERSE.items():
    for hours in [0, 4, 8, 12, 16, 20]:
        c = off_closes(coins, hours)
        for sm in [1, 7]:
            _, _, w = base(coins, c=c)
            ws = w.rolling(sm, min_periods=1).mean()
            run(rows, curves, f"{uni}_h{hours}_sm{sm}", lib.apply_band(ws.loc[ws.index >= S], 0.2),
                uni=uni, hours=hours, sm=sm)
log("s9_close_hour", rows, curves, "day closing at 00/04/08/12/16/20 UTC x tranching; spot long/flat", ["uni", "sm", "hours"])
