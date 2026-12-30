"""A second, independent reckoning of primary.py on daily closes, and what a whole day of delay does to it."""
import numpy as np
import pandas as pd

from lab.checks import load_fresh
from lab.config import MAJORS, ROOT, SLIP_BPS, PERP_FEE_BPS
from lab.data import Ctx

ctx = Ctx()
mod = load_fresh(ROOT / "strategies" / "carry_funding" / "primary.py")
W = mod.make_weights(Ctx())
c = ctx.close("1d", offset="1h")[MAJORS].reindex(W.index)
f = ctx.funding()[MAJORS].copy()
f.index = f.index - pd.Timedelta("1h")
fd = f.resample("1D", label="right", closed="right").sum()
fd.index = fd.index + pd.Timedelta("1h")
fd = fd.reindex(W.index).fillna(0.0)
ret = c.shift(-1) / c - 1                                  # measurement only
cost = pd.Series({k: (PERP_FEE_BPS + SLIP_BPS[k]) / 1e4 for k in MAJORS})
lines = []
for lag in (0, 1, 2, 3, 5):
    w = W.shift(lag).fillna(0.0)
    r = (w * ret).sum(axis=1) - (w * fd.shift(-1)).sum(axis=1) - (w.diff().abs() * cost).sum(axis=1)
    r = r[r.index >= "2020-10-01"].dropna().iloc[:-1]
    eq = (1 + r).cumprod()
    yrs = len(r) / 365.25
    lines.append(f"delay {lag} day(s): CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+.1%}  drop {(eq / eq.cummax() - 1).min():+.1%}  "
                 f"Sharpe {r.mean() / r.std() * np.sqrt(365):.2f}")
# the best days removed
w = W.fillna(0.0)
r = (w * ret).sum(axis=1) - (w * fd.shift(-1)).sum(axis=1) - (w.diff().abs() * cost).sum(axis=1)
r = r[r.index >= "2020-10-01"].dropna().iloc[:-1]
for n in (10, 25):
    x = r.drop(r.nlargest(n).index)
    lines.append(f"without its {n} best days: CAGR {(1 + x).prod() ** (365.25 / len(x)) - 1:+.1%}  Sharpe {x.mean() / x.std() * np.sqrt(365):.2f}")
(ROOT / "research" / "carry_funding" / "replay.txt").write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
