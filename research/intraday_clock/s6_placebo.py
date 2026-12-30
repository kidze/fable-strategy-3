"""Two questions for the weekend rule.

1. Placebo: the same trade started on every weekday. If only the weekend matters, Friday must stand out
   in BOTH periods. 24 neighbouring settings per weekday (entry 16/18/21 h, hold 42/51 h, up-move over
   24/72 h, coin or basket), long only, through the engine.
2. Extras: does a trend filter, volatility sizing or a minimum size of the move earn its place?
"""
from common import *
from itertools import product
from lab.engine import simulate
from lab.metrics import stats
from lab.score import log_sweep

c = ctx()
close = c.close("1h")[MAJORS]
close = close[close.index >= START - pd.Timedelta("130D")]
idx = close.index
how = idx.dayofweek * 24 + idx.hour
C = {L: (close / close.shift(L) - 1.0) for L in (24, 72, 168)}
daily = c.close("1d")[MAJORS]


def W(entry_how, hold, L, scope, flt=None, vol=False, thr=0.0):
    e = idx[how == entry_how % 168]
    x = idx[how == (entry_how + hold) % 168]
    m = C[L].reindex(e)
    if scope == "basket":
        m = pd.DataFrame(np.repeat(m.mean(axis=1).to_numpy()[:, None], 7, axis=1), e, MAJORS)
    s = (m > thr).astype(float)
    if flt:
        ma = (daily > daily.rolling(flt).mean()).astype(float)
        s = s * ma.reindex(e, method="ffill")
    s = s / 7.0
    if vol:
        v = np.log(daily).diff().rolling(30).std() * np.sqrt(365.0)
        s = (s * (0.8 / v.reindex(e, method="ffill"))).clip(upper=0.3)
    return pd.concat([s, pd.DataFrame(0.0, index=x, columns=MAJORS)]).sort_index()


def score(w):
    r = simulate(w, c, start=START)
    st = r.stats
    d = stats(r.equity[r.equity.index < SPLIT])
    q = stats(r.equity[r.equity.index >= SPLIT])
    return {"cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"], "sharpe": st["sharpe"],
            "disc_sharpe": d["sharpe"], "disc_calmar": d["calmar"], "conf_cagr": q["cagr"],
            "conf_calmar": q["calmar"], "conf_sharpe": q["sharpe"], "orders_per_week": st["orders_per_week"]}


cols = ["cagr", "mdd", "calmar", "sharpe", "disc_sharpe", "conf_cagr", "conf_calmar", "conf_sharpe"]
rows = []
for d, h, hold, L, sc in product(range(7), (16, 18, 21), (42, 51), (24, 72), ("coin", "basket")):
    rows.append({"day": "Mon Tue Wed Thu Fri Sat Sun".split()[d], "h": h, "hold": hold, "L": L, "scope": sc,
                 **score(W(d * 24 + h, hold, L, sc))})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s6_placebo.csv", index=False)
log_sweep("intraday_clock", "weekend_placebo_weekdays", T,
          what="the weekend rule started on each weekday: 24 neighbouring settings per day")
print("median of 24 settings by start weekday:")
print(T.groupby("day", sort=False)[cols].median().round(2).to_string())

# extras on the centre of the Friday family
rows = []
centre = [(4 * 24 + h, hold, L) for h, hold, L in product((16, 18, 21), (42, 51), (24, 72))]
for name, kw in (("base", {}), ("ma20", {"flt": 20}), ("ma50", {"flt": 50}), ("ma100", {"flt": 100}),
                 ("volsize", {"vol": True}), ("move>1%", {"thr": 0.01}), ("move>3%", {"thr": 0.03})):
    res = pd.DataFrame([score(W(e, hold, L, "coin", **kw)) for e, hold, L in centre])
    rows.append({"extra": name, **res.median().to_dict()})
E = pd.DataFrame(rows)
log_sweep("intraday_clock", "weekend_extras", E,
          what="median over 12 Friday settings (coin) with a trend filter / vol sizing / threshold added")
print("\nextras (median of 12 Friday settings, coin scope):")
print(E.set_index("extra")[cols + ["orders_per_week"]].round(2).to_string())
