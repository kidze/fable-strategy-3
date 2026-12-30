"""The plain form exactly as the discovery event study found it (no averaging of settings).

Friday 21:00 UTC: if the seven majors on average rose over the last 24 hours, buy all seven (1/7 each).
Sunday 21:00 UTC: sell. Otherwise nothing.
"""
import pandas as pd

from lab.config import MAJORS

META = {"family": "intraday_clock", "name": "alt1",
        "desc": "Fri 21h UTC buy 7 majors if the basket rose over 24 h, sell Sun 21h; 1/7 each, long only",
        "params": {"entry": "Fri 21:00", "exit": "Sun 21:00", "lookback_h": 24, "gross": 1.0}}


def make_weights(ctx):
    c = ctx.close("1h")[MAJORS]
    up = (c / c.shift(24) - 1.0).mean(axis=1) > 0
    t = c.index
    how = t.dayofweek * 24 + t.hour
    e, x = t[how == 4 * 24 + 21], t[how == 6 * 24 + 21]
    buy = pd.DataFrame(0.0, index=e, columns=MAJORS)
    buy.loc[up.reindex(e).to_numpy(), :] = 1.0 / len(MAJORS)
    W = pd.concat([buy, pd.DataFrame(0.0, index=x, columns=MAJORS)]).sort_index()
    return W.loc[t[30]:]
