"""wide_trend FINAL: the published time-series momentum rule applied plainly (Moskowitz-Ooi-Pedersen 2012,
Hurst-Ooi-Pedersen 2017: blend of 1, 3 and 12 months), long AND short.

Once a day at 00:00 UTC, every tradable coin of the wide universe:
  signal   average sign of the return over the last 30, 90 and 365 days (speeds a coin is too young for are
           left out of its average);
  size     signal x 0.5 / 30-day volatility x 1 / number of tradable coins (equal risk), cap 10% per coin,
           long or short (cap fixed before any result);
  book     scaled so the current positions' 60-day volatility is 40% a year (at most 2x).
"""
import numpy as np

from strategies.wide_trend._common import book_vol, coin_vol, equal_shares, finish, positions, universe

PARAMS = {"speeds": (30, 90, 365), "vol_days": 30, "cap": 0.10, "book_target": 0.4, "book_days": 60}
NEIGHBOURS = {"speeds": [(20, 60, 270), (45, 130, 365)], "vol_days": [20, 45], "cap": [0.07, 0.15],
              "book_target": [0.3, 0.55], "book_days": [40, 90]}
META = {"family": "wide_trend", "name": "final",
        "desc": "wide universe, long/short 30/90/365-day sign momentum, inverse vol, equal risk, 40% book vol, daily",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}
COIN_RISK = 0.5


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c, ok, alive = universe(ctx)
    parts = [np.sign((c / c.shift(n) - 1.0).round(10)).to_numpy(float) for n in p["speeds"]]
    st = np.stack(parts)
    cnt = (~np.isnan(st)).sum(axis=0)
    sig = c * 0.0 + np.nansum(st, axis=0) / np.maximum(cnt, 1)
    caps = np.full(c.shape[1], float(p["cap"]))
    w = positions(sig, coin_vol(c, p["vol_days"]), equal_shares(ok), ok, COIN_RISK, caps)
    w = book_vol(c, w, p["book_target"], p["book_days"], caps)
    return finish(w, c, alive)
