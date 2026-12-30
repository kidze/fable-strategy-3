"""Step 11: volatility around events: mean |1h BTC move| relative to the same hour-of-week on all days."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from research.events.common import DISC, CONF, calendars

ctx = Ctx()
cal = calendars(ctx)
c = ctx.close("1h")["btc"]
a = np.log(c).diff().abs()
a = a[a.index >= DISC[0]]
rows = []
for per_name, per in (("d", DISC), ("c", CONF)):
    x = a[(a.index >= per[0]) & (a.index < per[1])]
    how = x.index.dayofweek * 24 + x.index.hour
    norm = x.groupby(how).transform("mean")
    rel = x / norm
    for name in ("fomc", "cpi", "nfp", "expm"):
        ev = cal[name][(cal[name] >= per[0]) & (cal[name] < per[1])]
        for lo, hi in ((-24, -4), (-4, 0), (0, 1), (1, 4), (4, 24), (24, 48)):
            v = []
            for t in ev:
                t0 = t.floor("1h")
                s = rel.loc[t0 + pd.Timedelta(hours=lo + 1): t0 + pd.Timedelta(hours=hi)]
                if len(s):
                    v.append(s.mean())
            rows.append({"per": per_name, "event": name, "window": f"{lo}..{hi}", "rel": np.mean(v)})
T = pd.DataFrame(rows)
print(T.pivot_table(index=["event", "window"], columns="per", values="rel", sort=False).round(2).to_string())
