"""Shared pieces of the trend_slow research (slow trend following, daily / weekly decisions).

Everything here uses only the past of each row. Signals are made on daily closes from
lab.longhist (BTC: Bitstamp from 2011; others: Binance spot from 2017), so even a 365-day
look-back is warm on 2020-10-01. Index = day close time (00:00 UTC).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.longhist import long_bars, long_grid
from lab.metrics import stats
from lab.score import evaluate, DEV_START

UNIVERSE = {"btc": ["btc"], "btceth": ["btc", "eth"], "maj7": list(MAJORS)}
LONG_START = pd.Timestamp("2012-06-01", tz="UTC")
MULTI_LONG_START = pd.Timestamp("2018-06-01", tz="UTC")
ERAS = {"e2012_16": ("2012-06-01", "2017-01-01"), "e2017_20": ("2017-01-01", "2021-01-01"),
        "e2021_25": ("2021-01-01", "2025-12-27")}

# speed blends used in sweeps (days)
BLENDS = {"fast": (10, 20, 30, 40), "mid": (50, 75, 100), "slow": (150, 200, 300),
          "midslow": (50, 100, 200), "wide": (20, 50, 100, 200), "all": (10, 20, 50, 100, 200, 300),
          "plain": (20, 50, 100)}


def closes(ctx: Ctx, coins) -> pd.DataFrame:
    return long_bars(ctx, list(coins))["close"][list(coins)]


def one_signal(c: pd.DataFrame, kind: str, n: int) -> pd.DataFrame:
    """+1 / -1 (long / short view) for one rule and one speed; NaN until warm."""
    if kind == "sma":                       # close against its n-day mean
        s = np.sign(c / c.rolling(n).mean() - 1.0)
    elif kind == "tsmom":                   # return over the last n days
        s = np.sign(c / c.shift(n) - 1.0)
    elif kind == "cross":                   # mean of n/4 days against mean of n days
        f = max(2, n // 4)
        s = np.sign(c.rolling(f).mean() / c.rolling(n).mean() - 1.0)
    elif kind == "ema":                     # exponential means, spans n/4 and n
        s = np.sign(c.ewm(span=max(2, n // 4), min_periods=max(2, n // 4)).mean()
                    / c.ewm(span=n, min_periods=n).mean() - 1.0)
    elif kind == "brk":                     # close breaks the n-day high (long) or low (short), held until the other
        hi = c.shift(1).rolling(n).max()
        lo = c.shift(1).rolling(n).min()
        raw = pd.DataFrame(np.where(c > hi, 1.0, np.where(c < lo, -1.0, np.nan)), index=c.index, columns=c.columns)
        s = raw.ffill()
        s = s.where(hi.notna())
    elif kind == "brkx":                    # enter on n-day high / low, leave on the n/2-day opposite extreme
        s = _channel(c, n, max(2, n // 2))
    else:
        raise ValueError(kind)
    return s.where(c.notna())


def _channel(c: pd.DataFrame, n: int, m: int) -> pd.DataFrame:
    hi_n, lo_n = c.shift(1).rolling(n).max(), c.shift(1).rolling(n).min()
    hi_m, lo_m = c.shift(1).rolling(m).max(), c.shift(1).rolling(m).min()
    out = np.full(c.shape, np.nan)
    cv, a, b, d, e = (x.to_numpy(float) for x in (c, hi_n, lo_n, hi_m, lo_m))
    for j in range(c.shape[1]):
        state = 0.0
        for i in range(c.shape[0]):
            if np.isnan(a[i, j]) or np.isnan(cv[i, j]):
                continue
            x = cv[i, j]
            if x > a[i, j]:
                state = 1.0
            elif x < b[i, j]:
                state = -1.0
            elif state > 0 and x < e[i, j]:
                state = 0.0
            elif state < 0 and x > d[i, j]:
                state = 0.0
            out[i, j] = state
    return pd.DataFrame(out, index=c.index, columns=c.columns)


def blend_signal(c: pd.DataFrame, kinds, speeds) -> pd.DataFrame:
    """Average of the signals of all (kind, speed) pairs, in [-1, 1]. Speeds not yet warm are left out."""
    parts = [one_signal(c, k, n).to_numpy(float) for k in kinds for n in speeds]
    stack = np.stack(parts)
    cnt = (~np.isnan(stack)).sum(axis=0)
    tot = np.nansum(stack, axis=0)
    need = max(1, len(parts) // 2)
    out = np.where(cnt >= need, tot / np.maximum(cnt, 1), np.nan)
    return pd.DataFrame(out, index=c.index, columns=c.columns)


def apply_band(w: pd.DataFrame, band: float) -> pd.DataFrame:
    """No-trade band: emit a target only when it moved more than `band` x (its size) away from the last
    one sent, or changed sign / went to zero; otherwise NaN = leave the position alone (it drifts)."""
    if band <= 0:
        return w
    v = w.to_numpy(float)
    out = np.full(v.shape, np.nan)
    for j in range(v.shape[1]):
        last = 0.0
        for i in range(v.shape[0]):
            x = v[i, j]
            if np.isnan(x):
                continue
            ref = max(abs(x), abs(last))
            if ref == 0.0:
                if i == 0:
                    out[i, j] = 0.0
                continue
            if abs(x - last) > band * ref or (x == 0.0) != (last == 0.0) or x * last < 0:
                out[i, j] = x
                last = x
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def size_signal(c: pd.DataFrame, sig: pd.DataFrame, *, vol_target: float | None, vol_days: int,
                cap: float, per_coin_count: str = "listed") -> pd.DataFrame:
    """Signal -> weights: equal share per coin, optionally scaled by target vol / realised vol."""
    if per_coin_count == "listed":
        n = sig.notna().sum(axis=1).clip(lower=1)
    else:
        n = pd.Series(float(c.shape[1]), index=c.index)
    if vol_target:
        vol = np.log(c).diff().rolling(vol_days, min_periods=max(10, vol_days // 2)).std() * np.sqrt(365.0)
        lev = (vol_target / vol).clip(upper=cap)
    else:
        lev = pd.DataFrame(1.0, index=c.index, columns=c.columns)
    return (sig * lev).div(n, axis=0).fillna(0.0)


def build(ctx: Ctx, *, coins, kinds=("sma",), speeds=(100,), mode="lf", spot=True, vol_target=None,
          vol_days=30, cap=2.0, band=0.0, short_frac=1.0, weekday=None, start=None,
          count="listed") -> pd.DataFrame:
    """mode: lf (long / flat), ls (long / short), so (short only), hold (always long)."""
    c = closes(ctx, coins)
    sig = blend_signal(c, kinds, speeds) if mode != "hold" else c.notna().astype(float).where(c.notna())
    if mode == "lf":
        sig = sig.clip(lower=0.0)
    elif mode == "so":
        sig = sig.clip(upper=0.0)
    elif mode == "ls":
        sig = sig.where(sig >= 0, sig * short_frac)
    w = size_signal(c, sig, vol_target=vol_target, vol_days=vol_days, cap=cap, per_coin_count=count)
    if start is not None:
        w = w.loc[w.index >= start]
    if weekday is not None:
        w = w.loc[w.index.dayofweek == weekday]
    w = apply_band(w, band)
    if spot:
        w.columns = [f"{x}:spot" for x in w.columns]
    return w


# ---------------------------------------------------------------- running and measuring
def run_long(ctx: Ctx, W: pd.DataFrame, coins=None, start=LONG_START, **kw):
    coins = coins or [str(x).split(":")[0] for x in W.columns]
    grid = long_grid(ctx, coins)
    return evaluate(W, ctx, grid=grid, start=start, stress=False, **kw)["_result"]


def run_perp(ctx: Ctx, W: pd.DataFrame, **kw):
    return evaluate(W, ctx, start=DEV_START, stress=False, **kw)["_result"]


def measures(res, eras: bool = False) -> dict:
    s = res.stats
    out = {k: s.get(k) for k in ("cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "orders_per_week",
                                 "avg_gross", "avg_net", "pnl_price_x", "pnl_funding_x", "pnl_cost_x",
                                 "turnover_per_year")}
    eq = res.equity
    mid = eq.index[len(eq) // 2]
    a, b = stats(eq.loc[:mid]), stats(eq.loc[mid:])
    out["h1_calmar"], out["h2_calmar"] = a["calmar"], b["calmar"]
    out["h1_sharpe"], out["h2_sharpe"] = a["sharpe"], b["sharpe"]
    for y, v in s.get("by_year", {}).items():
        out[f"y{y}"] = v
    if eras:
        for name, (lo, hi) in ERAS.items():
            seg = eq.loc[(eq.index >= pd.Timestamp(lo, tz="UTC")) & (eq.index < pd.Timestamp(hi, tz="UTC"))]
            if len(seg) > 100:
                st = stats(seg)
                out[f"{name}_sharpe"], out[f"{name}_calmar"], out[f"{name}_cagr"] = st["sharpe"], st["calmar"], st["cagr"]
    return out
