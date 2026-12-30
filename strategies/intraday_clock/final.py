"""Weekend carry-on, round-2 final entry: the audited primary.py behind the lab-wide liquidity rule.

Signal per coin = share of its 24 h, 72 h and 168 h price changes that are positive (0, 1/3, 2/3, 1),
read at the moment of the order. Half of the position is bought Friday 16:00 UTC, half Friday 21:00;
half is sold Sunday 12:00, the rest Sunday 21:00. A coin at full signal is 1/7 of the account.

Changes against primary.py, and nothing else (no setting has another value):
  * a coin has a non-zero target only while lab.tools.tradable is true for it at the decision time;
    the share of a coin that is not tradable is left unused (not spread over the others);
  * the settings are exposed (PARAMS, NEIGHBOURS, make_weights(ctx, **overrides)) for the judge.
There is no ranking and no randomness; coins are always taken in the order of MAJORS.
"""
import pandas as pd

from lab.config import MAJORS
from lab.tools import tradable

# clock hours are UTC, counted from 00:00 of the Friday / the Sunday (24 = the next midnight)
PARAMS = {"fri_early_h": 16, "fri_late_h": 21, "sun_early_h": 12, "sun_late_h": 21,
          "look_short_h": 24, "look_mid_h": 72, "look_long_h": 168}
NEIGHBOURS = {"fri_early_h": [12, 20], "fri_late_h": [18, 24], "sun_early_h": [8, 16], "sun_late_h": [18, 24],
              "look_short_h": [12, 36], "look_mid_h": [48, 108], "look_long_h": [120, 240]}

META = {"family": "intraday_clock", "name": "final",
        "desc": "Fri 16/21h UTC buy liquid majors that rose over 24/72/168 h, sell Sun 12/21h; 1/7 per coin, long only",
        "params": PARAMS}

WEEK = 7 * 24
FRI, SUN = 4 * 24, 6 * 24                      # hour of the week (Monday 00:00 = 0)
WARMUP_BARS = 200                              # hours from the first bar of the data, as in primary.py


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    fri1, fri2 = FRI + p["fri_early_h"], FRI + p["fri_late_h"]
    sun1, sun2 = SUN + p["sun_early_h"], SUN + p["sun_late_h"]
    looks = (p["look_short_h"], p["look_mid_h"], p["look_long_h"])

    c = ctx.close("1h")[MAJORS]               # index = bar close = moment known
    sig = sum((c / c.shift(n) - 1.0 > 0).astype(float) for n in looks) / 3.0
    sig = sig / len(MAJORS)
    t = c.index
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
            pd.DataFrame(0.0, index=x2, columns=MAJORS)]
    W = pd.concat(rows).sort_index()
    W = W.loc[t[WARMUP_BARS]:]

    # lab-wide liquidity rule (GUIDE, round 2): known at each day end, carried to the decision times
    ok = tradable(ctx).reindex(W.index, method="ffill").fillna(False).astype(bool)
    return W.where(ok[MAJORS], 0.0)
