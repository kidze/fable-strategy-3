"""Step 1: drift before / on / after each event, discovery 2020-10..2022-12 and confirmation 2023..2025."""
import numpy as np
import pandas as pd

from lab.data import Ctx, to_ns
from research.events.common import H1, DISC, CONF, Px, calendars, period_mask, tstat, baseline

WINDOWS = [(-72, 0), (-48, 0), (-48, -24), (-24, 0), (-12, 0), (-4, 0), (-1, 0), (-24, 24),
           (0, 1), (0, 4), (0, 24), (0, 48), (1, 4), (1, 24), (1, 48), (4, 24), (24, 48), (24, 72), (0, 168), (-168, 0)]

ctx = Ctx()
px = Px(ctx)
cal = calendars(ctx)
rows = []
for name, ev in cal.items():
    if name == "expw_other":
        ws = [(-48, 0), (-24, 0), (-4, 0), (0, 4), (0, 24), (0, 48)]
    else:
        ws = WINDOWS
    for coin in ("btc", "eth", "basket"):
        for a, b in ws:
            row = {"event": name, "coin": coin, "from_h": a, "to_h": b}
            for pname, per in (("d", DISC), ("c", CONF)):
                e = ev[period_mask(ev, per)]
                t0 = to_ns(e)
                r = px.at(t0 + int(b * H1), coin) - px.at(t0 + int(a * H1), coin)
                base = baseline(px, coin, e, a, b, per)
                x = r - base
                ok = np.isfinite(x)
                row[f"n_{pname}"] = int(ok.sum())
                row[f"raw_{pname}"] = 1e4 * np.nanmean(r)
                row[f"t_{pname}"] = tstat(r)
                row[f"ex_{pname}"] = 1e4 * np.nanmean(x)
                row[f"tex_{pname}"] = tstat(x)
                row[f"up_{pname}"] = float(np.mean(r[ok] > 0))
            rows.append(row)
T = pd.DataFrame(rows)
T.to_csv("scratch/events/s1_scan.csv", index=False)
print({k: len(v) for k, v in cal.items()})
# hits: same sign of excess in both periods, |tex| >= 1.5 in discovery
h = T[(np.sign(T.ex_d) == np.sign(T.ex_c)) & (T.tex_d.abs() >= 1.5) & (T.coin != "eth")]
h = h.sort_values(["event", "coin", "from_h"])
cols = ["event", "coin", "from_h", "to_h", "n_d", "raw_d", "ex_d", "tex_d", "n_c", "raw_c", "ex_c", "tex_c"]
pd.set_option("display.width", 200)
print(len(T), "rows;", len(h), "hits")
print(h[cols].round(1).to_string(index=False))
