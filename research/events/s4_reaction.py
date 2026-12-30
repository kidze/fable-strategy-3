"""Step 4: reaction conditional on the outcome: does the first move continue, and does the rate surprise drift?"""
import numpy as np
import pandas as pd

from lab.data import Ctx, to_ns
from research.events.common import H1, DISC, CONF, Px, calendars, period_mask, tstat

ctx = Ctx()
px = Px(ctx)
cal = calendars(ctx)
cal["macro_all"] = cal["fomc"].append(cal["cpi"]).append(cal["nfp"]).sort_values()
cal["cpi_nfp"] = cal["cpi"].append(cal["nfp"]).sort_values()
M5 = H1 // 12
rows = []
for name in ("fomc", "cpi", "nfp", "cpi_nfp", "macro_all"):
    ev = cal[name]
    for coin in ("btc", "basket"):
        lp = px.lp[coin]
        for first_h in (0.5, 1.0, 2.0):
            for to_h in (4, 12, 24, 48, 72):
                row = {"event": name, "coin": coin, "first_h": first_h, "to_h": to_h}
                for pn, per in (("d", DISC), ("c", CONF)):
                    e = ev[period_mask(ev, per)]
                    t0 = to_ns(e)
                    r1 = px.at(t0 + int(first_h * H1), coin) - px.at(t0, coin)
                    r2 = px.at(t0 + int(to_h * H1), coin) - px.at(t0 + int(first_h * H1) + M5, coin)
                    # hourly sigma of the 14 days before the event
                    i = np.searchsorted(px.ts, t0)
                    sig = np.array([np.std(np.diff(lp[k - 14 * 288:k:12])) for k in i])
                    z = r1 / (sig * np.sqrt(first_h))
                    x = np.sign(r1) * r2
                    row[f"n_{pn}"] = len(e)
                    row[f"cont_{pn}"] = 1e4 * np.nanmean(x)
                    row[f"t_{pn}"] = tstat(x)
                    big = np.abs(z) > 1.0
                    row[f"nbig_{pn}"] = int(big.sum())
                    row[f"contbig_{pn}"] = 1e4 * np.nanmean(x[big]) if big.sum() > 2 else np.nan
                    row[f"tbig_{pn}"] = tstat(x[big])
                    row[f"up_{pn}"] = 1e4 * np.nanmean(r2[r1 > 0]) if (r1 > 0).any() else np.nan
                    row[f"dn_{pn}"] = 1e4 * np.nanmean(r2[r1 < 0]) if (r1 < 0).any() else np.nan
                rows.append(row)
T = pd.DataFrame(rows)
T.to_csv("scratch/events/s4_reaction.csv", index=False)
pd.set_option("display.width", 220)
h = T[(np.sign(T.cont_d) == np.sign(T.cont_c)) & ((T.t_d.abs() >= 1.3) | (T.tbig_d.abs() >= 1.5))]
print(len(T), "rows,", len(h), "hits")
print(h[["event", "coin", "first_h", "to_h", "n_d", "cont_d", "t_d", "contbig_d", "n_c", "cont_c", "t_c", "contbig_c", "tbig_c"]].round(1).to_string(index=False))

# outcome surprise: change of the 2-year yield (and of the 3m-ahead policy proxy) on the event day, traded once PUBLISHED
print("\nrate surprise (published next business day 23:00 UTC): sign(-d2y) * basket return after publication")
d2 = ctx.ext("macro", "dgs2").reset_index()
s = d2.set_index("ts")["value"].sort_index()
avail = d2.set_index("ts")["available_at"].sort_index()
chg = s.diff()
for name in ("fomc", "cpi", "nfp", "macro_all"):
    for hold in (24, 72, 168):
        out = []
        for per in (DISC, CONF):
            e = cal[name][period_mask(cal[name], per)]
            day = e.normalize()
            ok = np.array([d in chg.index for d in day])
            dd = day[ok]
            c = chg.reindex(dd).to_numpy()
            av = pd.DatetimeIndex(avail.reindex(dd).values)
            av = av.tz_localize("UTC") if av.tz is None else av
            t0 = to_ns(av.ceil("5min")) + M5
            r = px.at(t0 + hold * H1, "basket") - px.at(t0, "basket")
            x = -np.sign(c) * r
            big = np.abs(c) >= 0.08
            out += [int(np.isfinite(x).sum()), round(1e4 * float(np.nanmean(x)), 1), round(tstat(x), 2),
                    int(big.sum()), round(1e4 * float(np.nanmean(x[big])), 1) if big.sum() > 2 else None]
        print(name, hold, "disc n/mean/t/nbig/meanbig", out[:5], "| conf", out[5:])

# FOMC by decision type
print("\nFOMC by outcome: basket return over 0-24h and 1h-7d (bps)")
f = ctx.ext("macro", "fomc_events")
f = f[(f.scheduled == 1) & (f.ts >= DISC[0])]
e = pd.DatetimeIndex(f["ts"])
t0 = to_ns(e)
for a, b in ((0, 24), (1, 168), (-24, 0)):
    r = 1e4 * (px.at(t0 + b * H1, "basket") - px.at(t0 + a * H1, "basket"))
    for lab, m in (("hike", f.change_bp.to_numpy() > 0), ("hold", f.change_bp.to_numpy() == 0), ("cut", f.change_bp.to_numpy() < 0)):
        print((a, b), lab, int(m.sum()), round(float(np.nanmean(r[m])), 1), round(tstat(r[m]), 2))
