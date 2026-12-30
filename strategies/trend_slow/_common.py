"""Shared rule of the trend_slow entries: a slow long / flat trend book on spot, decided once a day.

Per coin, at each daily close (00:00 UTC):
  view   = 12 trend rules, each +1 or -1: close against its n-day mean, and close against the close
           n days ago, for n in 10, 20, 50, 100, 200, 300 days. view = max(0, their mean): nothing until
           more than half say "up", full size when all do (a rule not yet warm is left out)
  weight = view x min(vol_target / realised vol, 1) / number of coins with a view
  target = mean of the last `smooth_days` daily weights (tranching: no dependence on one weekday)
  an order only when the target moved more than `band` x its size since the last order, or opened / closed
Optional `btc_gate` = N: the coins other than BTC are held only while BTC closes above its N-day mean.

Daily closes come from lab.longhist (BTC Bitstamp, others Binance spot), so every look-back is warm.
"""
import numpy as np
import pandas as pd

from lab.longhist import long_bars

SPEEDS = (10, 20, 50, 100, 200, 300)


def view(c: pd.DataFrame, speeds) -> pd.DataFrame:
    """Mean of the +1 / -1 answers of all rules, floored at zero: 0 until more than half say "up",
    1 when all do."""
    parts = []
    for n in speeds:
        parts.append(np.sign(c / c.rolling(n).mean() - 1.0).where(c.notna()).to_numpy(float))
        parts.append(np.sign(c / c.shift(n) - 1.0).where(c.notna()).to_numpy(float))
    stack = np.stack(parts)
    cnt = (~np.isnan(stack)).sum(axis=0)
    out = np.where(cnt >= len(parts) // 2, np.nansum(stack, axis=0) / np.maximum(cnt, 1), np.nan)
    return pd.DataFrame(out, index=c.index, columns=c.columns).clip(lower=0)


def band_filter(w: pd.DataFrame, band: float) -> pd.DataFrame:
    """NaN = send no order (the holding drifts)."""
    v = w.to_numpy(float)
    out = np.full(v.shape, np.nan)
    for j in range(v.shape[1]):
        last = 0.0
        for i in range(v.shape[0]):
            x = v[i, j]
            ref = max(abs(x), abs(last))
            if ref == 0.0:
                if i == 0:
                    out[i, j] = 0.0
                continue
            if abs(x - last) > band * ref or (x == 0.0) != (last == 0.0):
                out[i, j] = x
                last = x
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def targets(ctx, coins, p: dict) -> pd.DataFrame:
    """Daily targets (before the band), indexed by the close they are computed from."""
    c = long_bars(ctx, list(coins))["close"][list(coins)]
    sig = view(c, p["speeds"])
    vol = np.log(c).diff().rolling(p["vol_days"], min_periods=max(10, p["vol_days"] // 2)).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1)
    w = (sig * (p["vol_target"] / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    if p.get("btc_gate"):
        g = (c["btc"] > c["btc"].rolling(p["btc_gate"]).mean()).astype(float)
        gated = w.mul(g, axis=0)
        gated["btc"] = w["btc"]
        w = gated
    return w.rolling(p["smooth_days"], min_periods=1).mean()
