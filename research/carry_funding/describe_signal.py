"""Does the funding level say anything about the next returns? Description only (research years)."""
import sys

import numpy as np
import pandas as pd

from lab.config import MAJORS, ROOT
from lab.data import Ctx

sys.path.insert(0, str(ROOT / "research" / "carry_funding"))
from carry_lib import trailing_funding  # noqa: E402

ctx = Ctx()
c = ctx.close("1d", offset="1h")[MAJORS]
out = []
BINS = [-np.inf, -0.10, 0.0, 0.05, 0.12, 0.25, 0.50, np.inf]
NAMES = ["<-10%", "-10..0", "0..5", "5..12", "12..25", "25..50", ">50%"]
mid = pd.Timestamp("2023-05-15", tz="UTC")

for k in (1, 3, 7, 30):
    x = trailing_funding(ctx, MAJORS, k)
    for h in (1, 7, 30):
        fwd = c.shift(-h) / c - 1                      # description only, never a rule
        rel = fwd.sub(fwd.mean(axis=1), axis=0)
        t = pd.DataFrame({"x": x.stack(), "f": fwd.stack(), "r": rel.stack()}).dropna()
        t = t[t.index.get_level_values(0) >= "2020-10-01"]
        t["b"] = pd.cut(t["x"], BINS, labels=NAMES)
        t["half"] = np.where(t.index.get_level_values(0) < mid, "H1", "H2")
        g = t.groupby(["b", "half"], observed=False)
        tab = pd.DataFrame({"n": g.size(), "fwd%": g["f"].mean() * 100, "rel%": g["r"].mean() * 100}).unstack()
        out.append(f"\ntrailing {k}d funding (annualised) -> next {h}d return, pooled majors\n" + tab.round(2).to_string())
    # rank information: daily cross-sectional Spearman correlation with the next 7 days
    fwd = c.shift(-7) / c - 1
    ic = x.rank(axis=1).corrwith(fwd.rank(axis=1), axis=1).dropna()
    ic = ic[ic.index >= "2020-10-01"]
    out.append(f"rank correlation funding(k={k}) vs next 7d across coins: "
               + ", ".join(f"{y}:{v:+.3f}" for y, v in ic.groupby(ic.index.year).mean().items()))
(ROOT / "research" / "carry_funding" / "signal.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
