"""Funding and momentum across the liquid majors, dollar neutral (perpetuals). Round 2 final entry.

This is strategies/carry_funding/primary.py (audited) with every numeric setting unchanged. Once a day at
01:00 UTC (the 00:00 funding settlement is known by then):
  funding book  : rank the coins by their trailing funding; long the low payers, short the high payers;
  momentum book : rank the coins by their trailing price return; long the winners, short the losers;
  held          : mix x funding book + (1 - mix) x momentum book, averaged over the last `smooth` days.
In both books each side is weighted by 1/volatility, each side is half of the gross, and the whole book
shrinks when the average volatility is high. Several look-back lengths are averaged instead of one.

Round 2 changes only (PROTOCOL, Additions; GUIDE, Round 2):
  * only coins that pass lab.tools.tradable at the decision time are ranked or held;
  * with fewer than MIN_COINS tradable coins the book holds nothing (the audited file asked for 5 coins);
  * ranked quantities are rounded before ranking, ties averaged, coin order fixed.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.tools import tradable

COINS = list(MAJORS)     # fixed order
MIN_COINS = 4            # a market-neutral rank book needs at least this many tradable coins
DECIMALS = 10            # ranked quantities are rounded to this before ranking

PARAMS = {"fund_days": (1, 3, 7, 14), "mom_days": (14, 30, 60), "mix": 0.5, "smooth": 3, "vol_days": 30,
          "vol_ref": 0.8, "hour": 1}
NEIGHBOURS = {"fund_days": [(1, 3, 7), (3, 7, 14, 30)], "mom_days": [(7, 14, 30), (30, 60, 90)],
              "mix": [0.25, 0.75], "smooth": [1, 5], "vol_days": [20, 45]}
META = {"family": "carry_funding", "name": "final",
        "desc": "liquid majors, dollar neutral: half long-low-funding/short-high-funding rank book, half price "
                "momentum rank book, daily at 01:00 UTC",
        "params": PARAMS}


def _trailing_funding(ctx, idx, hour, days):
    """Annualised funding of the settlements in the `days` days up to each decision time."""
    off = pd.Timedelta(hours=hour)
    f = ctx.funding()[COINS].copy()
    f.index = f.index - off
    day = f.resample("1D", label="right", closed="right").sum(min_count=1)
    day.index = day.index + off
    day = day.reindex(idx)
    # a rate of exactly 0 may show as NaN: after a coin's first settlement, no sum = 0
    day = day.fillna(0.0).where(day.notna().cummax())
    return day.rolling(days, min_periods=days).mean() * 365.0


def _rank_book(x, vol, ok):
    """Long the LOW values of x, short the high ones; 1/vol inside each side; gross 1. Tradable coins only."""
    x = x.where(vol.notna() & ok).round(DECIMALS)
    n = x.notna().sum(axis=1)
    z = -(x.rank(axis=1, method="average").sub((n + 1) / 2.0, axis=0))
    z = z.where(x.notna(), 0.0).fillna(0.0).where(n >= MIN_COINS, 0.0)
    iv = z / vol
    lo, sh = iv.clip(lower=0), iv.clip(upper=0)
    return (lo.div(lo.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) * 0.5
            + sh.div((-sh.sum(axis=1)).replace(0, np.nan), axis=0).fillna(0) * 0.5)


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c = ctx.close("1d", offset=f"{p['hour']}h")[COINS]
    vol = np.log(c).diff().rolling(p["vol_days"], min_periods=max(10, 2 * p["vol_days"] // 3)).std() * np.sqrt(365.0)
    # liquidity gate: index = day ends, so each decision sees the last complete day
    ok = tradable(ctx)[COINS].reindex(c.index, method="ffill").fillna(False).astype(bool)
    book = 0.0
    if p["mix"] > 0:
        f = sum(_rank_book(_trailing_funding(ctx, c.index, p["hour"], k), vol, ok) for k in p["fund_days"])
        book = book + p["mix"] * f / len(p["fund_days"])
    if p["mix"] < 1:
        # minus the price return: the same function then goes long the winners
        m = sum(_rank_book(-(c / c.shift(k) - 1.0), vol, ok) for k in p["mom_days"])
        book = book + (1.0 - p["mix"]) * m / len(p["mom_days"])
    size = (p["vol_ref"] / vol.mean(axis=1)).clip(upper=1.5).fillna(0.0)
    w = book.mul(size, axis=0)
    if p["smooth"] > 1:
        w = w.rolling(p["smooth"], min_periods=1).mean()
    # the average over past days must not keep a coin that is not tradable now, nor a book with too few coins
    w = w.where(ok, 0.0).where(ok.sum(axis=1) >= MIN_COINS, 0.0, axis=0)
    return w.iloc[90:]
