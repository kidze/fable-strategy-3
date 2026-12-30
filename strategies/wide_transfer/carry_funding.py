"""Twin of strategies/carry_funding/final.py on the wide universe (a measurement; never a finalist)."""
import numpy as np
import pandas as pd

from strategies.carry_funding.final import MIN_COINS, NEIGHBOURS, PARAMS, _rank_book
from strategies.wide_transfer._common import (at_times, funding_of, no_orders_in_halts, universe as uni)

META = {"family": "wide_transfer", "name": "carry_funding",
        "desc": "carry_funding/final, same settings, ranking every liquid coin (dollar neutral)",
        "params": PARAMS}


def _trailing(funding, idx, hour, days):
    off = pd.Timedelta(hours=hour)
    f = funding.copy()
    f.index = f.index - off
    day = f.resample("1D", label="right", closed="right").sum(min_count=1)
    day.index = day.index + off
    day = day.reindex(idx)
    day = day.fillna(0.0).where(day.notna().cummax())
    return day.rolling(days, min_periods=days).mean() * 365.0


def make_weights(ctx, universe="all", cap=None, **overrides):
    p = {**PARAMS, **overrides}
    w, coins, ok_days = uni(ctx, universe, uses_funding=True)
    c = w.close("1d", offset=f"{p['hour']}h")[coins]
    vol = np.log(c).diff().rolling(p["vol_days"], min_periods=max(10, 2 * p["vol_days"] // 3)).std() * np.sqrt(365.0)
    ok = at_times(ok_days, c.index)
    funding = funding_of(w, coins)
    book = 0.0
    if p["mix"] > 0:
        f = sum(_rank_book(_trailing(funding, c.index, p["hour"], k), vol, ok) for k in p["fund_days"])
        book = book + p["mix"] * f / len(p["fund_days"])
    if p["mix"] < 1:
        m = sum(_rank_book(-(c / c.shift(k) - 1.0), vol, ok) for k in p["mom_days"])
        book = book + (1.0 - p["mix"]) * m / len(p["mom_days"])
    market_vol = vol.mean(axis=1) if universe == "majors" else vol.where(ok).mean(axis=1)
    size = (p["vol_ref"] / market_vol).clip(upper=1.5).fillna(0.0)
    x = book.mul(size, axis=0)
    if p["smooth"] > 1:
        x = x.rolling(p["smooth"], min_periods=1).mean()
    x = x.where(ok, 0.0).where(ok.sum(axis=1) >= MIN_COINS, 0.0, axis=0)
    x = x.iloc[90:]
    if cap is not None:                          # the one pre-declared capped reading; not the entry
        x = x.clip(-cap, cap)
    return no_orders_in_halts(w, x)
