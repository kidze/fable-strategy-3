"""Small, safe helpers for strategy files (all of them use only the past of each row)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .metrics import stats

ANN = np.sqrt(365.0)


def realized_vol(close: pd.DataFrame | pd.Series, days: int = 30, bars_per_day: float = 1.0):
    """Annualised volatility of log returns over the last `days` days (trailing)."""
    n = int(round(days * bars_per_day))
    return np.log(close).diff().rolling(n, min_periods=max(5, n // 2)).std() * np.sqrt(365.0 * bars_per_day)


def ewm_vol(close, halflife_days: float = 20, bars_per_day: float = 1.0):
    r = np.log(close).diff()
    return r.ewm(halflife=halflife_days * bars_per_day, min_periods=int(5 * bars_per_day)).std() * np.sqrt(365.0 * bars_per_day)


def expanding_rank(s: pd.Series, min_periods: int = 365) -> pd.Series:
    """Percentile (0..1) of each value among all values up to and including it."""
    return s.expanding(min_periods=min_periods).rank(pct=True)


def rolling_z(s, window: int, min_periods: int | None = None):
    m = s.rolling(window, min_periods=min_periods or window // 2).mean()
    sd = s.rolling(window, min_periods=min_periods or window // 2).std()
    return (s - m) / sd


def expanding_z(s, min_periods: int = 365):
    return (s - s.expanding(min_periods).mean()) / s.expanding(min_periods).std()


def hold_between(w: pd.DataFrame, every: str) -> pd.DataFrame:
    """Keep only the decisions that fall on a coarser clock (e.g. '1D', '4h'); NaN rows are dropped."""
    keep = w.index == w.index.floor(every)
    return w.loc[keep]


def smooth_weights(w: pd.DataFrame, band: float = 0.0) -> pd.DataFrame:
    """Trade only when the target moved more than `band` (in weight) away from the last traded target.

    The engine already skips orders under 0.5% of the account; this is for wider no-trade bands.
    """
    if band <= 0:
        return w
    out = w.to_numpy(dtype=float).copy()
    last = np.zeros(out.shape[1])
    for i in range(out.shape[0]):
        row = out[i]
        move = np.abs(row - last) > band
        move |= (row == 0.0) & (last != 0.0)
        move &= ~np.isnan(row)
        last = np.where(move, row, last)
        out[i] = last
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def wf_pick(curves: dict, metric: str = "sharpe", first_year: int = 2022, min_days: int = 365) -> dict:
    """Walk-forward pick: for each calendar year, take the variant that looked best BEFORE that year.

    curves: {variant name: daily equity Series (tz-aware index)} of ALL variants of a sweep.
    Returns the stitched daily-return series of the picks, the pick per year and its stats.
    """
    rets = pd.DataFrame({k: v.pct_change() for k, v in curves.items()}).dropna(how="all")
    rets.index = rets.index - pd.Timedelta(seconds=1)   # a day that ends at midnight belongs to the date it covered
    years = sorted({y for y in rets.index.year if y >= first_year})
    parts, picks = [], {}
    for y in years:
        past = rets[rets.index.year < y]
        if len(past) < min_days:
            continue
        if metric == "sharpe":
            score = past.mean() / past.std()
        elif metric == "calmar":
            eq = (1 + past.fillna(0)).cumprod()
            dd = (eq / eq.cummax() - 1).min().abs()
            score = (eq.iloc[-1] ** (365.0 / len(eq)) - 1) / dd
        else:
            raise ValueError(metric)
        best = score.idxmax()
        picks[y] = best
        parts.append(rets.loc[rets.index.year == y, best])
    if not parts:
        return {"picks": {}, "stats": {}, "returns": pd.Series(dtype=float)}
    r = pd.concat(parts).fillna(0.0)
    eq = (1 + r).cumprod()
    st = stats(eq)
    avg = rets[rets.index.year >= min(picks)].mean(axis=1).fillna(0.0)
    st_avg = stats((1 + avg).cumprod())
    return {"picks": picks, "returns": r,
            "stats": {k: st.get(k) for k in ("cagr", "mdd", "calmar", "sharpe", "by_year")},
            "average_of_all": {k: st_avg.get(k) for k in ("cagr", "mdd", "calmar", "sharpe")}}


def size_for_drop(result_fn, target: float = 0.25, lo: float = 0.05, hi: float = 20.0, tol: float = 0.002,
                  key: str = "mdd_intrabar") -> tuple[float, dict]:
    """Find the scale at which the worst drop equals `target`. result_fn(scale) -> stats dict."""
    st = result_fn(1.0)
    for _ in range(40):
        mid = np.sqrt(lo * hi)
        st = result_fn(mid)
        dd = abs(st.get(key) or st["mdd"])
        if st.get("bust") or dd > target:
            hi = mid
        else:
            lo = mid
        if hi / lo < 1 + tol:
            break
    return lo, result_fn(lo)


def tradable(ctx, enter: float = 100e6, stay: float = 50e6, days: int = 30) -> pd.DataFrame:
    """Which coins are liquid enough to trade, known at each day end (index = UTC midnight, columns = coins).

    A coin becomes tradable when the median of its daily traded dollars over the trailing `days` days
    reaches `enter`, and stays tradable until that median falls below `stay`. One lab-wide rule, fixed on
    2026-12-26 before round 2 (PROTOCOL, Additions): 100 / 50 million dollars a day, 30 days.

        ok = tradable(ctx).reindex(W.index, method="ffill").fillna(False)     # W = decisions x coins
        W = W.where(ok[W.columns], 0.0)

    It uses only days that are complete at the context's end, so it is the same in a cut context.
    Dollars are the perpetual's own (ctx.traded_dollars): for SOL the real perpetual's, not the spot-market
    volume that the lab's SOL panel carries before 2026-05 (PROTOCOL, Additions, 2026-12-26 07:04 UTC).
    Works the same on a widened context (tradable(ctx.widen()): every coin of the wide universe).
    """
    key = ("tradable", float(enter), float(stay), int(days))
    if key not in ctx._cache:
        dv = ctx.traded_dollars("1h")                                 # the perpetual's real dollars; index = hour close
        # min_count=1: a day without any traded hour (before a listing, after a delisting) is unknown, not zero,
        # so a new coin needs days days of its own history before the median exists
        d = dv.resample("1D", label="right", closed="right").sum(min_count=1)
        d = d[d.index <= ctx.end]
        med = d.rolling(days, min_periods=days).median().to_numpy()
        out = np.zeros(med.shape, dtype=bool)
        state = np.zeros(med.shape[1], dtype=bool)
        for i in range(med.shape[0]):
            m = med[i]
            state = np.where(np.isnan(m), False, np.where(state, m >= stay, m >= enter))
            out[i] = state
        ctx._cache[key] = pd.DataFrame(out, index=d.index, columns=d.columns)
    return ctx._cache[key].copy()
