"""The weekend rule on years the discovery never touched: daily spot history (BTC from 2012, majors 2017+).

Daily grid, so the trade is Sat 00:00 -> Mon 00:00 UTC, long when the coin rose over the last 1/3/7 days.
Spot fee + slippage (no funding). Also the same trade started on every other weekday (placebo).
"""
from common import *
from lab.longhist import long_bars, long_grid
from lab.engine import simulate
from lab.metrics import stats
from lab.score import log_sweep

c = ctx()
rows = []
for label, coins in (("btc", ["btc"]), ("majors", MAJORS)):
    b = long_bars(c, coins)
    g = long_grid(c, coins)
    close = b["close"]
    cols = [f"{x}:spot" for x in coins]
    for d in range(7):               # d = weekday of the ENTRY day (5 = Saturday 00:00, i.e. Friday's close)
        for L in (1, 3, 7):
            e = close.index[close.index.dayofweek == d]
            x = close.index[close.index.dayofweek == (d + 2) % 7]
            s = (close / close.shift(L) - 1.0 > 0).astype(float).reindex(e)
            n = close.reindex(e).notna().sum(axis=1).clip(lower=1) if label == "majors" else 1
            s = s.div(n, axis=0)
            W = pd.concat([s, pd.DataFrame(0.0, index=x, columns=coins)]).sort_index().fillna(0.0)
            W.columns = cols
            st0 = "2012-06-01" if label == "btc" else "2018-01-01"
            r = simulate(W, c, grid=g, delay=0, start=pd.Timestamp(st0, tz="UTC"))
            st = r.stats
            eq = r.equity
            pre = stats(eq[eq.index < START])
            d_ = stats(eq[(eq.index >= START) & (eq.index < SPLIT)])
            q = stats(eq[eq.index >= SPLIT])
            rows.append({"set": label, "day": "Mon Tue Wed Thu Fri Sat Sun".split()[d], "L": L,
                         "cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"], "sharpe": st["sharpe"],
                         "pre2020Q4_cagr": pre["cagr"], "pre2020Q4_sharpe": pre["sharpe"],
                         "pre2020Q4_mdd": pre["mdd"], "disc_sharpe": d_["sharpe"], "conf_sharpe": q["sharpe"],
                         **{f"y{y}": v for y, v in st["by_year"].items()}})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s7_long.csv", index=False)
log_sweep("intraday_clock", "weekend_long_history", T,
          what="weekend rule on long daily spot history, every entry weekday, move over 1/3/7 days")
cols = ["cagr", "mdd", "sharpe", "pre2020Q4_cagr", "pre2020Q4_sharpe", "disc_sharpe", "conf_sharpe"]
for label in ("btc", "majors"):
    print(f"\n{label}: median over L=1,3,7 by entry day (Sat = bought at Friday's close, sold Mon 00:00)")
    print(T[T.set == label].groupby("day", sort=False)[cols].median().round(2).to_string())
    s = T[(T.set == label) & (T.day == "Sat")]
    print("Sat by year:", s[[k for k in T.columns if k.startswith("y")]].median().dropna().round(2).to_dict())
