"""Cycle-clock signals, all walk-forward: at a decision time only halving cycles COMPLETED before it set the windows.

Cycle j = halving j -> halving j+1 (complete once halving j+1 is known). The stretch before the first halving is
not a full cycle and is never used for calibration, so the first signal is after the 2016-07-09 halving.
All signals are daily Series of 0 / 1 (1 = long), indexed by day CLOSE time, NaN while nothing is calibrated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab.longhist import long_bars

DAY = pd.Timedelta(days=1)


def btc_close(ctx) -> pd.Series:
    return long_bars(ctx, ["btc"])["close"]["btc"].dropna()


def halvings(ctx) -> list:
    return list(pd.DatetimeIndex(ctx.ext("prices", "btc_halvings")["ts"]))


class Clock:
    """BTC daily closes cut into halving cycles."""

    def __init__(self, ctx):
        c = btc_close(ctx)
        self.idx = c.index
        self.c = c
        r = np.log(c).diff().to_numpy()
        self.h = halvings(ctx)
        t = self.idx.as_unit("ns").asi8
        hn = np.array([x.as_unit("ns").value for x in self.h], dtype=np.int64)
        # last halving known at each decision time (known one minute after the block)
        self.k = np.searchsorted(hn + 60 * 10**9, t, side="right") - 1
        day = 86400 * 10**9
        self.phase = np.where(self.k >= 0, (t - hn[np.maximum(self.k, 0)]) // day, -1).astype(int)
        # completed cycles: fwd[j][p] = log return of the day FOLLOWING a decision taken at phase p
        self.fwd, self.close_by_phase = [], []
        for j in range(len(hn) - 1):
            m = np.flatnonzero((t > hn[j]) & (t <= hn[j + 1]))
            ph = ((t[m] - hn[j]) // day).astype(int)
            n = int((hn[j + 1] - hn[j]) // day)
            f = np.zeros(n)
            px = np.full(n + 1, np.nan)
            for i, p in zip(m, ph):
                if p <= n:
                    px[p] = c.iloc[i]
                if 1 <= p <= n and np.isfinite(r[i]):
                    f[p - 1] = r[i]
            self.fwd.append(f)
            self.close_by_phase.append(px)

    def series(self, per_day) -> pd.Series:
        """per_day(n_completed) -> function(phase array) -> 0/1 array. Evaluated cycle by cycle."""
        out = np.full(len(self.idx), np.nan)
        for k in sorted(set(self.k)):
            n = int(k)                       # in cycle k the cycles 0..k-1 are complete
            if n < 1:
                continue
            m = self.k == k
            out[m] = per_day(n)(self.phase[m])
        return pd.Series(out, index=self.idx)

    def mean_len(self, n) -> float:
        return float(np.mean([len(f) for f in self.fwd[:n]]))

    # ------------------------------------------------------------------ top / bottom days of completed cycles
    def top_bottom(self, j, top_frac=0.67):
        px = self.close_by_phase[j]
        lim = int(len(px) * top_frac) if top_frac < 1 else len(px)
        top = int(np.nanargmax(px[:lim]))
        bot = top + int(np.nanargmin(px[top:]))
        return top, bot


def template(cl: Clock, half=45, unit="days", forward=0, thr=0.0, use="all", align="last") -> pd.Series:
    """Average next-day return of past cycles at the same phase (smoothed); long when it is above `thr` a year.

    half     centred window of +-half days (ignored when forward > 0)
    forward  if > 0: the window is the NEXT `forward` days of the past cycles
    unit     "days" since the halving, or "frac" of the mean completed cycle length
    align    "next": align cycles on the FOLLOWING halving (days to go), its date estimated from past spacing
    use      "all" completed cycles, or "last" one only
    """
    lo, hi = (0, forward) if forward > 0 else (-half, half + 1)

    def per(n):
        js = range(n - 1, n) if use == "last" else range(n)
        L = cl.mean_len(n)
        sm = []
        for j in js:
            f = cl.fwd[j]
            m = len(f)
            k = hi - lo
            ff = np.concatenate([f[lo:] if lo < 0 else f[:0], f, f, f[: max(hi, 0)]])
            cs = np.concatenate([[0.0], np.cumsum(ff)])
            sm.append((cs[k: k + m] - cs[:m]) / k)

        def fn(p):
            v = np.zeros(len(p))
            for s, j in zip(sm, js):
                m = len(s)
                if unit == "frac":
                    i = (np.floor((p / L) % 1.0 * m)).astype(int) % m
                elif align == "next":
                    i = (p + int(round(m - L))) % m
                else:
                    i = p % m
                v += s[i]
            v = v / len(sm) * 365.0
            return (v > thr).astype(float)

        return fn

    return cl.series(per)


def worst_stretch(cl: Clock, smooth=0, unit="days") -> pd.Series:
    """Flat during the one contiguous phase stretch in which the completed cycles lost the most (Kadane)."""

    def per(n):
        L = int(round(cl.mean_len(n)))
        S = np.zeros(L)
        for f in cl.fwd[:n]:
            if unit == "frac":
                edges = np.linspace(0, len(f), L + 1)
                cs = np.concatenate([[0.0], np.cumsum(f)])
                S += np.diff(np.interp(edges, np.arange(len(f) + 1), cs))
            else:
                g = np.resize(f, L)
                S += g
        best, bx, by, cur, start = 0.0, 0, 0, 0.0, 0
        for i, x in enumerate(S):
            if cur >= 0:
                cur, start = 0.0, i
            cur += x
            if cur < best:
                best, bx, by = cur, start, i + 1

        def fn(p):
            i = (p % L)
            return (~((i >= bx) & (i < by))).astype(float)

        return fn

    return cl.series(per)


def top_bottom_days(cl: Clock, agg="mean", margin=0, top_frac=0.67) -> pd.Series:
    """Flat from the past cycles' top day to their bottom day (days since halving)."""
    f = {"mean": np.mean, "min": np.min, "last": lambda a: a[-1], "max": np.max}[agg]

    def per(n):
        tb = [cl.top_bottom(j, top_frac) for j in range(n)]
        x = f([a for a, _ in tb]) - margin
        y = f([b for _, b in tb]) - margin

        def fn(p):
            return (~((p >= x) & (p < y))).astype(float)

        return fn

    return cl.series(per)


def buckets(cl: Clock, size=180) -> pd.Series:
    """Cycle cut into blocks of `size` days; long in a block whose average past-cycle return was positive."""

    def per(n):
        nb = int(np.ceil(max(len(f) for f in cl.fwd[:n]) / size))
        val = np.zeros(nb)
        for b in range(nb):
            xs = [f[b * size:(b + 1) * size].mean() for f in cl.fwd[:n] if len(f) > b * size]
            val[b] = np.mean(xs)

        def fn(p):
            return (val[np.minimum(p // size, nb - 1)] > 0).astype(float)

        return fn

    return cl.series(per)


def top_then_wait(cl: Clock, margin=0, agg="mean", top_frac=0.67) -> pd.Series:
    """Exit on the past cycles' top day after the halving; re-enter once the highest close of this cycle is
    as old as past cycles took from top to bottom."""
    f = {"mean": np.mean, "min": np.min, "last": lambda a: a[-1]}[agg]
    out = np.full(len(cl.idx), np.nan)
    px = cl.c.to_numpy()
    k_prev, exited, state, hi, hi_i = None, False, 1.0, -np.inf, 0
    for i in range(len(cl.idx)):
        n = int(cl.k[i])
        if n < 1:
            continue
        if n != k_prev:
            tb = [cl.top_bottom(j, top_frac) for j in range(n)]
            x = f([a for a, _ in tb]) - margin
            wait = f([b - a for a, b in tb]) - margin
            k_prev, exited, state, hi, hi_i = n, False, 1.0, -np.inf, i
        p = cl.phase[i]
        if px[i] > hi:
            hi, hi_i = px[i], i
        if state == 1.0 and not exited and p >= x:
            state, exited = 0.0, True
        elif state == 0.0 and (i - hi_i) >= wait:
            state = 1.0
        out[i] = state
    return pd.Series(out, index=cl.idx)


def calendar_year(cl: Clock, min_years=1) -> pd.Series:
    """Year 0 (halving year) .. 3 of the four-year calendar: long when past years of the same kind rose."""
    c = cl.c
    yr = (c.index - DAY).year
    ye = c.groupby(yr).last()
    first_full = 2012
    ret = {int(y): float(np.log(ye[y] / ye[y - 1])) for y in ye.index if y - 1 in ye.index and y >= first_full}
    out = np.full(len(c), np.nan)
    for i, t in enumerate(c.index):
        y = t.year                      # the day FOLLOWING the decision
        past = [v for yy, v in ret.items() if yy < y and (yy - y) % 4 == 0]
        if len(past) >= min_years:
            out[i] = float(np.mean(past) > 0)
    return pd.Series(out, index=c.index)


def seasonal(cl: Clock, what="month", min_years=3, stat="mean") -> pd.Series:
    """Month-of-year / quarter seasonality, expanding: long when the same month rose on average before."""
    c = cl.c
    d = c.index - DAY                                     # the day that ended at each close
    key = d.year * 100 + (d.month if what == "month" else d.quarter)
    last = c.groupby(key).last()
    ret = np.log(last).diff().dropna()                    # one return per past month / quarter
    ret_key = ret.index.to_numpy()
    out = np.full(len(c), np.nan)
    cache = {}
    for i, t in enumerate(c.index):
        y, s = t.year, (t.month if what == "month" else t.quarter)     # period of the NEXT day
        if (y, s) not in cache:
            past = ret.to_numpy()[(ret_key % 100 == s) & (ret_key // 100 < y)]
            if len(past) >= min_years:
                v = np.mean(past) if stat == "mean" else (np.median(past) if stat == "median" else np.mean(past > 0) - 0.5)
                cache[(y, s)] = float(v > 0)
            else:
                cache[(y, s)] = np.nan
        out[i] = cache[(y, s)]
    return pd.Series(out, index=c.index)


def trend(c: pd.Series, means=(50, 100, 200)) -> pd.Series:
    """Share of the moving averages the close is above (0 .. 1)."""
    s = sum((c > c.rolling(n).mean()).astype(float) for n in means) / len(means)
    return s.where(c.rolling(max(means)).mean().notna())


def combine(clock: pd.Series, tr: pd.Series, how="and") -> pd.Series:
    t = tr.reindex(clock.index)
    if how == "and":
        out = clock * t
    elif how == "avg":
        out = 0.5 * (clock + t)
    elif how == "or":
        out = np.maximum(clock, t)
    elif how == "tilt":               # trend always, full size only when the clock agrees
        out = t * (0.5 + 0.5 * clock)
    else:
        raise ValueError(how)
    return out.where(clock.notna() & t.notna())


def vol_size(c: pd.Series, target=0.0, days=30, cap=1.5) -> pd.Series:
    if not target:
        return pd.Series(1.0, index=c.index)
    v = np.log(c).diff().rolling(days).std() * np.sqrt(365.0)
    return (target / v).clip(upper=cap)


def banded(w: pd.DataFrame, band=0.1) -> pd.DataFrame:
    """Only move a target when it changed by more than `band` (or went to zero)."""
    a = w.to_numpy(float).copy()
    last = np.zeros(a.shape[1])
    for i in range(len(a)):
        row = a[i]
        mv = ((np.abs(row - last) > band) | ((row == 0.0) & (last != 0.0))) & np.isfinite(row)
        last = np.where(mv, row, last)
        a[i] = last
    return pd.DataFrame(a, index=w.index, columns=w.columns)
