"""Shared helpers for the events family (research scope only, everything through Ctx)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx, to_ns

H1 = 3600 * 10**9
DISC = (pd.Timestamp("2020-10-01", tz="UTC"), pd.Timestamp("2023-01-01", tz="UTC"))
CONF = (pd.Timestamp("2023-01-01", tz="UTC"), pd.Timestamp("2025-12-26", tz="UTC"))


class Px:
    def __init__(self, ctx: Ctx):
        g = ctx.grid()
        self.ts = np.asarray(g["ts"])
        o = pd.DataFrame(np.asarray(g["open"], float), columns=ctx.coins)[MAJORS].ffill()
        lr = np.log(o.to_numpy())
        self.lp = {c: lr[:, i] for i, c in enumerate(MAJORS)}
        # equal-weight basket of the seven majors: log price of the mean of 5-minute simple returns
        r = o.pct_change().fillna(0.0).mean(axis=1).to_numpy()
        self.lp["basket"] = np.cumsum(np.log1p(r))

    def at(self, t_ns: np.ndarray, coin: str) -> np.ndarray:
        """log price at the OPEN of the 5-minute bar starting at t (NaN outside the data)."""
        i = np.searchsorted(self.ts, t_ns)
        ok = (i < len(self.ts))
        out = np.full(len(t_ns), np.nan)
        ii = np.where(ok, i, 0)
        ok = ok & (self.ts[ii] == t_ns)
        out[ok] = self.lp[coin][ii[ok]]
        return out


def calendars(ctx: Ctx) -> dict:
    """{name: DatetimeIndex of event moments} inside the research years."""
    out = {}
    f = ctx.ext("macro", "fomc_events")
    f = f[f["scheduled"] == 1]
    out["fomc"] = pd.DatetimeIndex(f["ts"]).sort_values()
    out["cpi"] = pd.DatetimeIndex(ctx.ext("macro", "cpi_releases")["ts"]).sort_values()
    out["nfp"] = pd.DatetimeIndex(ctx.ext("macro", "nfp_releases")["ts"]).sort_values()
    days = pd.date_range("2020-01-01", "2025-12-31", freq="D", tz="UTC")
    fri = days[days.dayofweek == 4]
    last = pd.Series(fri, index=fri).groupby([fri.year, fri.month]).max()
    exp = pd.DatetimeIndex(last.values).tz_localize("UTC") if pd.DatetimeIndex(last.values).tz is None else pd.DatetimeIndex(last.values)
    exp = exp + pd.Timedelta(hours=8)
    out["expm"] = exp
    out["expq"] = exp[exp.month.isin([3, 6, 9, 12])]
    out["expm_only"] = exp[~exp.month.isin([3, 6, 9, 12])]
    wk = fri + pd.Timedelta(hours=8)
    out["expw_other"] = wk[~wk.isin(exp)]
    lo, hi = DISC[0], ctx.end
    return {k: v[(v >= lo) & (v < hi)] for k, v in out.items()}


def period_mask(t: pd.DatetimeIndex, per) -> np.ndarray:
    return np.asarray((t >= per[0]) & (t < per[1]))


def tstat(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return np.nan
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def baseline(px: Px, coin: str, ev: pd.DatetimeIndex, a_h: float, b_h: float, per) -> np.ndarray:
    """For each event: the mean return of the same clock window over ALL days of the period."""
    days = pd.date_range(per[0], per[1] - pd.Timedelta(days=1), freq="D")
    d0 = to_ns(days)
    cache = {}
    out = np.full(len(ev), np.nan)
    tod = to_ns(ev) % (24 * H1)
    for k, t in enumerate(tod):
        if t not in cache:
            s = d0 + t
            r = px.at(s + int(b_h * H1), coin) - px.at(s + int(a_h * H1), coin)
            cache[t] = float(np.nanmean(r))
        out[k] = cache[t]
    return out
