"""Official size (worst harsh in-bar drop 25%), 20% and 35% beside it, bootstrap of the drop, overlaps."""
import glob
import sys

import numpy as np
import pandas as pd

from lab.checks import load_fresh
from lab.config import ROOT
from lab.data import Ctx
from lab.engine import simulate
from lab.metrics import bootstrap_dd
from lab.score import DEV_START
from lab.tools import size_for_drop

ctx = Ctx()
curves = {}
out = []
for name in ("primary", "alt1"):
    mod = load_fresh(ROOT / "strategies" / "carry_funding" / f"{name}.py")
    W = mod.make_weights(Ctx())
    base = simulate(W, ctx, start=DEV_START)
    curves[name] = base.daily().pct_change().dropna()
    for target in (0.20, 0.25, 0.35):
        k, st = size_for_drop(lambda s: simulate(W, ctx, start=DEV_START, scale=s).stats, target, lo=0.2, hi=6.0, tol=0.01)
        out.append(f"{name} size for drop {target:.0%}: x{k:.2f}  CAGR {st['cagr']:+.1%}  drop {st['mdd']:+.1%} "
                   f"(in-bar {st['mdd_intrabar']:+.1%})  Calmar {st['calmar']:.2f}  Sharpe {st['sharpe']:.2f}  "
                   f"avg gross {st['avg_gross']:.2f}  max gross {st['max_gross']:.2f}")
    b = bootstrap_dd(curves[name], n_paths=1000)
    out.append(f"{name} bootstrap at x1 (20-day blocks): drop median {b['mdd_median']:+.1%}, 1-in-20 {b['mdd_p05']:+.1%}, "
               f"growth 5..95% {b['cagr_p05']:+.0%}..{b['cagr_p95']:+.0%}")
    r = curves[name]
    out.append(f"{name} Sharpe by year: " + " ".join(f"{y}:{g.mean() / g.std() * np.sqrt(365):.2f}" for y, g in r.groupby(r.index.year)))
tp = load_fresh(ROOT / "strategies" / "_baselines" / "trend_plain.py")
curves["trend_book"] = simulate(tp.make_weights(Ctx()), ctx, start=DEV_START).daily().pct_change().dropna()
for f in sorted(glob.glob(str(ROOT / "results" / "curves" / "*" / "*.marks.parquet"))):
    fam = f.replace("\\", "/").split("/")[-2]
    if fam not in ("carry_funding", "_baselines"):
        d = pd.read_parquet(f)["equity"].pct_change().dropna()
        curves[f"{fam}/{f.replace(chr(92), '/').split('/')[-1].split('.')[0]}"] = d
R = pd.DataFrame(curves)
out.append("\ndaily correlation with primary and alt1\n" + R.corr()[["primary", "alt1"]].round(2).to_string())
(ROOT / "research" / "carry_funding" / "sizes.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
