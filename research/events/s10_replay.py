"""Step 10: independent replay of the event book (holding by holding on 5-minute opens), sleeves, correlations."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx, to_ns
from lab.engine import simulate
from lab.score import DEV_START
from strategies.events import _core as C
from strategies.events.primary import holdings as reaction

ctx = Ctx()
g = ctx.grid()
ts = np.asarray(g["ts"])
opens = {c: np.asarray(g["open"])[:, i] for i, c in enumerate(MAJORS[:2])}
M5 = pd.Timedelta(minutes=5)
parts = {"reaction": reaction(ctx, (15, 30, 60), 72), "expiry": C.sleeve_expiry(ctx, 4, "btc_eth", 2.0),
         "pre_fomc": C.sleeve_pre_fomc(ctx, 12, "btc_eth", 0.5)}


def simple(holds, scale):
    """Each holding alone: weight x price return - 2 x (fee+slip) x weight; summed in logs (no funding)."""
    tot, per = 0.0, []
    for a, b, w in holds:
        if a < DEV_START or b + M5 > ctx.end:
            continue
        i = np.searchsorted(ts, to_ns([a + M5])[0])
        j = np.searchsorted(ts, to_ns([b + M5])[0])
        r = sum(v * scale * (opens[c][j] / opens[c][i] - 1) - abs(v) * scale * 2 * (5 + 1) / 1e4 for c, v in w.items())
        per.append((a, r))
        tot += np.log1p(r)
    years = (ctx.end - DEV_START).days / 365.25
    return np.expm1(tot / years), pd.Series(dict(per)) if False else per


curves = {}
for name, h in list(parts.items()) + [("book", sum(parts.values(), []))]:
    cg, per = simple(h, 1.0)
    res = simulate(C.build(ctx, h), ctx, start=DEV_START)
    s = res.stats
    curves[name] = res.daily().pct_change().dropna()
    v = np.array([r for _, r in per])
    print(f"{name:9s} replay cagr {100 * cg:5.1f}%  engine cagr {100 * s['cagr']:5.1f}% inbar {100 * s['mdd_intrabar']:6.1f}% sharpe {s['sharpe']:.2f}"
          f"  price {s['pnl_price_x']:.2f} fund {s['pnl_funding_x']:.3f} cost {s['pnl_cost_x']:.3f}")
r = pd.DataFrame(curves)
tp = pd.read_parquet("results/curves/_baselines/trend_plain.marks.parquet")["equity"].pct_change()
r["trend_plain"] = tp.reindex(r.index)
r["btc"] = ctx.close("1d")["btc"].pct_change().reindex(r.index)
print(r.corr().round(2).loc[["reaction", "expiry", "pre_fomc", "book"]].to_string())
# the book without its best 5 days, and the official-size book year by year
W = C.build(ctx, sum(parts.values(), []))
o = simulate(W, ctx, start=DEV_START, scale=1.81)
d = o.daily().pct_change().dropna()
print("official x1.81 by year", {int(y): round(100 * v) for y, v in o.stats["by_year"].items()})
yrs = len(d) / 365.25
for k in (5, 10):
    rest = d.sort_values().iloc[:-k]
    print(f"without best {k} days: cagr {100 * (np.prod(1 + rest) ** (1 / yrs) - 1):.1f}%")
print("worst day", round(100 * d.min(), 1), "best day", round(100 * d.max(), 1))
