"""Step 2: is the drop into the monthly expiry special? Placebos on other days / weeks / hours, per year and coin."""
import numpy as np
import pandas as pd

from lab.data import Ctx, to_ns
from lab.config import MAJORS
from research.events.common import H1, DISC, CONF, Px, calendars, period_mask, tstat

ctx = Ctx()
px = Px(ctx)
cal = calendars(ctx)
days = pd.date_range("2020-10-01", "2025-12-25", freq="D", tz="UTC")


def ret(ev, a, b, coin="basket"):
    t0 = to_ns(ev)
    return 1e4 * (px.at(t0 + int(b * H1), coin) - px.at(t0 + int(a * H1), coin))


def desc(ev, a, b, coin="basket"):
    out = []
    for per in (DISC, CONF):
        e = ev[period_mask(ev, per)]
        x = ret(e, a, b, coin)
        out += [int(np.isfinite(x).sum()), round(float(np.nanmean(x)), 1), round(tstat(x), 2)]
    return out


expm = cal["expm"]
# which day of the month (relative to the last Friday) has the 04:00-08:00 drop?
print("offset_days (from last Friday, window 04-08 UTC): n_d mean_d t_d | n_c mean_c t_c")
for off in range(-9, 10):
    print(off, desc(expm + pd.Timedelta(days=off), -4, 0))
wk = days[days.dayofweek == 4] + pd.Timedelta(hours=8)
for k in range(1, 6):  # k-th Friday of month
    e = wk[(wk.day - 1) // 7 == k - 1]
    print("friday#", k, desc(e, -4, 0))
for d, nm in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()):
    e = days[days.dayofweek == d] + pd.Timedelta(hours=8)
    print(nm, desc(e, -4, 0))
print("by end hour on expiry day (4h window ending at h):")
for h in (-8, -4, -2, 0, 2, 4, 7, 8, 12, 16):
    print(h + 8, desc(expm + pd.Timedelta(hours=h), -4, 0))
print("window grid (start,end hours to 08:00):")
for a, b in [(-8, 0), (-6, 0), (-4, 0), (-3, 0), (-2, 0), (-1, 0), (-4, -1), (-8, -4), (-12, 0), (-16, 0), (-24, 0), (0, 4), (0, 8), (0, 24)]:
    print((a, b), "basket", desc(expm, a, b), "btc", desc(expm, a, b, "btc"))
print("by year, basket -4..0 and -8..0")
for y in range(2020, 2026):
    e = expm[expm.year == y]
    x, z = ret(e, -4, 0), ret(e, -8, 0)
    print(y, len(e), round(np.nanmean(x), 1), round(float((x < 0).mean()), 2), round(np.nanmean(z), 1))
print("by coin -4..0")
for c in MAJORS:
    print(c, desc(expm, -4, 0, c))
