"""Shared signal code of the wide_shock family (extreme moves and crowded funding on the wide universe).

Every value at a row uses that row and earlier only. Universe: lab.tools.tradable on the wide store, read at
the decision time. A coin with no traded dollars in the hour before a decision (an exchange halt) is left alone.

Position of an event coin = level x min(cap, gross / number of coins with a view).
Caps fixed before any result, at size 1: long 10% of the account per coin, short 5% per coin, gross 1.0
(0.5 a side in the two-sided books).
"""
import numpy as np
import pandas as pd

from lab.config import COINS, MAJORS
from lab.tools import tradable

LONG_CAP, SHORT_CAP = 0.10, 0.05
START = pd.Timestamp("2020-09-28", tz="UTC")


class Panel:
    """Hourly and daily arrays of the wide universe (index = bar close = the moment known)."""

    def __init__(self, ctx, universe="all", free=False):
        w = ctx.widen()
        h = w.close("1h")
        self.cols = list(h.columns)
        self.ih = h.index
        self.C = h.to_numpy(float)
        dv = w.traded_dollars("1h")
        self.D = dv.to_numpy(float)
        ok = tradable(w)
        self._w = w
        if free:                                   # sweeps only: drop the other bar fields to save memory
            w._cache.pop(("bars", "1h", "0min"), None)
        keep = np.ones(len(self.cols), bool)
        if universe == "majors":
            keep = np.array([c in MAJORS for c in self.cols])
        elif universe == "outside":
            keep = np.array([c not in COINS for c in self.cols])
        self.ok_d_all = ok & keep
        self.okh = self.ok_d_all.reindex(self.ih, method="ffill").fillna(False).to_numpy(bool) & ~np.isnan(self.C)
        self.traded = np.nan_to_num(self.D) > 0
        # daily
        day = self.ih.hour == 0
        self.id = self.ih[day]
        self.Cd = self.C[day]
        self.tradedd = self.traded[day]
        self.okd = self.ok_d_all.reindex(self.id, method="ffill").fillna(False).to_numpy(bool) & ~np.isnan(self.Cd)
        dd = dv.resample("1D", label="right", closed="right").sum(min_count=1).reindex(self.id)
        self.Dd = dd.to_numpy(float)
        self.med30 = dd.rolling(30, min_periods=30).median().to_numpy(float)
        self._c = {}

    @property
    def F(self):
        """Funding per coin and day (sum of the day's settlements). Built on first use."""
        if "F" not in self._c:
            fd = self._w.funding().resample("1D", label="right", closed="right").sum(min_count=1).reindex(self.id)
            fd = fd[self.cols].copy()
            if "bnx_presplit" in fd.columns:           # no funding record before 2023
                fd["bnx_presplit"] = np.nan
            self._c["F"] = fd.to_numpy(float)
        return self._c["F"]

    def ret_h(self, hours):
        k = ("rh", hours)
        if k not in self._c:
            r = np.full_like(self.C, np.nan)
            r[hours:] = self.C[hours:] / self.C[:-hours] - 1.0
            self._c[k] = r
        return self._c[k]

    def ret_d(self, days):
        r = np.full_like(self.Cd, np.nan)
        r[days:] = self.Cd[days:] / self.Cd[:-days] - 1.0
        return r

    def on_hours(self, daily, lag_days=0):
        """A daily array carried to the hourly clock (value of the last day end, lag_days earlier)."""
        x = daily
        if lag_days:
            x = np.full_like(daily, np.nan)
            x[lag_days:] = daily[:-lag_days]
        pos = np.searchsorted(self.id.asi8, self.ih.asi8, side="right") - 1
        out = x[np.maximum(pos, 0)].copy()
        out[pos < 0] = np.nan
        return out

    def vol_h(self):
        """30-day volatility of daily returns, as of the day end BEFORE the last one (the shock is not in it)."""
        if "vol" not in self._c:
            r = pd.DataFrame(self.ret_d(1))
            v = r.rolling(30, min_periods=20).std().to_numpy(float)
            self._c["vol"] = self.on_hours(v, lag_days=1)
        return self._c["vol"]


def held(trig, n):
    """True while a trigger happened in the last n rows (this row included)."""
    cs = np.cumsum(trig, axis=0, dtype=np.int32)
    out = cs.copy()
    out[n:] -= cs[:-n]
    return out > 0


def book(level, side, cap, gross):
    """level (rows x coins, 0..1) -> signed target weights."""
    n = (level > 0).sum(axis=1)
    per = np.minimum(cap, gross / np.maximum(n, 1))
    return side * level * per[:, None]


def finish(X, index, cols, traded, warm_start=START):
    """Halted coins keep their last target; a target is sent when it changes and, while it is not zero, again at
    every 00:00 UTC (so the per-coin cap is restored once a day: a short that has risen is cut back); coins
    never used are dropped."""
    X = np.where(traded, X, np.nan)
    T = X.shape[0]
    idx = np.where(np.isnan(X), 0, np.arange(T, dtype=np.int32)[:, None])
    np.maximum.accumulate(idx, axis=0, out=idx)
    X = np.take_along_axis(X, idx, axis=0)
    X = np.nan_to_num(X)
    i0 = int(np.searchsorted(index.asi8, warm_start.as_unit(index.unit).value))
    X, index = X[i0:], index[i0:]
    used = np.flatnonzero((X != 0).any(axis=0))
    X = X[:, used]
    names = [cols[j] for j in used]
    change = np.ones(X.shape, bool)
    change[1:] = np.abs(X[1:] - X[:-1]) > 1e-12
    change[0] = X[0] != 0
    change |= (np.asarray(index.hour == 0)[:, None]) & (X != 0) & traded[i0:][:, used]
    rows = change.any(axis=1)
    W = np.where(change[rows], X[rows], np.nan)
    return pd.DataFrame(W, index=index[rows], columns=names)


# ------------------------------------------------------------------ 1. capitulation (hourly clock)
def crash_level(p, scope, steps, hold_h, window_h=24, vol_scaled=False, check_h=1):
    """Share of the ladder steps that are on (0..1), per coin and hour."""
    r = p.ret_h(window_h)
    ok = p.okh
    rows = (p.ih.hour % check_h) == 0
    n = max(1, int(round(hold_h / check_h)))
    level = np.zeros((int(rows.sum()), r.shape[1]), np.float32)
    if scope == "market":
        x = np.where(ok, r, np.nan)[rows]
        cnt = (~np.isnan(x)).sum(axis=1)
        m = np.where(cnt > 0, np.nansum(x, axis=1) / np.maximum(cnt, 1), np.nan)
        for t in steps:
            level += held((m < -t)[:, None], n)[:, :1] / len(steps)
    else:
        vol = p.vol_h() if vol_scaled else None
        for t in steps:
            trig = (r < (-t * vol if vol_scaled else -t)) & ok
            level += held(trig[rows], n) / len(steps)
    return np.where(ok[rows], level, 0.0).astype(np.float32), rows


def crash_targets(p, scope, steps, hold_h, window_h=24, vol_scaled=False, check_h=1, gross=1.0, cap=LONG_CAP):
    level, rows = crash_level(p, scope, steps, hold_h, window_h, vol_scaled, check_h)
    return book(level, 1.0, cap, gross), p.ih[rows], p.traded[rows]


# ------------------------------------------------------------------ 3. squeeze (hourly clock)
def squeeze_targets(p, up, vol_mult, side, hold_h, gross=1.0, cap=None):
    r = p.ret_h(24)
    if "d24" not in p._c:
        d = pd.DataFrame(np.nan_to_num(p.D)).rolling(24, min_periods=24).sum().to_numpy(float)
        p._c["d24"] = d
        p._c["med_prev"] = p.on_hours(p.med30, lag_days=1)
    trig = (r > up) & (p._c["d24"] > vol_mult * p._c["med_prev"]) & p.okh
    level = (held(trig, hold_h) & p.okh).astype(np.float32)
    cap = cap if cap is not None else (LONG_CAP if side > 0 else SHORT_CAP)
    return book(level, side, cap, gross), p.ih, p.traded


# ------------------------------------------------------------------ 2. funding extremes (daily clock)
def funding_mean(p, days):
    return pd.DataFrame(p.F).rolling(days, min_periods=days).mean().to_numpy(float)


def funding_trigger(p, kind, thr, look):
    """kind 'neg': funding per day below -thr; 'pos': above thr; thr None: the extreme tenth of tradable coins."""
    f = funding_mean(p, look)
    have = p.okd & ~np.isnan(f)
    if thr is None:
        x = np.where(have, f if kind == "neg" else -f, np.nan)
        rank = pd.DataFrame(np.round(x, 10)).rank(axis=1, pct=True, method="average").to_numpy(float)
        return (rank <= 0.10) & have
    return ((f < -thr) if kind == "neg" else (f > thr)) & have


def twin_trigger(p, fund_trig, kind, look):
    """The price twin: the same NUMBER of coins each day, picked by past return instead of funding."""
    f = funding_mean(p, look)
    r = p.ret_d(look)
    have = p.okd & ~np.isnan(f) & ~np.isnan(r)
    x = np.where(have, r if kind == "neg" else -r, np.nan)
    rank = pd.DataFrame(np.round(x, 10)).rank(axis=1, method="first").to_numpy(float)
    return (rank <= fund_trig.sum(axis=1)[:, None]) & have


def funding_targets(p, trig, side, hold_d, gross=1.0):
    level = (held(trig, hold_d) & p.okd).astype(np.float32)
    cap = LONG_CAP if side > 0 else SHORT_CAP
    return book(level, side, cap, gross), p.id, p.tradedd


# ------------------------------------------------------------------ 4. new arrivals and 5. leaving (daily clock)
def age_days(p):
    """Days since a coin FIRST became tradable (-1 before that, and for coins tradable since the archive began)."""
    okd = p.ok_d_all.reindex(p.id, method="ffill").fillna(False).to_numpy(bool)
    T = okd.shape[0]
    first = np.where(okd.any(axis=0), okd.argmax(axis=0), T)
    age = np.arange(T)[:, None] - first[None, :]
    early = first < int(np.searchsorted(p.id.asi8, pd.Timestamp("2020-04-01", tz="UTC").as_unit(p.id.unit).value))
    age[:, early] = -1
    return np.where(age >= 0, age, -1)


def two_sided(p, short_mask, form):
    """Short the masked coins; form 'short' = alone, 'btc' = long BTC against it, 'rest' = long the other coins."""
    lvl = (short_mask & p.okd).astype(np.float32)
    if form == "short":
        return book(lvl, -1.0, SHORT_CAP, 1.0), p.id, p.tradedd
    S = book(lvl, -1.0, SHORT_CAP, 0.5)
    g = -S.sum(axis=1)
    if form == "btc":
        L = np.zeros_like(S)
        j = p.cols.index("btc")
        L[:, j] = g
    else:
        rest = (p.okd & ~short_mask).astype(float)
        n = rest.sum(axis=1)
        L = rest * np.minimum(LONG_CAP, g / np.maximum(n, 1))[:, None]
    return S + L, p.id, p.tradedd


def new_targets(p, start, end, form):
    a = age_days(p)
    return two_sided(p, (a >= start) & (a < end), form)


def leaving_targets(p, rule, x, form):
    med = pd.DataFrame(p.med30)
    with np.errstate(all="ignore"):
        if rule == "low":                      # 30-day median dollars below x (the floor to leave is 50 million)
            m = p.med30 < x
        elif rule == "faded":                  # below x times its own 180-day high
            m = p.med30 < x * med.rolling(180, min_periods=30).max().to_numpy(float)
        elif rule == "drop":                   # below x times its value 30 days ago
            m = p.med30 < x * med.shift(30).to_numpy(float)
        else:
            raise ValueError(rule)
    return two_sided(p, m, form)
