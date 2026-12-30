"""How the capitulation book sits with the plain trend book; dial combos on the trend book."""
import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *

P = perp_close()
cap = capit_w(P, thr=(0.07, 0.10, 0.13), step=1, hold=24)
r = cap.index
tr = trend_plain_w()
a, b = run(tr).daily().pct_change(), run(cap).daily().pct_change()
print("daily corr capit vs trend_plain", round(a.corr(b), 3))
e = run((daily()["close"].notna() / 7).iloc[100:]).daily().pct_change()
print("daily corr capit vs held", round(e.corr(b), 3))
