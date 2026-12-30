"""Twin of strategies/macro_fed/final.py on the wide universe (a measurement; never a finalist)."""
import numpy as np
import pandas as pd

from strategies.macro_fed.final import FIRST, NEIGHBOURS, PARAMS, dial
from strategies.wide_transfer._common import at_times, daily_closes, n_tradable, no_orders_in_halts, universe as uni

META = {"family": "wide_transfer", "name": "macro_fed",
        "desc": "macro_fed/final, same settings, on every liquid coin, share 1/N tradable",
        "params": {"inputs": list(PARAMS["inputs"]), "lookbacks": list(PARAMS["lookbacks"]), "floor": PARAMS["floor"],
                   "means": list(PARAMS["means"]), "vol_days": PARAMS["vol_days"], "risk": PARAMS["risk"]}}
STAMP = pd.Timedelta("5min")


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    w, coins, ok_days = uni(ctx, universe)
    c = daily_closes(ctx, w, coins)
    ok = at_times(ok_days, c.index + STAMP).set_axis(c.index)
    means = p["means"]
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in means) / len(means)
    sig = sig.clip(lower=0).where(c.rolling(max(means)).mean().notna())
    vol = np.log(c).diff().rolling(p["vol_days"]).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1) if universe == "majors" else n_tradable(ok)
    x = (sig * (p["risk"] / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    x = x.iloc[max(means):]
    x.index = x.index + STAMP
    x = x.loc[(x.index >= FIRST) & (x.index <= ctx.end)]
    x = x.mul(dial(ctx, x.index, p["inputs"], p["lookbacks"], p["floor"]), axis=0)
    x = x.where(at_times(ok_days, x.index), 0.0)
    return no_orders_in_halts(w, x)
