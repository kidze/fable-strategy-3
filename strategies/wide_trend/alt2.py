"""wide_trend ALT2: the published crypto trend rule applied plainly (Zarattini, Pagani, Barbon 2025,
"Catching Crypto Trends"): an ensemble of Donchian channel breakouts, long or flat.

Per coin and lookback n in 5, 10, 20, 30, 60, 90, 150, 250, 360 days: enter on a close at the n-day high of
closes; leave on a close at or below a trailing stop, the channel's mid line, which only ever rises.
  signal   share of the nine lookbacks that are long (those the coin has history for);
  size     signal x 0.5 / 90-day volatility x 1 / number of tradable coins, cap 10% per coin;
  orders   only when the target moved more than 20% of its size since the last order (the paper's threshold).
Changes from the paper: the universe is the lab's liquidity rule (not the top 20 by size), the lab's coin cap.
"""
import numpy as np
import pandas as pd

from strategies.wide_trend._common import coin_vol, equal_shares, finish, positions, universe

PARAMS = {"speed_mult": 1.0, "vol_days": 90, "cap": 0.10, "band": 0.2}
NEIGHBOURS = {"speed_mult": [0.7, 1.4], "vol_days": [45, 130], "cap": [0.07, 0.15], "band": [0.1, 0.35]}
META = {"family": "wide_trend", "name": "alt2",
        "desc": "wide universe, long/flat ensemble of 9 Donchian breakouts with trailing mid stop, inverse vol, daily",
        "params": PARAMS}
LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
COIN_RISK = 0.5


def long_state(c: pd.DataFrame, n: int) -> np.ndarray:
    x = c.to_numpy(float)
    up = c.rolling(n).max().to_numpy(float)
    mid = (up + c.rolling(n).min().to_numpy(float)) / 2.0
    out = np.full(x.shape, np.nan)
    pos = np.zeros(x.shape[1], dtype=bool)
    stop = np.full(x.shape[1], -np.inf)
    for i in range(x.shape[0]):
        have = ~np.isnan(up[i])
        enter = have & ~pos & (x[i] >= up[i])
        leave = pos & (~have | (x[i] <= stop))
        pos = (pos & ~leave) | enter
        stop = np.where(pos, np.fmax(stop, mid[i]), -np.inf)
        out[i] = np.where(have, pos.astype(float), np.nan)
    return out


def band_filter(w: pd.DataFrame, band: float) -> pd.DataFrame:
    """NaN = send no order. An order when the target moved more than `band` x its size, or opened / closed."""
    v = w.to_numpy(float)
    out = np.full(v.shape, np.nan)
    last = np.zeros(v.shape[1])
    for i in range(v.shape[0]):
        x = v[i]
        ref = np.maximum(np.abs(x), np.abs(last))
        move = (ref > 0) & ((np.round(np.abs(x - last) - band * ref, 10) > 0) | ((x == 0.0) != (last == 0.0)))
        out[i] = np.where(move, x, np.nan)
        last = np.where(move, x, last)
    out[0] = np.where(np.isnan(out[0]), 0.0, out[0])
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c, ok, alive = universe(ctx)
    lbs = [max(3, int(round(n * p["speed_mult"]))) for n in LOOKBACKS]
    st = np.stack([long_state(c, n) for n in lbs])
    cnt = (~np.isnan(st)).sum(axis=0)
    sig = c * 0.0 + np.nansum(st, axis=0) / np.maximum(cnt, 1)
    caps = np.full(c.shape[1], float(p["cap"]))
    w = positions(sig, coin_vol(c, p["vol_days"]), equal_shares(ok), ok, COIN_RISK, caps)
    w = band_filter(w, float(p["band"]))
    return finish(w, c, alive)
