"""What the larger universe forces on every twin, and nothing else (research/wide_transfer/REPORT.md).

universe: "all"     every coin the liquidity rule allows that day
          "majors"  the lab's 7, with the final's own divisor (must reproduce the final)
          "outside" every coin but the lab's 9
"""
import copy

import numpy as np
import pandas as pd

from lab import config as cfg
from lab.longhist import long_bars
from lab.tools import tradable

NO_FUNDING_RECORD = ("bnx_presplit",)      # reads as zero funding before 2023: kept out of funding rules


def universe(ctx, which, uses_funding=False):
    """(wide context, coins in store order, day-end table of which of them are tradable)."""
    w = ctx.widen()
    t = tradable(w)
    if which == "majors":
        coins = list(cfg.MAJORS)
    else:
        skip = set(cfg.COINS) if which == "outside" else set()
        if uses_funding:
            skip |= set(NO_FUNDING_RECORD)
        ever = t.any(axis=0)
        coins = [c for c in w.coins if c not in skip and bool(ever[c])]
    return w, coins, t[coins]


def at_times(ok, index):
    """The day-end table carried to the decision times."""
    return ok.reindex(index, method="ffill").fillna(False).astype(bool)


def n_tradable(ok_at):
    return ok_at.sum(axis=1).clip(lower=1)


def narrowed(w, coins):
    """The same context at the same moment, showing only some columns (keeps wide tables small in memory)."""
    s = copy.copy(w)
    s.coins = list(coins)
    s._cols = [w._cols[w.coins.index(c)] for c in coins]
    s._cache = {}
    return s


def funding_of(w, coins, chunk=40):
    """w.funding()[coins], read a few columns at a time."""
    parts = [narrowed(w, coins[i:i + chunk]).funding() for i in range(0, len(coins), chunk)]
    return pd.concat(parts, axis=1).sort_index()[list(coins)]


def daily_closes(ctx, w, coins):
    """Daily closes: the 7 majors from the long daily data (as the finals), others from the wide perpetuals."""
    base = long_bars(ctx, list(cfg.MAJORS))["close"]
    other = [c for c in coins if c not in cfg.MAJORS]
    if not other:
        return base[coins]
    x = w.close("1d")[other].reindex(base.index)
    return pd.concat([base[[c for c in coins if c in cfg.MAJORS]], x], axis=1)[list(coins)]


def no_orders_in_halts(w, W):
    """NaN (no order) for a coin outside the 7 whose last complete hour had no traded dollar."""
    cols = [c for c in W.columns if str(c).split(":")[0] not in cfg.MAJORS]
    if not cols:
        return W
    dv = w.traded_dollars("1h")[cols]
    halted = (dv == 0.0).reindex(W.index, method="ffill").fillna(False).to_numpy(bool)
    out = W.copy()
    out[cols] = np.where(halted, np.nan, W[cols].to_numpy(float))
    return out
