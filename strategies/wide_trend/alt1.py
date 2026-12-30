"""wide_trend ALT1: the variant the blind walk-forward picked (ret-wk-lf-core-g0-bv1 of the first sweep).

Once a day at 00:00 UTC, every tradable coin of the wide universe:
  signal   average of "is the close above the close 7, 14, 28 days ago" (+1 / -1), floored at zero (long or flat);
  size     signal x 0.5 / 30-day volatility x the coin's share;
  share    BTC and ETH hold half of the risk budget between them, all other tradable coins split the other half;
  cap      10% of the account per coin, 30% for BTC and ETH (fixed before any result);
  book     scaled so the current positions' 60-day volatility is 40% a year (at most 2x).
Weekly-horizon time-series momentum is published (Liu and Tsyvinski 2021); the BTC/ETH core and the pick among
384 variants are this lab's choice.
"""
import numpy as np

from strategies.wide_trend._common import (book_vol, coin_vol, core_shares, finish, positions, universe)

PARAMS = {"speeds": (7, 14, 28), "vol_days": 30, "core_budget": 0.5, "cap": 0.10, "core_cap": 0.30,
          "book_target": 0.4, "book_days": 60}
NEIGHBOURS = {"speeds": [(5, 10, 20), (10, 20, 40)], "vol_days": [20, 45], "core_budget": [0.33, 0.67],
              "cap": [0.07, 0.15], "core_cap": [0.2, 0.4], "book_target": [0.3, 0.55], "book_days": [40, 90]}
META = {"family": "wide_trend", "name": "alt1",
        "desc": "wide universe, long/flat 7/14/28-day momentum, inverse vol, BTC+ETH half the risk, 40% book vol, daily",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}
COIN_RISK = 0.5
CORE = ("btc", "eth")


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c, ok, alive = universe(ctx)
    sig = sum(np.sign((c / c.shift(n) - 1.0).round(10)) for n in p["speeds"]) / len(p["speeds"])
    sig = sig.clip(lower=0.0)
    caps = np.full(c.shape[1], float(p["cap"]))
    for k in CORE:
        caps[list(c.columns).index(k)] = float(p["core_cap"])
    w = positions(sig, coin_vol(c, p["vol_days"]), core_shares(ok, CORE, p["core_budget"]), ok, COIN_RISK, caps)
    w = book_vol(c, w, p["book_target"], p["book_days"], caps)
    return finish(w, c, alive)
