"""Performance numbers from an equity curve. Order of importance for this lab (owner's ranking):
growth per year (CAGR, compounded as if traded live) > Calmar > worst drop > orders > the rest."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

YEAR_DAYS = 365.25


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def drawdown(eq: pd.Series) -> pd.Series:
    return eq / eq.cummax() - 1.0


def daily_returns(eq: pd.Series) -> pd.Series:
    d = eq.resample("1D", label="right", closed="right").last().dropna()
    return d.pct_change().dropna()


def stats(eq: pd.Series, eq_low: pd.Series | None = None) -> dict:
    """eq: equity marked at bar closes (tz-aware index)."""
    eq = eq.dropna()
    out: dict = {}
    if len(eq) < 3:
        return {"years": 0.0, "cagr": float("nan"), "mdd": float("nan"), "calmar": float("nan")}
    t0, t1 = eq.index[0], eq.index[-1]
    years = (t1 - t0).total_seconds() / 86400.0 / YEAR_DAYS
    e0, e1 = float(eq.iloc[0]), float(eq.iloc[-1])
    total = e1 / e0 - 1.0 if e0 > 0 else float("nan")
    if e0 > 0 and e1 > 0 and years > 0:
        x = math.log(e1 / e0) / years
        cagr = math.exp(x) - 1.0 if x < 50 else float("inf")
    else:
        cagr = -1.0
    dd = drawdown(eq)
    mdd = float(dd.min())
    out.update({"start": str(t0), "end": str(t1), "years": float(years), "total_return": float(total),
                "cagr": float(cagr), "mdd": mdd,
                "calmar": float(cagr / abs(mdd)) if mdd < 0 else float("nan")})
    if eq_low is not None:
        lo = eq_low.reindex(eq.index)
        out["mdd_intrabar"] = float((lo / eq.cummax() - 1.0).min())
    # time under water
    peak_t = eq.index[np.maximum.accumulate(np.where(dd.to_numpy() >= 0, np.arange(len(eq)), 0))]
    out["longest_underwater_days"] = float(((eq.index - peak_t).total_seconds() / 86400.0).max())
    trough = dd.idxmin()
    out["mdd_trough"] = str(trough)
    out["mdd_peak"] = str(eq.loc[:trough].idxmax())

    r = daily_returns(eq)
    if len(r) > 5 and r.std() > 0:
        mu, sd = float(r.mean()), float(r.std())
        down = float(np.sqrt((np.minimum(r, 0.0) ** 2).mean()))
        sr_d = mu / sd
        out["sharpe"] = sr_d * math.sqrt(365.0)
        out["sortino"] = (mu / down) * math.sqrt(365.0) if down > 0 else float("nan")
        out["vol"] = sd * math.sqrt(365.0)
        skew = float(r.skew())
        kurt = float(r.kurt()) + 3.0
        den = 1.0 - skew * sr_d + (kurt - 1.0) / 4.0 * sr_d * sr_d
        out["psr0"] = _norm_cdf(sr_d * math.sqrt(len(r) - 1) / math.sqrt(den)) if den > 0 else float("nan")
        out["skew"] = skew
        out["worst_day"] = float(r.min())
        out["best_day"] = float(r.max())
        gains, losses = float(r[r > 0].sum()), float(-r[r < 0].sum())
        out["profit_factor_daily"] = gains / losses if losses > 0 else float("nan")
        out["up_days"] = float((r > 0).mean())
    else:
        out.update({"sharpe": 0.0, "sortino": 0.0, "vol": 0.0, "psr0": float("nan")})
    d = eq.resample("1D", label="right", closed="right").last().dropna()
    d.index = d.index - pd.Timedelta(seconds=1)        # a day that ends at midnight belongs to the date it covered
    mth = d.resample("ME").last().pct_change().dropna()
    if len(mth):
        out["worst_month"] = float(mth.min())
        out["best_month"] = float(mth.max())
        out["up_months"] = float((mth > 0).mean())
    yr_end = d.groupby(d.index.year).last()
    yr_start = d.groupby(d.index.year).first()
    prev = yr_end.shift(1).fillna(yr_start)
    out["by_year"] = {int(y): (float(yr_end[y] / prev[y] - 1.0) if prev[y] > 0 else -1.0) for y in yr_end.index}
    return out


def scorecard(st: dict) -> str:
    """One compact line for logs."""
    def pct(x):
        return "   n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{100 * x:+6.1f}%"
    yrs = " ".join(f"{str(y)[2:]}:{100 * v:+.0f}" for y, v in st.get("by_year", {}).items())
    return (f"CAGR {pct(st.get('cagr'))}  DD {pct(st.get('mdd'))} (in-bar {pct(st.get('mdd_intrabar'))})  "
            f"Calmar {st.get('calmar', float('nan')):5.2f}  Sharpe {st.get('sharpe', 0):5.2f}  "
            f"Sortino {st.get('sortino', 0):5.2f}  ord/wk {st.get('orders_per_week', 0):6.1f}  "
            f"gross {st.get('avg_gross', 0):4.2f}  in-mkt {100 * st.get('time_in_market', 0):3.0f}%  "
            f"fund {pct(st.get('pnl_funding_x'))} cost {pct(st.get('pnl_cost_x'))}  | {yrs}")


def bootstrap_dd(daily_ret: pd.Series, n_paths: int = 2000, block: int = 20, horizon_days: int | None = None,
                 seed: int = 7) -> dict:
    """Stationary block bootstrap of daily returns: distribution of the worst drop and of growth per year."""
    r = daily_ret.dropna().to_numpy()
    n = len(r)
    h = horizon_days or n
    rng = np.random.default_rng(seed)
    mdds, cagrs = np.empty(n_paths), np.empty(n_paths)
    p = 1.0 / block
    for k in range(n_paths):
        idx = np.empty(h, dtype=np.int64)
        i = rng.integers(n)
        for t in range(h):
            idx[t] = i
            i = rng.integers(n) if rng.random() < p else (i + 1) % n
        eq = np.cumprod(1.0 + r[idx])
        mdds[k] = (eq / np.maximum.accumulate(eq) - 1.0).min()
        cagrs[k] = eq[-1] ** (365.0 / h) - 1.0
    q = lambda a, x: float(np.quantile(a, x))
    return {"mdd_median": q(mdds, 0.5), "mdd_p05": q(mdds, 0.05), "mdd_p01": q(mdds, 0.01),
            "cagr_p05": q(cagrs, 0.05), "cagr_median": q(cagrs, 0.5), "cagr_p95": q(cagrs, 0.95),
            "p_dd_worse_35": float((mdds < -0.35).mean()), "p_loss": float((cagrs < 0).mean())}
