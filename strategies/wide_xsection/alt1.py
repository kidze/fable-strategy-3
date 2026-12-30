"""Cross-sectional momentum + funding carry over the whole wide universe, equal weights, market neutral.

Once a day at 00:00 UTC, over every coin the liquidity rule allows that day (delisted coins included):
  momentum book : rank by the past 7 / 14 / 21 / 28-day return, long the winners, short the losers;
  carry book    : rank by the funding paid over the past 1 / 3 / 7 / 14 days, long the lowest, short the highest;
rank weights divided by each coin's own 30-day volatility, half the account long and half short, at most 5% a
coin, at least 5 coins a side. The two factor books count equally; the held book is the average of the last 7
daily books, and a coin that is no longer tradable is closed at once.

Execution rule added after the first judge run (mark g: exit orders of coins leaving the list were above 1% of a
quiet hour): a coin's position is at most 5% x min(1, its median daily dollars / 250 million). No signal changed.
"""
import numpy as np

from strategies.wide_xsection import _lib as L

PARAMS = {"mom_days": (7, 14, 21, 28), "carry_days": (1, 3, 7, 14), "mom_share": 0.5, "smooth": 7,
          "cap": 0.05, "vol_days": 30, "liq_full": 250e6}
NEIGHBOURS = {"mom_days": [(5, 10, 15, 20), (10, 21, 32, 42)],
              "carry_days": [(1, 2, 5, 10), (2, 5, 10, 21)],
              "mom_share": [0.25, 0.75], "smooth": [4, 11], "cap": [0.035, 0.075], "vol_days": [20, 45],
              "liq_full": [170e6, 375e6]}
META = {"family": "wide_xsection", "name": "alt1",
        "desc": "all tradable coins: cross-sectional momentum (1-4 weeks) + funding carry, equal weights, dollar "
                "neutral, daily, 7-day tranches, 5% cap a coin scaled down below 250M dollars of daily volume",
        "params": PARAMS}


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    d = L.Panel.from_ctx(ctx, int(p["vol_days"]))
    el = L.universe(d, universe)
    cap, side = (5 * p["cap"], 2) if universe == "majors" else (p["cap"], L.MIN_SIDE)
    kw = {"cap": cap, "min_side": side}
    mom = L.family_book(d, "mom", el, looks=p["mom_days"], **kw)
    car = L.family_book(d, "carry", el, looks=p["carry_days"], **kw)
    W = p["mom_share"] * mom + (1.0 - p["mom_share"]) * car
    W = L.liquidity_limit(L.smooth(W, int(p["smooth"]), el), d, cap, p["liq_full"])
    return L.finish(W)
