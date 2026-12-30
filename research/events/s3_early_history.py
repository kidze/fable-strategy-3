"""Step 3: a third sample nobody scanned: Binance SPOT hourly bars 2017-09..2020-09 (before the window)."""
import numpy as np
import pandas as pd

from lab.data import Ctx, to_ns
from research.events.common import H1, tstat

ctx = Ctx()
lo, hi = pd.Timestamp("2017-09-01", tz="UTC"), pd.Timestamp("2020-10-01", tz="UTC")


def spot(c):
    h = ctx.ext("prices", f"spot_{c}_1h").reset_index()
    s = pd.Series(np.log(h["open"].to_numpy(float)), index=pd.DatetimeIndex(h["ts"])).sort_index()
    return s[~s.index.duplicated()]


def ret(s, ev, a, b):
    x = s.reindex(ev + pd.Timedelta(hours=b)).to_numpy() - s.reindex(ev + pd.Timedelta(hours=a)).to_numpy()
    return 1e4 * x


days = pd.date_range(lo, hi - pd.Timedelta(days=1), freq="D")
fri = days[days.dayofweek == 4]
last = pd.DatetimeIndex(pd.Series(fri, index=fri).groupby([fri.year, fri.month]).max().values)
if last.tz is None:
    last = last.tz_localize("UTC")
exp = last + pd.Timedelta(hours=8)
f = ctx.ext("macro", "fomc_events")
fomc = pd.DatetimeIndex(f[f.scheduled == 1]["ts"]).sort_values()
cpi = pd.DatetimeIndex(ctx.ext("macro", "cpi_releases")["ts"]).sort_values()
nfp = pd.DatetimeIndex(ctx.ext("macro", "nfp_releases")["ts"]).sort_values()
cut = lambda e: e[(e >= lo) & (e < hi)]
for c in ("btc", "eth"):
    s = spot(c)
    print("=====", c)
    print("last Friday of month, window ending 08:00 UTC: n mean t share_down")
    for a in (-8, -4, -2, -1):
        x = ret(s, cut(exp), a, 0)
        x = x[np.isfinite(x)]
        print(" ", a, len(x), round(x.mean(), 1), round(tstat(x), 2), round(float((x < 0).mean()), 2))
    other = fri[~fri.isin(last)] + pd.Timedelta(hours=8)
    x = ret(s, other, -4, 0)
    x = x[np.isfinite(x)]
    print("  other Fridays -4..0", len(x), round(x.mean(), 1), round(tstat(x), 2))
    x = ret(s, days + pd.Timedelta(hours=8), -4, 0)
    x = x[np.isfinite(x)]
    print("  all days 04-08", len(x), round(x.mean(), 1), round(tstat(x), 2))
    for name, ev, ws in (("fomc", fomc, [(-24, 0), (-12, 0), (0, 1), (0, 4)]), ("cpi", cpi, [(-12, 0), (0, 4)]), ("nfp", nfp, [(-12, 0), (0, 4)])):
        for a, b in ws:
            # CPI / NFP fall at :30: hourly opens sit on the hour, so the window is shifted to the hour before
            e = cut(ev).floor("1h")
            x = ret(s, e, a, b)
            x = x[np.isfinite(x)]
            print(" ", name, (a, b), len(x), round(x.mean(), 1), round(tstat(x), 2))
