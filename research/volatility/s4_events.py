"""Event study of market-wide falls: perps 2020-10..H (5-minute grid) and SPOT hourly 2017..2020-09 (unseen by s3)."""
import numpy as np, pandas as pd
from research.volatility.common import *

def spot_hourly(coin):
    h = ctx.ext("prices", f"spot_{coin}_1h").reset_index()
    h["t"] = h["ts"] + pd.Timedelta(hours=1)
    return h[h.t <= ctx.end].drop_duplicates("t", keep="last").set_index("t")["close"].sort_index()

S = pd.DataFrame({c: spot_hourly(c) for c in MAJORS})
S = S.reindex(pd.date_range(S.index[0], S.index[-1], freq="1h"))
P = ctx.bars("1h")["close"][MAJORS]

def events(c, thr, win=24, step=4, kind="abs", gap_h=24):
    ret = c.pct_change(win, fill_method=None).mean(axis=1, skipna=True)
    if kind == "sig":
        one = c.pct_change(fill_method=None).mean(axis=1)
        sd = one.rolling(720, min_periods=360).std().shift(win) * np.sqrt(win)
        trig = ret < -thr * sd
    else:
        trig = ret < -thr
    trig = trig[trig.index.hour % step == 0]
    ev, last = [], None
    for t in trig.index[trig.values]:
        if last is None or t - last >= pd.Timedelta(hours=gap_h):
            ev.append(t); last = t
    return ev

def fwd(c, ev, H, lag=1):
    """mean-of-coins return from close lag hours after the trigger, held H hours."""
    r = c.shift(-(H + lag)) / c.shift(-lag) - 1       # research-only event study (uses the future on purpose)
    return r.mean(axis=1).reindex(ev).dropna()

rows = []
for label, c, lo, hi in (("spot2017_20", S, "2017-09-01", "2020-10-01"), ("perp2020_25", P, "2020-10-01", "2025-12-26")):
    c = c[(c.index < pd.Timestamp(hi, tz="UTC"))]
    for thr in (0.05, 0.07, 0.10, 0.13):
        ev = [t for t in events(c, thr) if t >= pd.Timestamp(lo, tz="UTC")]
        for H in (4, 12, 24, 48, 72, 120):
            f = fwd(c, ev, H)
            allr = (c.shift(-H) / c - 1).mean(axis=1)[c.index >= pd.Timestamp(lo, tz="UTC")].dropna()
            rows.append({"set": label, "thr": thr, "H": H, "n": len(f), "mean%": 100 * f.mean(), "med%": 100 * f.median(),
                         "win": (f > 0).mean(), "t": f.mean() / f.std() * np.sqrt(len(f)) if len(f) > 2 else np.nan,
                         "worst%": 100 * f.min(), "uncond%": 100 * allr.mean()})
t = pd.DataFrame(rows)
t.to_csv("research/volatility/events_capit.csv", index=False)
print(t.round(2).to_string(index=False))
