"""Twin of strategies/volatility/final.py on the wide universe (a measurement; never a finalist)."""
import numpy as np
import pandas as pd

from strategies.volatility.final import COIN_STEPS, MARKET_STEPS, NEIGHBOURS, PARAMS
from strategies.wide_transfer._common import at_times, n_tradable, no_orders_in_halts, universe as uni

META = {"family": "wide_transfer", "name": "volatility",
        "desc": "volatility/final, same settings, on every liquid coin: market = their average, coin slot 1/N",
        "params": {**PARAMS, "market_steps": MARKET_STEPS, "coin_steps": COIN_STEPS}}


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    window_h, hold_h, check_h, depth = p["window_h"], p["hold_h"], p["check_h"], p["depth"]
    w, coins, ok_days = uni(ctx, universe)
    c = w.close("1h")[coins]
    ret = c.pct_change(window_h, fill_method=None)
    check = ret.index.hour % check_h == 0
    ret = ret[check]
    ok = at_times(ok_days, ret.index)
    live = c[check].notna()
    hold = f"{hold_h}h"

    def on(trig):
        return (trig.astype(float).rolling(hold, min_periods=1).max() > 0).astype(float)

    if universe == "majors":
        market, members, slot = ret.mean(axis=1), live.astype(float), None
    else:
        market, members = ret.where(ok).mean(axis=1), (live & ok).astype(float)
        slot = n_tradable(ok)
    m_level = sum(on(market < -t * depth) for t in MARKET_STEPS) / len(MARKET_STEPS)
    share = members.div(members.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    w_market = share.mul(m_level, axis=0)
    w_coin = sum(on(ret < -t * depth) for t in COIN_STEPS) / len(COIN_STEPS)
    w_coin = w_coin / len(coins) if slot is None else w_coin.div(slot, axis=0)
    x = (0.5 * w_market + 0.5 * w_coin).where(live, 0.0)
    x = x.where(ok, 0.0)
    x = x.mask(x.eq(x.shift(1)))
    x = x.loc[x.index >= pd.Timestamp("2020-09-28", tz="UTC")]
    x = no_orders_in_halts(w, x)
    return x.rename(columns={"btc": "btc:spot"})
