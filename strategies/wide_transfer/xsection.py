"""Twin of strategies/xsection/final.py on the wide universe (a measurement; never a finalist)."""
import numpy as np
import pandas as pd

from strategies.wide_transfer._common import (at_times, funding_of, no_orders_in_halts, universe as uni)
from strategies.xsection.final import BPD, MIN_COINS, NEIGHBOURS, PARAMS, demean_rank

META = {"family": "wide_transfer", "name": "xsection",
        "desc": "xsection/final, same settings, ranking every liquid coin (market neutral)",
        "params": PARAMS}


def make_weights(ctx, universe="all", cap=None, **overrides):
    p = {**PARAMS, **overrides}
    w, coins, ok_days = uni(ctx, universe, uses_funding=True)
    cols = coins if "btc" in coins else ["btc"] + coins        # BTC is the market factor even where not traded
    c = w.close("4h")[cols]
    ok = at_times(ok_days, c.index).reindex(columns=cols, fill_value=False)

    f = funding_of(w, cols).fillna(0.0)
    f4 = f.groupby(f.index.ceil("4h")).sum().reindex(c.index).fillna(0.0).where(c.notna())
    carry = 0
    for n in p["carry_days"]:
        carry = carry + demean_rank((-f4.rolling(n * BPD, min_periods=n * BPD).sum()).where(c.notna() & ok))
    carry = carry / len(p["carry_days"])
    del f, f4

    lc = np.log(c)
    r1 = np.log(w.close("1d")[cols]).diff()
    res = 0
    for bw in p["beta_days"]:
        beta = r1.rolling(bw, min_periods=bw // 2).cov(r1["btc"]).div(
            r1["btc"].rolling(bw, min_periods=bw // 2).var(), axis=0).reindex(c.index, method="ffill")
        for L in p["resid_looks"]:
            ri = lc - lc.shift(L * BPD)
            res = res + demean_rank((ri - beta.mul(ri["btc"], axis=0)).where(ri.notna() & ok))
    res = res / (len(p["beta_days"]) * len(p["resid_looks"]))

    share = p["carry_share"]
    x = share * carry + (1.0 - share) * res
    x = x.rolling(p["tranches"], min_periods=1).mean()
    x = x.where(ok, 0.0)
    x[ok.sum(axis=1) < MIN_COINS] = 0.0
    x = x[coins].iloc[200:]
    if cap is not None:                          # the one pre-declared capped reading; not the entry
        x = x.clip(-cap, cap)
    return no_orders_in_halts(w, x)
