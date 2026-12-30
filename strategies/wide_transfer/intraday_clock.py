"""Twin of strategies/intraday_clock/final.py on the wide universe (a measurement; never a finalist)."""
import pandas as pd

from strategies.intraday_clock.final import FRI, NEIGHBOURS, PARAMS, SUN, WARMUP_BARS, WEEK
from strategies.wide_transfer._common import at_times, n_tradable, no_orders_in_halts, universe as uni

META = {"family": "wide_transfer", "name": "intraday_clock",
        "desc": "intraday_clock/final, same settings, on every liquid coin, 1/N per coin",
        "params": PARAMS}


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    fri1, fri2 = FRI + p["fri_early_h"], FRI + p["fri_late_h"]
    sun1, sun2 = SUN + p["sun_early_h"], SUN + p["sun_late_h"]
    looks = (p["look_short_h"], p["look_mid_h"], p["look_long_h"])
    w, coins, ok_days = uni(ctx, universe)
    c = w.close("1h")[coins]
    t = c.index
    sig = sum((c / c.shift(n) - 1.0 > 0).astype(float) for n in looks) / 3.0
    if universe == "majors":
        sig = sig / len(coins)
    else:
        sig = sig.div(n_tradable(at_times(ok_days, t)), axis=0)
    how = t.dayofweek * 24 + t.hour

    def at(times, hours_ago):
        s = sig.reindex(times - pd.Timedelta(hours=hours_ago)).fillna(0.0)
        s.index = times
        return s

    e1, e2 = t[how == fri1 % WEEK], t[how == fri2 % WEEK]
    x1, x2 = t[how == sun1 % WEEK], t[how == sun2 % WEEK]
    rows = [0.5 * at(e1, 0),
            0.5 * (at(e2, fri2 - fri1) + at(e2, 0)),
            0.25 * (at(x1, sun1 - fri1) + at(x1, sun1 - fri2)),
            pd.DataFrame(0.0, index=x2, columns=coins)]
    x = pd.concat(rows).sort_index()
    x = x.loc[t[WARMUP_BARS]:]
    x = x.where(at_times(ok_days, x.index), 0.0)
    return no_orders_in_halts(w, x)
