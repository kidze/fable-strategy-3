"""Sweep 1: relative strength 4h..3 months, with and without skipping the last day.  Sweep 2: short reversal."""
from common import *

low_priority()
d = D()
lc = d.lc

vs = []
for L in (1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90):
    for skip in (0, 1):
        s = (lc.shift(skip * BPD) - lc.shift((skip + L) * BPD))
        for b in ("rank", "top2"):
            w0 = BUILD[b](s)
            for K, hold in ((1, "4h"), (6, "1d"), (18, "3d"), (42, "7d")):
                vs.append(({"L": L, "skip": skip, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "relative_strength", vs,
                   what="7 majors, rank on return over L days (skip 0/1 day), hold 4h/1d/3d/7d overlapping, rank or top2, gross 1 market neutral")
print(brief("relative_strength", t, wf, ["L", "skip", "hold", "build"]))

vs = []
for bars, lab in ((1, "4h"), (2, "8h"), (3, "12h"), (6, "1d"), (12, "2d"), (18, "3d"), (30, "5d")):
    s = -(lc - lc.shift(bars))
    for b in ("rank", "top2"):
        w0 = BUILD[b](s)
        for K, hold in ((1, "4h"), (3, "12h"), (6, "1d"), (18, "3d")):
            vs.append(({"look": lab, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "relative_reversal", vs,
                   what="7 majors, long the recent losers short the recent winners (lookback 4h..5d), hold 4h..3d")
print(brief("relative_reversal", t, wf, ["look", "hold"]))
