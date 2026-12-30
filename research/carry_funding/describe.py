"""Funding and basis, described (research years only). Writes research/carry_funding/describe.txt."""
import numpy as np
import pandas as pd

from lab.config import MAJORS, ROOT
from lab.data import Ctx

OUT = ROOT / "research" / "carry_funding" / "describe.txt"
ctx = Ctx()
f = ctx.funding()[MAJORS]
f = f[f.index >= "2020-01-01"]
lines = []


def p(*a):
    lines.append(" ".join(str(x) for x in a))


# 1. funding per year, percent of notional per year (sum of settlements, scaled to 365 days)
day = f.resample("1D").sum(min_count=1)
yr = day.groupby(day.index.year).mean() * 365 * 100
p("FUNDING received by a short, % of notional per year (by calendar year)")
p(yr.round(1).to_string())
neg = (f < 0).where(f.notna()).groupby(f.index.year).mean() * 100
p("\nshare of settlements negative, %")
p(neg.round(0).to_string())
cnt = f.notna().groupby(f.index.year).sum()
p("\nsettlements per year")
p(cnt.to_string())

# 2. persistence: trailing k-day funding vs the next h-day funding (pooled over majors, daily)
p("\nPERSISTENCE: correlation of trailing k-day mean funding with the next h-day mean (pooled)")
d = day[day.index >= "2020-10-01"]
rows = []
for k in (1, 3, 7, 14, 30):
    past = d.rolling(k).mean()
    for h in (1, 7, 30):
        fut = d.rolling(h).mean().shift(-h)          # description only, never a rule
        a, b = past.stack().dropna(), fut.stack().dropna()
        a, b = a.align(b, join="inner")
        rows.append((k, h, round(float(np.corrcoef(a, b)[0, 1]), 2)))
p(pd.DataFrame(rows, columns=["k", "h", "corr"]).pivot(index="k", columns="h", values="corr").to_string())

# 3. spot vs perpetual gap
p("\nBASIS perp/spot - 1 at hourly closes, bps (median | mean | 1% | 99% | min | max)")
pc = ctx.close("1h")[MAJORS]
basis = {}
for c in MAJORS:
    s = ctx.ext("prices", f"spot_{c}_1h")
    s = pd.Series(s["close"].to_numpy(float), index=pd.DatetimeIndex(s["ts"]) + pd.Timedelta("1h")).sort_index()
    s = s[~s.index.duplicated()]
    j = pd.concat([pc[c], s], axis=1, keys=["perp", "spot"], sort=True).dropna()
    basis[c] = (j["perp"] / j["spot"] - 1) * 1e4
B = pd.DataFrame(basis)
B = B[B.index >= "2020-10-01"]
B.to_parquet(ROOT / "scratch" / "carry_funding" / "basis_1h.parquet")
for c in MAJORS:
    b = B[c].dropna()
    p(f"{c:5s} {b.median():7.1f} {b.mean():7.1f} {b.quantile(.01):8.1f} {b.quantile(.99):8.1f} {b.min():9.1f} {b.max():8.1f}")
p("\nmean basis by year, bps")
p(B.groupby(B.index.year).mean().round(1).to_string())
p("\nstd of the 24h change of the basis by year, bps")
p((B - B.shift(24)).groupby(B.index.year).std().round(1).to_string())

# 4. adverse moves for a short leg: highest price over the next window against the close now
p("\nLARGEST RISE against a short leg, % (from a daily close to the highest price in the following window)")
bars = ctx.bars("1d")
c, h = bars["close"][MAJORS], bars["high"][MAJORS]
c = c[c.index >= "2020-10-01"]
h = h.reindex(c.index)
rows = []
for n in (1, 3, 7, 30):
    fwd = h[::-1].rolling(n, min_periods=1).max()[::-1].shift(-1)     # description only
    r = (fwd / c - 1) * 100
    rows.append(r.max().round(0).rename(f"{n}d max"))
    rows.append(r.quantile(0.99).round(0).rename(f"{n}d p99"))
p(pd.concat(rows, axis=1).to_string())
OUT.write_text("\n".join(lines), encoding="utf-8")
print("written", OUT)

