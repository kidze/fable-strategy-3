"""Do the alts follow BTC's clock with a lag? BTC's calibrated clock shifted L days, applied to ETH SOL XRP ADA DOGE BNB.
Each coin: spot, long / flat. Alone and with the coin's own trend. Basket: equal weight of the coins listed."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.longhist import long_bars, long_grid
from lab.score import log_sweep, DEV_START
from strategies.cycle_clock import _clock as K

pd.set_option("display.width", 220)
ctx = Ctx()
cl = K.Clock(ctx)
ALTS = ["eth", "sol", "xrp", "ada", "doge", "bnb"]
coins = ["btc"] + ALTS
bars = long_bars(ctx, coins)["close"]
grid = long_grid(ctx, coins)
START = pd.Timestamp("2018-07-01", tz="UTC")     # most alts listed, warm-up of the 100-day mean done
LAGS = [-90, -60, -30, 0, 30, 60, 90, 120, 180, 270, 365]
CLOCKS = {"calyear": K.calendar_year(cl), "tpl135frac": K.template(cl, half=135, unit="frac"),
          "tpl90": K.template(cl, half=90)}
TRENDS = {c: K.trend(bars[c], (20, 50, 100)) for c in coins}


def basket(sig: dict, names):
    listed = bars[names].rolling(100, min_periods=100).count() >= 100
    n = listed.sum(axis=1).replace(0, np.nan)
    W = pd.DataFrame({f"{c}:spot": sig[c].reindex(bars.index).where(listed[c], 0.0).fillna(0.0) / n for c in names})
    return W.loc[START:].fillna(0.0)


if __name__ == "__main__":
    rows, curves = [], {}
    for cn, s0 in CLOCKS.items():
        for lag in LAGS:
            s = s0.copy()
            s.index = s.index + pd.Timedelta(days=lag)      # the alt follows what BTC's clock said `lag` days ago
            s = s.reindex(bars.index)
            if lag < 0:
                s = s0.shift(lag).reindex(bars.index).ffill()   # lead: the clock is a calendar, known ahead
            s = s.fillna(1.0)
            for comb in ("alone", "and trend"):
                sig = {c: (s if comb == "alone" else s * TRENDS[c]) for c in coins}
                W = basket(sig, ALTS)
                W = K.banded(W, 0.02)
                a = simulate(W, ctx, grid=grid, start=START, delay=0)
                st = a.stats
                per = {}
                for c in ALTS:
                    w1 = pd.DataFrame({f"{c}:spot": sig[c].fillna(0.0).loc[START:]})
                    per[c] = simulate(w1, ctx, grid=grid, start=START, delay=0).stats["calmar"]
                label = f"{cn} lag{lag} {comb}"
                rows.append({"label": label, "clock": cn, "lag": lag, "comb": comb, "cagr": st["cagr"], "mdd": st["mdd"],
                             "calmar": st["calmar"], "sharpe": st["sharpe"], **{f"cal_{c}": per[c] for c in ALTS}})
                curves[label] = a.daily()
    tab = pd.DataFrame(rows)
    line = log_sweep("cycle_clock", "alts_lag", tab, curves=curves,
                     what="alt basket (ETH SOL XRP ADA DOGE BNB spot) on BTC's clock shifted by -90..365 days, alone and with own trend, from 2018-07")
    print(tab.groupby(["comb", "lag"])[["cagr", "mdd", "calmar", "sharpe"] + [f"cal_{c}" for c in ALTS]].median().round(2).to_string())
    w = line["wf"]
    print("wf", {k: round(w["stats"][k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")}, "avg-of-all",
          {k: round(v, 2) for k, v in w["average_of_all"].items()}, w["picks"])

    # references on the same window: hold the alt basket, trend alone on the alt basket, BTC clock+trend
    one = {c: pd.Series(1.0, index=bars.index) for c in coins}
    for name, sig in (("hold alts", one), ("alt trend only", TRENDS)):
        st = simulate(K.banded(basket(sig, ALTS), 0.02), ctx, grid=grid, start=START, delay=0).stats
        print(name, {k: round(st[k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")})
    for cn, s in CLOCKS.items():
        W = pd.DataFrame({"btc:spot": (s * TRENDS["btc"]).loc[START:]}).fillna(0.0)
        st = simulate(W, ctx, grid=grid, start=START, delay=0).stats
        print("btc", cn, "and trend", {k: round(st[k], 2) for k in ("cagr", "mdd", "calmar", "sharpe")})
    # where do the alts' own highs and lows sit after each halving? (days)
    h = K.halvings(ctx)
    for a_, b_ in ((h[1], h[2]), (h[2], h[3])):
        for c in coins:
            px = bars[c][(bars.index > a_) & (bars.index <= b_)].dropna()
            if len(px) < 700:
                continue
            px2 = px.iloc[: int(len(px) * 0.67)]
            t = px2.idxmax()
            bt = px[t:].idxmin()
            print(f"cycle {a_.year} {c}: top day {(t - a_).days}, low day {(bt - a_).days}")
