"""Macro risk-on signals, each as known at the decision time (ctx.ext_on = publication time).

signal(ctx, name, n, index) -> 1.0 = risk on, 0.0 = risk off (1.0 where the input does not exist yet).
`n` = the one setting (a look-back in calendar days). Changes and means are taken on the as-of series
of calendar days, so a value counts only from the day it had been published.
"""
import numpy as np
import pandas as pd

GRID0 = pd.Timestamp("2009-01-01", tz="UTC")


def _days(ctx):
    return pd.date_range(GRID0, ctx.end.floor("1D"), freq="1D")


def _v(ctx, series, col=None, max_age=None):
    return ctx.ext_on("macro", series, _days(ctx), col=col, max_age=max_age)


def _chg(s, n):
    return s - s.shift(n)


def _netliq(ctx):
    w = _v(ctx, "walcl", "value")
    t = _v(ctx, "wtregen", "value")
    r = _v(ctx, "rrpontsyd", "value", max_age="10D").fillna(0.0) * 1000.0     # billions -> millions
    return w - t - r


def _yoy(ctx, series):
    return _v(ctx, series, "value") / _v(ctx, series, "yago_value") - 1.0


# name -> (function(ctx, n) -> (series to test, series used to decide "is it known"), what "on" means)
def _raw(ctx, name, n):
    if name == "no_hike":            # policy rate not raised over n days
        d = _chg(_v(ctx, "dff"), n); return d < 0.125, d
    if name == "rate_cut":           # policy rate lower than n days ago (easing cycle)
        d = _chg(_v(ctx, "dff"), n); return d < -0.125, d
    if name == "cuts_priced_1y":     # 1-year yield under the funds rate
        s = _v(ctx, "policy_path_proxy", "y1_minus_ff"); return s < 0, s
    if name == "cuts_priced_2y":
        s = _v(ctx, "policy_path_proxy", "y2_minus_ff"); return s < 0, s
    if name == "y2_falling":         # 2-year yield lower than n days ago (expected path easing)
        d = _chg(_v(ctx, "dgs2"), n); return d < 0, d
    if name == "y2_below_mean":
        s = _v(ctx, "dgs2"); m = s.rolling(n).mean(); return s <= m, m
    if name == "path_easing":        # (2y - funds) lower than n days ago
        d = _chg(_v(ctx, "policy_path_proxy", "y2_minus_ff"), n); return d < 0, d
    if name == "zq_easing":          # fed funds futures implied rate lower than n days ago
        d = _chg(_v(ctx, "zq_front", "implied_rate"), n); return d < 0.02, d
    if name == "curve_10y3m_pos":
        s = _v(ctx, "t10y3m"); return s > 0, s
    if name == "curve_10y2y_pos":
        s = _v(ctx, "t10y2y"); return s > 0, s
    if name == "curve_steepening":
        d = _chg(_v(ctx, "t10y2y"), n); return d > 0, d
    if name == "real_falling":
        d = _chg(_v(ctx, "dfii10"), n); return d < 0, d
    if name == "real_negative":
        s = _v(ctx, "dfii10"); return s < 0, s
    if name == "breakeven_rising":
        d = _chg(_v(ctx, "t10yie"), n); return d > 0, d
    if name == "y10_falling":
        d = _chg(_v(ctx, "dgs10"), n); return d < 0, d
    if name == "netliq_up":
        d = _chg(_netliq(ctx), n); return d > 0, d
    if name == "walcl_up":           # balance sheet growing (QE / not QT)
        d = _chg(_v(ctx, "walcl", "value"), n); return d > 0, d
    if name == "reserves_up":
        d = _chg(_v(ctx, "wresbal", "value"), n); return d > 0, d
    if name == "m2_growth_up":       # M2 year-on-year growth higher than n days ago
        d = _chg(_yoy(ctx, "m2sl"), n); return d > 0, d
    if name == "m2_yoy_high":        # M2 growing faster than 5% a year
        s = _yoy(ctx, "m2sl"); return s > 0.05, s
    if name == "dollar_weak":        # broad dollar under its n-day mean
        s = _v(ctx, "dtwexbgs", "value"); m = s.rolling(n).mean(); return s < m, m
    if name == "euro_strong":
        s = _v(ctx, "dexuseu"); m = s.rolling(n).mean(); return s > m, m
    if name == "vix_low":            # VIX under 20
        s = _v(ctx, "vixcls").rolling(5, min_periods=1).mean(); return s < 20, s
    if name == "vix_below_mean":
        s = _v(ctx, "vixcls"); m = s.rolling(n).mean(); return s.rolling(5).mean() < m, m
    if name == "nfci_loose":         # financial conditions looser than average
        s = _v(ctx, "nfci", "value"); return s < -0.4, s
    if name == "nfci_easing":
        d = _chg(_v(ctx, "nfci", "value"), n); return d < 0, d
    if name == "stocks_up":          # Nasdaq above its n-day mean
        s = _v(ctx, "nasdaqcom"); m = s.rolling(n).mean(); return s > m, m
    if name == "stocks_mom":
        s = _v(ctx, "nasdaqcom"); d = s / s.shift(n) - 1; return d > 0, d
    if name == "cpi_falling":        # inflation (year on year) lower than n days ago
        d = _chg(_yoy(ctx, "cpiaucsl"), n); return d < 0, d
    if name == "claims_falling":
        s = _v(ctx, "icsa", "value").rolling(28, min_periods=7).mean(); d = _chg(s, n); return d < 0, d
    raise KeyError(name)


NO_SETTING = ("cuts_priced_1y", "cuts_priced_2y", "curve_10y3m_pos", "curve_10y2y_pos", "real_negative",
              "m2_yoy_high", "vix_low", "nfci_loose")


def signal(ctx, name, n, index):
    on, known = _raw(ctx, name, n)
    g = on.astype(float).where(known.notna(), 1.0)
    day = pd.DatetimeIndex(index).floor("1D")
    out = g.reindex(day)
    out.index = pd.DatetimeIndex(index)
    return out.fillna(1.0)
