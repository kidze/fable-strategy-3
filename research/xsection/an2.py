"""Years the sweeps never used: daily spot history 2018 to Sept 2020 (same rules on a daily clock).
Also each ensemble from 2022 on (without the 2021 boom)."""
from common import *
from signals import *
from lab.engine import daily_grid
from lab.longhist import long_bars

low_priority()
d = D()
ctx = Ctx()
b = long_bars(ctx)
g = daily_grid(b["close"], b["open"], b["high"], b["low"])
cl = b["close"]
lc = np.log(cl)
r1 = lc.diff()


def mom_d(looks=(7, 14, 30, 60)):
    return sum(demean_rank(lc - lc.shift(L)) for L in looks) / len(looks)


def resid_d(looks=(7, 14, 30, 60), betas=(30, 90)):
    out = 0
    for bw in betas:
        beta = r1.rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0)
        for L in looks:
            ri = lc - lc.shift(L)
            res = (ri - beta.mul(ri["btc"], axis=0)).where(ri.notna())
            out = out + demean_rank(res)
    return out / (len(looks) * len(betas))


def lowrank_d(x):
    return demean_rank(x)


for name, w in (("mom", mom_d()), ("resid", resid_d())):
    for start, end in (("2018-01-01", "2020-10-01"), ("2018-01-01", "2019-07-01"), ("2019-07-01", "2020-10-01"),
                       ("2018-01-01", None)):
        kw = dict(grid=g, delay=0, start=pd.Timestamp(start, tz="UTC"))
        if end:
            kw["end"] = pd.Timestamp(end, tz="UTC")
        res = simulate(w.iloc[60:], ctx, **kw)
        print(f"{name} daily spot {start}..{end or 'H'}: {line(res)}")
    res = simulate(w.iloc[60:], ctx, grid=g, delay=1, start=pd.Timestamp("2018-01-01", tz="UTC"), end=pd.Timestamp("2020-10-01", tz="UTC"))
    print(f"   one day late: {line(res)}")

# the whole lookback range, one look at a time, on the unused years
rows = []
for L in (1, 3, 7, 14, 21, 30, 60, 90):
    res = simulate(demean_rank(lc - lc.shift(L)).iloc[90:], ctx, grid=g, delay=0,
                   start=pd.Timestamp("2018-01-01", tz="UTC"), end=pd.Timestamp("2020-10-01", tz="UTC"))
    rows.append(f"L{L}: sh {res.stats['sharpe']:.2f} cagr {res.stats['cagr']:+.2f}")
print("momentum by lookback 2018..2020-09:", " | ".join(rows))

for name, fn in (("carry", w_carry), ("resid", w_resid), ("mom", w_mom)):
    w = tranche(fn(d), 6)
    r = simulate(w, d.ctx, start=pd.Timestamp("2022-01-01", tz="UTC"))
    print(f"{name} from 2022: {line(r)}  in-bar {r.stats['mdd_intrabar']:.2f}")
