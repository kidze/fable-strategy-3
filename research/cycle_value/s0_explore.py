"""Exploration (research years only): what followed cheap and rich readings, BTC, by expanding percentile."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from research.cycle_value.lib import panel, indicators, pct, trend

ctx = Ctx()
p = panel(ctx)
x = indicators(p)
q = pct(x)
px = p["px"]
fwd = {h: np.log(px.shift(-h) / px) for h in (30, 180)}          # exploration only, never inside a strategy
start = pd.Timestamp("2012-06-01", tz="UTC")
rows = []
for c in q.columns:
    s = q[c][q.index >= start]
    for lo, hi in ((0, .1), (.1, .3), (.3, .7), (.7, .9), (.9, 1.01)):
        m = (s >= lo) & (s < hi)
        idx = s.index[m]
        rows.append({"ind": c, "bucket": f"{int(lo*100)}-{int(min(hi,1)*100)}", "days": len(idx),
                     "f30": fwd[30].reindex(idx).mean(), "f180": fwd[180].reindex(idx).mean(),
                     "f180_post2018": fwd[180].reindex(idx[idx.year >= 2019]).mean(),
                     "years": len(set(idx.year))})
t = pd.DataFrame(rows)
t.to_csv("research/cycle_value/explore_buckets.csv", index=False)
for c, g in t.groupby("ind", sort=False):
    print(c.ljust(9), "  ".join(f"{r.bucket}:{r.days:4d}d f30 {r.f30:+.2f} f180 {r.f180:+.2f}/{r.f180_post2018:+.2f}"
                                for r in g.itertuples()))

# does the reading add anything ON TOP of trend? forward 30d by (trend on/off) x (cheap/mid/rich)
tr = trend(px, (200,))
print("\nforward 30d log return by trend(200d) x valuation percentile (all / 2019+)")
for c in ("mvrv_now", "puell", "wma200", "ath"):
    out = []
    for tname, tm in (("up", tr > 0.5), ("down", tr <= 0.5)):
        for bname, lo, hi in (("cheap", 0, .25), ("mid", .25, .75), ("rich", .75, 1.01)):
            m = tm & (q[c] >= lo) & (q[c] < hi) & (q.index >= start)
            idx = q.index[m.fillna(False)]
            out.append(f"{tname}/{bname} {len(idx):4d}d {fwd[30].reindex(idx).mean():+.3f}/{fwd[30].reindex(idx[idx.year>=2019]).mean():+.3f}")
    print(c.ljust(9), " | ".join(out))

print("\nlatest percentiles at H:", {k: round(float(v), 2) for k, v in q.iloc[-1].items()})
# readings at the cycle turns (max / min close of each known swing)
turns = ["2013-12-04", "2015-01-14", "2017-12-17", "2018-12-15", "2021-04-14", "2021-11-09", "2022-11-21",
         "2024-03-13", "2025-10-06"]
print("\nexpanding percentile at turns")
for d in turns:
    t_ = pd.Timestamp(d, tz="UTC") + pd.Timedelta(days=1)
    r = q.loc[t_]
    print(d, " ".join(f"{k}={v:.2f}" for k, v in r.items() if pd.notna(v)))
