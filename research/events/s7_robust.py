"""Step 7: placebo distributions, delays, years, long/short, size of the first move."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx, to_ns
from lab.engine import simulate
from lab.score import DEV_START
from research.events.common import H1, DISC, CONF, Px, calendars, period_mask, tstat
from strategies.events import _core as C

ctx = Ctx()
px = Px(ctx)
cal = calendars(ctx)
M5 = H1 // 12
fomc = cal["fomc"]
# calendar list against the pack
mine = C.fomc_calendar()
mine = mine[(mine >= DISC[0]) & (mine < ctx.end)]
print("FOMC list matches pack:", len(mine), len(fomc), bool((mine == fomc).all()) if len(mine) == len(fomc) else False)


def per_event(ev, first_h, to_h):
    """basket of seven, each coin in its own first-move direction, after 14 bps round trip."""
    t0 = to_ns(ev)
    acc = 0
    for c in MAJORS:
        r1 = px.at(t0 + int(first_h * H1), c) - px.at(t0, c)
        r2 = px.at(t0 + int(to_h * H1), c) - px.at(t0 + int(first_h * H1) + M5, c)
        acc = acc + 1e4 * np.sign(r1) * np.expm1(r2)
    return acc / len(MAJORS) - 14


days = pd.date_range("2020-10-01", "2025-12-18", freq="D", tz="UTC")
near = np.array([(np.abs((fomc - (d + pd.Timedelta(hours=18))).total_seconds()) < 3 * 86400).any() for d in days])
rng = np.random.default_rng(5)
print("\nplacebo: 4000 random sets of 8 non-FOMC days a year at 18:00 UTC; share of sets that did as well")
for first_h, to_h in [(0.5, 24), (0.5, 48), (0.5, 72), (1.0, 48)]:
    real = per_event(fomc, first_h, to_h)
    for label, pool in (("Wed", days[(days.dayofweek == 2) & ~near]), ("any weekday", days[(days.dayofweek < 5) & ~near])):
        t = pool + pd.Timedelta(hours=18)
        x = per_event(t, first_h, to_h)
        yr = t.year.to_numpy()
        need = pd.Series(fomc.year).value_counts().to_dict()
        groups = {y: np.flatnonzero(yr == y) for y in need}
        means, sh = [], []
        for _ in range(4000):
            pick = np.concatenate([rng.choice(groups[y], need[y], replace=False) for y in need])
            v = x[pick]
            means.append(v.mean())
            sh.append(v.mean() / v.std())
        print(f"{first_h}h->{to_h}h {label:12s} FOMC net {np.nanmean(real):6.0f} bps (t {tstat(real):.1f}) | placebo mean {np.mean(means):5.0f} "
              f"p95 {np.quantile(means, 0.95):5.0f} | p(placebo mean>=FOMC) {np.mean(np.array(means) >= np.nanmean(real)):.3f} "
              f"| p(t) {np.mean(np.array(sh) >= np.nanmean(real) / np.nanstd(real)):.3f}")

print("\nper event, basket, net of 14 bps: disc | conf (n, mean, t)")
for h in (24, 48, 72):
    x = per_event(fomc, 0.5, h)
    out = []
    for per in (DISC, CONF):
        v = x[period_mask(fomc, per)]
        out.append((len(v), round(float(v.mean())), round(tstat(v), 2), round(float((v > 0).mean()), 2)))
    print(h, out, "worst", round(float(x.min())), "best", round(float(x.max())), "without best 3", round(float(np.sort(x)[:-3].mean())))

# by size of the first move and by direction
x = per_event(fomc, 0.5, 48)
t0 = to_ns(fomc)
r1 = px.at(t0 + H1 // 2, "btc") - px.at(t0, "btc")
print("\nbtc first 30m up:", int((r1 > 0).sum()), round(float(x[r1 > 0].mean())), " down:", int((r1 < 0).sum()), round(float(x[r1 < 0].mean())))
med = np.median(np.abs(r1))
print("first move above median:", round(float(x[np.abs(r1) >= med].mean())), "below:", round(float(x[np.abs(r1) < med].mean())))

# account runs: delays, costs, years
print("\naccount, first 30m, majors")
for h in (48, 72):
    for d in (1, 4, 13):
        r = simulate(C.build(ctx, C.sleeve_reaction(ctx, hold_h=h)), ctx, start=DEV_START, delay=d)
        s = r.stats
        print(h, "delay", d, f"cagr {100 * s['cagr']:.1f} mdd {100 * s['mdd']:.1f} inbar {100 * s['mdd_intrabar']:.1f} sh {s['sharpe']:.2f}",
              {int(y): round(100 * v, 1) for y, v in s["by_year"].items()} if d == 1 else "")
