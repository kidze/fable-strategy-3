"""The one cluster that survived the scan: Friday evening -> Sunday. Is it the weekend, or just drift?

Same event-study rules as s3 (basket, discovery then confirmation). Compares the 48 h window started on
every weekday, both conditions, by year and by coin; and the Monday-after-weekend windows, signed by
the weekend's own move (chosen on discovery, carried to confirmation).
"""
from common import *

c = ctx()
P5 = prices("5min")
idx = pd.date_range(START, STOP - pd.Timedelta("5D"), freq="1h")
f = c.funding()[MAJORS].fillna(0.0)
cost = float(RT.mean())
F = f.cumsum().reindex(P5.index.union(f.index)).ffill()


def at(t):
    return P5.reindex(t).to_numpy()


def ret(t, hold):
    r = at(t + pd.Timedelta(hours=hold)) / at(t) - 1.0
    fu = F.reindex(t + pd.Timedelta(hours=hold)).to_numpy() - F.reindex(t).to_numpy()
    return pd.DataFrame(r, t, MAJORS), pd.DataFrame(fu, t, MAJORS)


def past(t, hours):
    a = t - pd.Timedelta("5min")
    return pd.DataFrame(at(a) / at(a - pd.Timedelta(hours=hours)) - 1.0, t, MAJORS)


def split(x):
    d, q = x[x.index < SPLIT], x[x.index >= SPLIT]
    return d, q


def fmt(x):
    d, q = split(x.dropna())
    return f"disc n={len(d):3d} {d.mean()*1e4:+7.1f} (t {tstat(d):+.1f}) | conf n={len(q):3d} {q.mean()*1e4:+7.1f} (t {tstat(q):+.1f})"


print("48h long from 21:00, basket, gross bps — by start weekday")
for d, nm in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()):
    t = idx[(idx.dayofweek == d) & (idx.hour == 21)]
    r, fu = ret(t, 48)
    p = past(t, 24)
    b = r.mean(axis=1)
    up = p.mean(axis=1) > 0
    print(f"  {nm} all   {fmt(b)}")
    print(f"  {nm} up    {fmt(b[up])}")
    print(f"  {nm} down  {fmt(b[~up])}")

t = idx[(idx.dayofweek == 4) & (idx.hour == 21)]
r, fu = ret(t, 48)
p = past(t, 24)
up = p.mean(axis=1) > 0
b = (r.mean(axis=1) - cost / 1e4 - fu.mean(axis=1))
print("\nFri21+48h long after up day, NET of cost and funding, by year (mean bps, n, sum %):")
x = b[up]
print(x.groupby(x.index.year).agg(["mean", "count", "sum"]).mul([1e4, 1, 100]).round(1).to_string())
print("without the 5 best weekends:", fmt(x.drop(x.nlargest(5).index)))
print("median:", f"disc {split(x)[0].median()*1e4:+.0f} conf {split(x)[1].median()*1e4:+.0f} bps;",
      f"share >0: disc {(split(x)[0]>0).mean():.2f} conf {(split(x)[1]>0).mean():.2f}")
print("\nby coin, own previous day up (gross bps):")
for coin in MAJORS:
    print(f"  {coin:5s} {fmt(r[coin][p[coin] > 0])}")

# ---- Monday after the weekend, signed by the weekend's move --------------------------------
print("\nafter the weekend (signed by the Sat00->now move; + = continuation):")
for d, h, hold in ((6, 21, 8), (6, 21, 24), (0, 0, 8), (0, 0, 24), (0, 8, 8), (0, 13, 8), (0, 0, 96)):
    t = idx[(idx.dayofweek == d) & (idx.hour == h)]
    r, fu = ret(t, hold)
    hours = 48 + h - (24 if d == 6 else 0)
    w = past(t, hours).mean(axis=1)
    s = np.sign(w) * r.mean(axis=1)
    print(f"  {'Sun' if d == 6 else 'Mon'} {h:02d}+{hold:2d}h {fmt(s)}")
