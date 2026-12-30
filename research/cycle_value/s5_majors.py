"""Sweep 5: BTC valuation state as a market-wide dial on the seven-major trend book (perps, 5-minute grid).

 base   : the plain trend book (long and short)
 dial   : longs x (1 - a) while BTC is rich (pct > hi); shorts x (1 - a) while BTC is cheap (pct < lo)
 lo     : the same on the long-only version of the book
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.score import log_sweep, evaluate, halves
from research.cycle_value.lib import panel, indicators, pct, show

ctx = Ctx()
p = panel(ctx)
q = pct(indicators(p))
q["comp"] = q[["mvrv_now", "mayer", "wma200", "puell"]].mean(axis=1, skipna=False)
c = ctx.close("1d")[MAJORS]
sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
vol = np.log(c).diff().rolling(30).std() * np.sqrt(365.0)
raw = (sig * (0.5 / vol) / len(MAJORS)).clip(-0.5, 0.5).where(c.notna()).fillna(0.0)

rows, curves = [], {}


def add(lab, info, W):
    ev = evaluate(W.iloc[100:], ctx, stress=False)
    b, res = ev["base"], ev["_result"]
    h = halves(res)
    rows.append({"label": lab, **info, "cagr": b["cagr"], "mdd": b["mdd"], "calmar": b["calmar"], "sharpe": b["sharpe"],
                 "h1_calmar": h["first"]["calmar"], "h2_calmar": h["second"]["calmar"], "intrabar": b["mdd_intrabar"]})
    curves[lab] = res.daily()


for side, book in (("ls", raw), ("lo", raw.clip(lower=0))):
    add(f"{side} base", {"side": side, "kind": "base"}, book)
    for r in ("mvrv_now", "wma200", "puell", "comp", "ath", "fng"):
        s = q[r].reindex(book.index, method="ffill")
        for lo, hi in ((0.1, 0.9), (0.2, 0.8), (0.3, 0.7)):
            for a in (0.5, 1.0):
                rich, cheap = (s > hi).astype(float), (s < lo).astype(float)
                longs = book.clip(lower=0).mul(1 - a * rich, axis=0)
                shorts = book.clip(upper=0).mul(1 - a * cheap, axis=0)
                add(f"{side} {r} {lo}/{hi} a{a}", {"side": side, "kind": "dial", "ind": r, "lo": lo, "a": a},
                    longs + shorts)
                add(f"{side} FLIP {r} {lo}/{hi} a{a}", {"side": side, "kind": "control_flipped", "ind": r, "lo": lo, "a": a},
                    book.clip(lower=0).mul(1 - a * cheap, axis=0) + book.clip(upper=0).mul(1 - a * rich, axis=0))
t = pd.DataFrame(rows)
line = log_sweep("cycle_value", "majors_dial", t, curves=curves,
                 what="7-major perp trend book (long/short and long-only) with a BTC valuation dial; flipped dial as control")
st = line.get("wf", {}).get("stats", {})
print(f"n={len(t)} median cagr {100*t.cagr.median():.0f}% calmar {t.calmar.median():.2f} sharpe {t.sharpe.median():.2f}")
print("walk-forward pick:", {k: round(float(st[k]), 3) for k in ('cagr', 'mdd', 'calmar', 'sharpe') if k in st})
cols = ["cagr", "mdd", "intrabar", "calmar", "sharpe", "h1_calmar", "h2_calmar"]
show(t.groupby(["side", "kind"], sort=False)[cols].median().reset_index())
d = t[t.kind == "dial"]
show(d.groupby(["side", "ind"], sort=False)[cols].median().reset_index())
