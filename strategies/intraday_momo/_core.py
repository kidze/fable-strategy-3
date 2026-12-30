"""Shared code of the intraday_momo entries: two long-only day-trading rules on the seven majors.

Rule A "breakout" (momentum): a session starts at a fixed UTC time. Every N minutes: if the close is
above session open x (1 + m x the mean |move from the open| at that same time of day over the 14
sessions before), buy that coin; sell at the end of the session.
Rule B "rebound": every 5 minutes: if the return over the last W minutes is below
-m x (90-day daily volatility x sqrt(W / 1440)), buy that coin; sell after `hold` minutes.
Both: only for a coin whose last complete UTC day closed above its 50-day mean.
Each rule is an average of neighbouring settings ("members"); the coin's weight is the sum of the open
members. Everything uses only bars closed at the decision time.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from numba import njit

from lab.config import MAJORS
from lab.data import from_ns

DAY = 288
BAR_NS = 300 * 10**9

BREAKOUT = dict(starts=(720, 810, 900), ms=(1.5, 2.0, 2.5), everys=(30, 60, 240), look=14)
REBOUND = dict(windows=(240, 720), ms=(3.0, 4.0, 5.0), holds=(240, 720, 1440), vol_days=90)


class Data:
    def __init__(self, ctx, coins=MAJORS):
        g = ctx.grid()
        j = [ctx.coins.index(c) for c in coins]
        self.coins = list(coins)
        self.ts = g["ts"]
        self.n = len(self.ts)
        self.O = g["open"][:, j]
        self.C = g["close"][:, j]

    def session(self, start_min):
        m = self.ts // (60 * 10**9) - start_min
        d = m // 1440
        return (d - d[0]).astype(np.int64), ((m % 1440) // 5).astype(np.int64)

    def table(self, a, start_min):
        d, s = self.session(start_min)
        T = np.full((d[-1] + 1, DAY) + a.shape[1:], np.nan)
        T[d, s] = a
        return T

    def daily_close(self):
        """Close of each UTC day; NaN for a day that is not complete yet."""
        return pd.DataFrame(self.table(self.C, 0)[:, DAY - 1])

    def daily_vol(self, days):
        """Daily volatility from the `days` complete UTC days before the running one (per bar)."""
        r = np.log(self.daily_close()).diff()
        v = r.rolling(days, min_periods=min(days, max(10, days // 2))).std().shift(1).to_numpy()
        return v[self.session(0)[0]]

    def uptrend(self, days):
        """Last complete UTC day closed above its `days`-day mean (per bar)."""
        c = self.daily_close()
        ok = (c > c.rolling(days, min_periods=days // 2).mean()).shift(1).fillna(False).to_numpy(bool)
        return ok[self.session(0)[0]]


@njit(cache=False)
def _hold(entry, exit_now, max_bars):
    """Position state (True = long) after each bar close: enter on `entry`, leave on `exit_now` or after max_bars."""
    n = entry.shape[0]
    out = np.zeros(n, np.bool_)
    pos = False
    start = 0
    for i in range(n):
        if pos and (exit_now[i] or (max_bars > 0 and i - start >= max_bars)):
            pos = False
        if not pos and entry[i] and not exit_now[i]:
            pos = True
            start = i
        out[i] = pos
    return out


def breakout_states(D: Data, trend_days=50, starts=BREAKOUT["starts"], ms=BREAKOUT["ms"],
                    everys=BREAKOUT["everys"], look=BREAKOUT["look"]):
    """Yield one (n, coins) boolean position array per member."""
    up = D.uptrend(trend_days) if trend_days else np.ones(D.C.shape, bool)
    for start in starts:
        d, slot = D.session(start)
        T = D.table(D.C, start)
        op_t = D.table(D.O, start)[:, 0]
        move = np.abs(T / op_t[:, None, :] - 1)
        sig = np.empty_like(move)
        for j in range(move.shape[2]):
            sig[:, :, j] = (pd.DataFrame(move[:, :, j]).rolling(look, min_periods=max(5, look // 2))
                            .mean().shift(1).to_numpy())
        sig = sig[d, slot]
        op = op_t[d]
        end = slot == DAY - 1
        no_price = np.isnan(D.C)
        for m, every in itertools.product(ms, everys):
            chk = (((slot + 1) % (every // 5)) == 0) & ~end
            el = chk[:, None] & (D.C > op * (1 + m * sig)) & up & ~no_price
            yield np.column_stack([_hold(el[:, j], end, 0) for j in range(el.shape[1])])


def rebound_states(D: Data, trend_days=50, windows=REBOUND["windows"], ms=REBOUND["ms"],
                   holds=REBOUND["holds"], vol_days=REBOUND["vol_days"], wait_bars=0):
    up = D.uptrend(trend_days) if trend_days else np.ones(D.C.shape, bool)
    vol = D.daily_vol(vol_days)
    never = np.zeros(D.n, np.bool_)
    for W in windows:
        k = W // 5
        r = np.full_like(D.C, np.nan)
        r[k:] = D.C[k:] / D.C[:-k] - 1
        for m, hold in itertools.product(ms, holds):
            el = (r < -m * vol * np.sqrt(W / 1440)) & up
            yield np.column_stack([_hold(el[:, j], never, hold // 5) for j in range(el.shape[1])])


def target(D: Data, states, risk: float, coin_cap: float):
    """Sum of members: each open member holds min(coin_cap, risk / 30-day daily vol) / members of the account.
    The size of a member is fixed at its entry."""
    states = list(states)
    n_m = len(states)
    size = np.nan_to_num(np.minimum(coin_cap, risk / D.daily_vol(30))) / n_m
    P = np.zeros(D.C.shape)
    for s in states:
        first = s & ~np.vstack([np.zeros((1, s.shape[1]), bool), s[:-1]])
        held = np.where(first, size, np.nan)
        held = pd.DataFrame(held).ffill().to_numpy()
        P += np.where(s, np.nan_to_num(held), 0.0)
    return P


def to_weights(D: Data, P):
    """Rows only when some coin's target changes; other coins are NaN (left alone)."""
    prev = np.vstack([np.zeros((1, P.shape[1])), P[:-1]])
    ch = np.abs(P - prev) > 1e-9
    rows = np.flatnonzero(ch.any(axis=1))
    W = np.where(ch[rows], np.where(np.abs(P[rows]) < 1e-9, 0.0, P[rows]), np.nan)
    return pd.DataFrame(W, index=from_ns(D.ts[rows] + BAR_NS), columns=D.coins)
