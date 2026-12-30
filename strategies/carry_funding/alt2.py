"""Cash-and-carry on BTC and ETH: long spot, short the same coin's perpetual, collect funding.

Once a day at 01:00 UTC, per coin: hold the pair once the funding of the last `days` days, annualised,
is above `enter`; drop it once it is below `exit`. Each coin's pair is notional/2 of the account a leg.
The legs are re-sized only when the state changes or the coin has moved `band` since the last order.

Cash: spot needs notional (66%) in cash; the other 34% is the margin of the short leg (leverage
notional / 34% = 1.9 times). Nothing else is spare, and it CANNOT be levered up further.
"""
import numpy as np
import pandas as pd

COINS = ["btc", "eth"]
PARAMS = {"days": 7, "enter": 0.05, "exit": 0.0, "notional": 0.66, "band": 0.20}
NEIGHBOURS = {"days": [3, 14], "enter": [0.0, 0.10], "exit": [-0.05, 0.05], "band": [0.10, 0.35]}
META = {"family": "carry_funding", "name": "alt2",
        "desc": "cash-and-carry BTC+ETH (long spot, short perp) while weekly funding pays, 66% notional",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    c = ctx.close("1d", offset="1h")[COINS]
    f = ctx.funding()[COINS].copy()
    f.index = f.index - pd.Timedelta("1h")
    day = f.resample("1D", label="right", closed="right").sum(min_count=1)
    day.index = day.index + pd.Timedelta("1h")
    day = day.reindex(c.index)
    day = day.fillna(0.0).where(day.notna().cummax())      # a rate of exactly 0 shows as NaN
    x = day.rolling(p["days"], min_periods=p["days"]).mean() * 365.0

    state = pd.DataFrame(np.nan, index=x.index, columns=COINS)
    state = state.mask(x > p["enter"], 1.0).mask(x < p["exit"], 0.0)
    state = state.ffill().fillna(0.0).where(x.notna(), 0.0)
    w = (state * p["notional"] / len(COINS)).iloc[31:]

    # send a target only when it changes or the coin moved more than `band` since the last order
    px = c.reindex(w.index).to_numpy(float)
    a = w.to_numpy(float)
    out = np.full(a.shape, np.nan)
    last_w, last_p = np.zeros(a.shape[1]), np.full(a.shape[1], np.nan)
    for i in range(len(a)):
        moved = (np.abs(px[i] / last_p - 1.0) > p["band"]) | (np.isnan(last_p) & np.isfinite(px[i]))
        send = (np.abs(a[i] - last_w) > 1e-12) | (moved & (last_w != 0))
        out[i, send] = a[i, send]
        last_w[send], last_p[send] = a[i, send], px[i, send]
    perp = pd.DataFrame(-out, index=w.index, columns=COINS)
    spot = pd.DataFrame(out, index=w.index, columns=[f"{k}:spot" for k in COINS])
    return pd.concat([spot, perp], axis=1)
