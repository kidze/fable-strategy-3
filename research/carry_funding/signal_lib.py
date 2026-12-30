"""Funding used as a signal: across coins (long the low-funding majors, short the high) and over time."""
import numpy as np
import pandas as pd

from lab.config import MAJORS

from carry_lib import band_trades, trailing_funding


def _daily(ctx, offset="1h"):
    c = ctx.close("1d", offset=offset)[MAJORS]
    vol = np.log(c).diff().rolling(30, min_periods=20).std() * np.sqrt(365.0)
    return c, vol


def xs_weights(ctx, days=(7,), smooth=3, n=0, vol_ref=0.8, source="funding", gross=1.0, band=0.0, offset="1h"):
    """Dollar neutral. n = 0: weight by rank (all coins); n > 0: the n lowest long, the n highest short.

    source "funding": the signal is trailing funding (low = long).
    source "price"  : the twin without funding: trailing return over the same days (loser = long).
    Inside each side coins are weighted by 1/volatility; the whole book shrinks when volatility is high."""
    c, vol = _daily(ctx, offset)
    total = 0
    for k in days:
        if source == "funding":
            x = trailing_funding(ctx, MAJORS, k, offset=offset)
        elif source == "price":
            x = c / c.shift(k) - 1.0
        elif source == "funding_rel":                 # against the coin's own last 90 days
            x = trailing_funding(ctx, MAJORS, k) - trailing_funding(ctx, MAJORS, 90)
        else:
            raise ValueError(source)
        x = x.where(vol.notna())
        r = x.rank(axis=1)
        cnt = x.notna().sum(axis=1)
        z = -(r.sub((cnt + 1) / 2.0, axis=0))                       # > 0 for low values
        if n:
            lo = x.rank(axis=1, method="first") <= n
            hi = x.rank(axis=1, method="first", ascending=False) <= n
            z = lo.astype(float) - hi.astype(float)
        z = z.where(x.notna(), 0.0).fillna(0.0)
        z = z.where(cnt >= 5, 0.0)
        iv = z / vol
        long_, short_ = iv.clip(lower=0), iv.clip(upper=0)
        w = long_.div(long_.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5 \
            + short_.div((-short_.sum(axis=1)).replace(0, np.nan), axis=0).fillna(0) * 0.5
        total = total + w / len(days)
    size = (vol_ref / vol.mean(axis=1)).clip(upper=1.5).fillna(0.0) * gross
    w = total.mul(size, axis=0)
    if smooth > 1:
        w = w.rolling(smooth, min_periods=1).mean()
    w = w.iloc[60:]
    return band_trades(ctx, w, band, offset=offset) if band else w


def ts_weights(ctx, days=3, low=-0.05, high=np.inf, hold=7, risk=0.5, source="funding", cap=0.5):
    """Each coin on its own: long while trailing funding was below `low` within the last `hold` days,
    short while it was above `high` within them (both: the two cancel). Size = risk / volatility / 7.

    source "price": the twin without funding: the `days`-day return is as far in its own past
    distribution as funding would be (same share of days, expanding), so the count of signals matches."""
    c, vol = _daily(ctx)
    x = trailing_funding(ctx, MAJORS, days)
    lo_sig = (x < low)
    hi_sig = (x > high)
    if source == "price":
        ret = c / c.shift(days) - 1.0
        share = lo_sig.where(x.notna()).astype(float).expanding(min_periods=60).mean()
        rank = ret.expanding(min_periods=60).rank(pct=True)
        lo_sig = rank < share
        hi_sig = rank > 1.0 - hi_sig.where(x.notna()).astype(float).expanding(min_periods=60).mean()
    a = lo_sig.astype(float).rolling(hold, min_periods=1).max()
    b = hi_sig.astype(float).rolling(hold, min_periods=1).max()
    pos = a - b
    w = (pos * (risk / vol) / len(MAJORS)).clip(-cap, cap).where(c.notna()).fillna(0.0)
    return w.iloc[60:]
