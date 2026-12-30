"""Step 5: the FOMC continuation against its placebos, per year and coin, and on 2017-09..2020-09."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx, to_ns
from research.events.common import H1, DISC, CONF, Px, calendars, period_mask, tstat

ctx = Ctx()
px = Px(ctx)
cal = calendars(ctx)
M5 = H1 // 12
fomc = cal["fomc"]


def cont(ev, first_h, to_h, coin):
    t0 = to_ns(ev)
    r1 = px.at(t0 + int(first_h * H1), coin) - px.at(t0, coin)
    r2 = px.at(t0 + int(to_h * H1), coin) - px.at(t0 + int(first_h * H1) + M5, coin)
    return 1e4 * np.sign(r1) * r2


def two(ev, first_h, to_h, coin):
    out = []
    for per in (DISC, CONF):
        x = cont(ev[period_mask(ev, per)], first_h, to_h, coin)
        out.append((int(np.isfinite(x).sum()), round(float(np.nanmean(x)), 0), round(tstat(x), 1), round(float(np.mean(x[np.isfinite(x)] > 0)), 2)))
    return out


print("grid btc: (n, mean bps, t, hit) disc | conf")
for f in (0.25, 0.5, 1.0, 2.0, 4.0):
    print(f, "  ".join(f"{h}h {two(fomc, f, h, 'btc')[0][1:3]}|{two(fomc, f, h, 'btc')[1][1:3]}" for h in (8, 24, 48, 72, 120)))
print("by coin, first 0.5h to 48h")
for c in MAJORS + ["basket"]:
    print(c, two(fomc, 0.5, 48, c))
print("by year btc / basket, 0.5h->48h: n mean hit")
for y in range(2020, 2026):
    e = fomc[fomc.year == y]
    for c in ("btc", "basket"):
        x = cont(e, 0.5, 48, c)
        print(y, c, len(x), round(float(np.nanmean(x))), round(float(np.mean(x > 0)), 2))

# placebos: same clock time on the same weekday in the other weeks (-21..+21 days, never within 4 days of a meeting)
days = pd.date_range("2020-10-01", "2025-12-20", freq="D", tz="UTC")
print("\nplacebo: same weekday and clock time, k weeks away")
for k in (-3, -2, -1, 1, 2, 3):
    e = fomc + pd.Timedelta(weeks=k)
    e = e[(e >= DISC[0]) & (e < pd.Timestamp("2025-12-20", tz="UTC"))]
    print(k, "btc 0.5->48", two(e, 0.5, 48, "btc"), " 1->24", two(e, 1.0, 24, "btc"))
all18 = days[days.dayofweek == 2] + pd.Timedelta(hours=18)
near = np.array([(np.abs((fomc - d).total_seconds()) < 4 * 86400).any() for d in all18])
non = all18[~near]
print("all non-FOMC Wednesdays 18:00:", len(non), "btc 0.5->48", two(non, 0.5, 48, "btc"), "1->24", two(non, 1.0, 24, "btc"))
# price-only twin: every day at 18:00 whose first half hour was as large as a typical FOMC half hour
e = days + pd.Timedelta(hours=18)
t0 = to_ns(e)
r1 = px.at(t0 + H1 // 2, "btc") - px.at(t0, "btc")
r1f = px.at(to_ns(fomc) + H1 // 2, "btc") - px.at(to_ns(fomc), "btc")
thr = np.nanmedian(np.abs(r1f))
big = e[np.abs(r1) >= thr]
print("median |FOMC first 30m| btc", round(1e4 * thr), "bps; other days at 18:00 that large:", len(big))
print("  btc 0.5->48", two(big, 0.5, 48, "btc"), "1->24", two(big, 1.0, 24, "btc"))

# 2017-09..2020-09 on spot hourly bars (nobody looked at this)
lo, hi = pd.Timestamp("2017-09-01", tz="UTC"), pd.Timestamp("2020-10-01", tz="UTC")
f = ctx.ext("macro", "fomc_events")
old = pd.DatetimeIndex(f[f.scheduled == 1]["ts"]).sort_values()
old = old[(old >= lo) & (old < hi)]
print("\n2017-09..2020-09 spot hourly, n events", len(old))
for c in ("btc", "eth"):
    h = ctx.ext("prices", f"spot_{c}_1h").reset_index()
    s = pd.Series(np.log(h["open"].to_numpy(float)), index=pd.DatetimeIndex(h["ts"])).sort_index()
    s = s[~s.index.duplicated()]
    for first_h in (1, 2, 4):
        out = []
        for to_h in (8, 24, 48, 72):
            r1 = s.reindex(old + pd.Timedelta(hours=first_h)).to_numpy() - s.reindex(old).to_numpy()
            r2 = s.reindex(old + pd.Timedelta(hours=to_h)).to_numpy() - s.reindex(old + pd.Timedelta(hours=first_h)).to_numpy()
            x = 1e4 * np.sign(r1) * r2
            out.append((to_h, round(float(np.nanmean(x))), round(tstat(x), 1), round(float(np.mean(x[np.isfinite(x)] > 0)), 2)))
        print(c, first_h, "h:", out)

# daily proxy 2015-01..2017-08 (and later for comparison): sign of the FOMC day's close-to-close move, held 1-3 days
d = ctx.ext("prices", "bitstamp_btcusd_1d").reset_index()
s = pd.Series(np.log(d["close"].to_numpy(float)), index=pd.DatetimeIndex(d["ts"])).sort_index()
s = s[~s.index.duplicated()]
r = s.diff()
allf = pd.DatetimeIndex(f[f.scheduled == 1]["ts"]).sort_values().normalize()
print("\nBTC daily proxy (Bitstamp): sign(FOMC day return) x next k days (bps)")
for a, b in (("2015-01-01", "2017-09-01"), ("2017-09-01", "2020-10-01"), ("2020-10-01", "2025-12-20")):
    e = allf[(allf >= pd.Timestamp(a, tz="UTC")) & (allf < pd.Timestamp(b, tz="UTC"))]
    out = []
    for k in (1, 2, 3):
        x = 1e4 * np.sign(r.reindex(e).to_numpy()) * (s.reindex(e + pd.Timedelta(days=k)).to_numpy() - s.reindex(e).to_numpy())
        out.append((k, round(float(np.nanmean(x))), round(tstat(x), 1)))
    print(a, b, len(e), out)
