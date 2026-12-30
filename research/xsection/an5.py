"""Log the runs on years the sweeps never used (daily spot 2018 to Sept 2020), and an independent
4-hour replay of the primary that does not use the engine."""
from common import *
from lab.run import load_strategy
from lab.engine import daily_grid
from lab.longhist import long_bars

low_priority()
ctx = Ctx()
b = long_bars(ctx)
g = daily_grid(b["close"], b["open"], b["high"], b["low"])
lc = np.log(b["close"])
r1 = lc.diff()
A, Z = pd.Timestamp("2018-01-01", tz="UTC"), pd.Timestamp("2020-10-01", tz="UTC")


def resid(cols):
    out = 0
    for bw in (30, 90):
        beta = r1[cols].rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0)
        for L in (7, 14, 30, 60):
            ri = lc[cols] - lc[cols].shift(L)
            out = out + demean_rank((ri - beta.mul(lc["btc"] - lc["btc"].shift(L), axis=0)).where(ri.notna()))
    return out / 8


rows = []
coins = list(lc.columns)


def one(name, w, **extra):
    res = simulate(w.iloc[90:], ctx, grid=g, delay=extra.pop("delay", 0), start=A, end=Z,
                   cost_mult=extra.get("cost_mult", 1.0))
    st = res.stats
    rows.append({"rule": name, **extra, **{k: st.get(k) for k in ("cagr", "mdd", "calmar", "sharpe")}})


one("resid_ensemble", resid(coins))
one("resid_ensemble_cost2", resid(coins), cost_mult=2.0)
one("resid_ensemble_late1d", resid(coins), delay=1)
for x in coins:
    one(f"resid_without_{x}", resid([y for y in coins if y != x]))
one("mom_ensemble", sum(demean_rank(lc - lc.shift(L)) for L in (7, 14, 30, 60)) / 4)
for L in (1, 3, 7, 14, 21, 30, 60, 90):
    one(f"mom_L{L}", demean_rank(lc - lc.shift(L)))
t = pd.DataFrame(rows)
log_sweep("xsection", "prewindow_2018_2020", t, what="price-rank rules on daily spot 2018-01-01..2020-10-01 (years no xsection sweep used); no funding, perp costs")
print(t[["rule", "cagr", "mdd", "sharpe"]].round(2).to_string(index=False))

# ---- independent replay of the primary on 4-hour closes (no engine): fill at the decision's close ------
d = D()
w = load_strategy("strategies/xsection/primary.py").make_weights(d.ctx)
px = d.c.reindex(w.index)
ret = px.shift(-1) / px - 1.0                       # evaluation only: return of the bar after the decision
fund = d.f4.reindex(w.index).shift(-1)              # settlements inside that bar
cost = w.diff().abs() * pd.Series({c: (5 + {"btc": 1, "eth": 1, "sol": 1.5, "bnb": 1.5, "xrp": 2, "doge": 2, "ada": 2.5}[c]) / 1e4 for c in w.columns})
r = (w * ret).sum(axis=1) - (w * fund).sum(axis=1) - cost.sum(axis=1)
r = r[r.index >= DEV_START].iloc[:-1]
eq = (1 + r).cumprod()
st = stats(eq)
print(f"independent 4h replay primary: cagr {st['cagr']:+.3f} mdd {st['mdd']:.2f} sharpe {st['sharpe']:.2f} "
      f"(funding {-(w*fund).sum(axis=1)[w.index >= DEV_START].sum():+.2f} of start, simple sum)")
