"""Weekend carry-on: buy on Friday what has been rising, sell on Sunday. Long only, seven majors, perps.

Signal per coin = share of its 24 h, 72 h and 168 h price changes that are positive (0, 1/3, 2/3, 1),
read at the moment of the order. Half of the position is bought Friday 16:00 UTC, half Friday 21:00;
half is sold Sunday 12:00, the rest Sunday 21:00. A coin at full signal is 1/7 of the account.
Settings are the middle of the family picked on 2020-10..2022-12 (research/intraday_clock/REPORT.md).
"""
import pandas as pd

from lab.config import MAJORS

META = {"family": "intraday_clock", "name": "primary",
        "desc": "Fri 16/21h UTC buy majors that rose over 24/72/168 h, sell Sun 12/21h; 1/7 per coin, long only",
        "params": {"entry_hours_fri": [16, 21], "exit_hours_sun": [12, 21], "lookbacks_h": [24, 72, 168],
                   "gross": 1.0}}

FRI, SUN = 4 * 24, 6 * 24                      # hour of the week (Monday 00:00 = 0)


def make_weights(ctx):
    c = ctx.close("1h")[MAJORS]               # index = bar close = moment known
    sig = sum((c / c.shift(n) - 1.0 > 0).astype(float) for n in (24, 72, 168)) / 3.0
    sig = sig / len(MAJORS)
    t = c.index
    how = t.dayofweek * 24 + t.hour

    def at(times, hours_ago):
        s = sig.reindex(times - pd.Timedelta(hours=hours_ago)).fillna(0.0)
        s.index = times
        return s

    e16, e21 = t[how == FRI + 16], t[how == FRI + 21]
    x12, x21 = t[how == SUN + 12], t[how == SUN + 21]
    rows = [0.5 * at(e16, 0),
            0.5 * (at(e21, 5) + at(e21, 0)),
            0.25 * (at(x12, 44) + at(x12, 39)),
            pd.DataFrame(0.0, index=x21, columns=MAJORS)]
    W = pd.concat(rows).sort_index()
    return W.loc[t[200]:]
