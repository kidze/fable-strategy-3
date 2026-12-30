"""Shared parts of the wide_trend entries. Every value at a row uses that day's close and earlier only.

Universe: lab.tools.tradable on the wide store, read at the decision time (day end, 00:00 UTC).
A coin with a price but no traded dollars in the hour before the decision (an exchange halt) is left alone.
Position of a coin = signal x (coin_risk / its volatility) x its share of the book, capped per coin.
"""
import numpy as np
import pandas as pd

from lab.tools import tradable

VOL_FLOOR = 0.2


def universe(ctx):
    """close, tradable-today, traded-in-the-last-hour (all index = day close, columns = every wide coin)."""
    w = ctx.widen()
    c = w.close("1d")
    ok = tradable(w).reindex(c.index, method="ffill").fillna(False).astype(bool) & c.notna()
    alive = w.traded_dollars("1h").reindex(c.index) > 0
    return c, ok, alive


def coin_vol(c, days):
    days = int(days)
    return np.log(c).diff().rolling(days, min_periods=max(5, days * 2 // 3)).std() * np.sqrt(365.0)


def equal_shares(ok):
    n = ok.sum(axis=1).clip(lower=1)
    return ok.astype(float).div(n, axis=0)


def core_shares(ok, core, budget):
    """BTC and ETH share `budget` of the risk while other coins are tradable; the others split the rest."""
    okv = ok.to_numpy(bool)
    cols = list(ok.columns)
    j = [cols.index(k) for k in core]
    is_core = np.zeros(len(cols), dtype=bool)
    is_core[j] = True
    ncore = (okv & is_core[None, :]).sum(axis=1)
    nrest = okv.sum(axis=1) - ncore
    rest_budget = np.where(ncore > 0, 1.0 - budget, 1.0)
    s = np.where(okv, (rest_budget / np.maximum(nrest, 1))[:, None], 0.0)
    for k in j:
        s[:, k] = np.where(okv[:, k], np.where(nrest > 0, budget / 2.0, 0.5), 0.0)
    return pd.DataFrame(s, index=ok.index, columns=ok.columns)


def positions(sig, vol, shares, ok, coin_risk, caps):
    base = (coin_risk / vol.clip(lower=VOL_FLOOR)).where(vol > 0)
    w = (sig * base * shares).fillna(0.0).to_numpy(float)
    w = np.clip(w, -caps, caps)
    return pd.DataFrame(np.where(ok.to_numpy(bool), w, 0.0), index=ok.index, columns=ok.columns)


def book_vol(c, w, target, days, caps, max_up=2.0):
    """Scale the book so that the volatility its CURRENT positions would have had over the last `days` days
    equals `target` (past returns only); never more than `max_up` times, and the coin cap still holds."""
    days = int(days)
    r = np.nan_to_num((c / c.shift(1) - 1.0).to_numpy(float))
    x = w.to_numpy(float)
    k = np.ones(len(x))
    for t in range(days, len(x)):
        p = r[t - days + 1:t + 1] @ x[t]
        s = p.std() * np.sqrt(365.0)
        k[t] = min(max_up, target / s) if s > 1e-9 else 1.0
    return pd.DataFrame(np.clip(x * k[:, None], -caps, caps), index=w.index, columns=w.columns)


def finish(w, c, alive, warm=90):
    """Leave halted coins alone, keep only the columns ever used."""
    w = w.where(alive | c.isna())
    w = w.iloc[warm:]
    used = [k for k in w.columns if bool((w[k].fillna(0.0) != 0.0).any())]
    return w[used]
