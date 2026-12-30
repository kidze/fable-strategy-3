"""Controls for the ensemble ratchet. Does the valuation reading carry information, or would any slow
on/off series with the same buy/sell mechanics have done as well?
 (a) placebo: the percentile series circularly shifted in time (same shape, wrong dates), 300 draws
 (b) flipped: buy when rich, lighten after cheap
 (c) constant holding with the ratchet's average exposure
 (d) price-only readings vs on-chain readings
"""
import itertools
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.score import log_sweep
from research.cycle_value.lib import panel, indicators, pct, Scorer, show

ctx = Ctx()
p = panel(ctx)
x = indicators(p)
px = p["px"]
S = Scorer(ctx)
q = pct(x)
a = px.to_numpy(float)
m50 = px.rolling(50).mean().to_numpy(float)
LV = [(0.1, 0.9), (0.2, 0.8), (0.3, 0.7)]
DAYS = [30, 90]


def ratchet(r, lo, hi, days):
    out = np.zeros(len(a))
    w, armed = 0.0, False
    for i in range(len(a)):
        if r[i] < lo and a[i] > m50[i]:
            w, armed = min(1.0, w + 1.0 / days), False
        armed = armed or r[i] > hi
        if armed and a[i] < m50[i]:
            w = max(0.0, w - 1.0 / days)
        out[i] = w
    return out


def ensemble(reads: dict, flip=False):
    tot = 0.0
    n = 0
    for (c, r), (lo, hi), d in itertools.product(reads.items(), LV, DAYS):
        tot = tot + ratchet(1.0 - r if flip else r, lo, hi, d)
        n += 1
    return pd.Series(tot / n, index=px.index)


def W(w):
    return pd.DataFrame({"btc:spot": w.fillna(0.0).clip(0, 1)})


SETS = {"onchain_mvrv_puell": ["mvrv_now", "puell"], "price_wma200_mayer": ["wma200", "mayer"],
        "e3": ["mvrv_now", "wma200", "puell"], "price_ath_wma200_mayer": ["ath", "wma200", "mayer"]}
rows = []
for name, cs in SETS.items():
    reads = {c: q[c].to_numpy(float) for c in cs}
    real = ensemble(reads)
    rows.append({"set": name, "kind": "real", **S(W(real))})
    rows.append({"set": name, "kind": "flipped", **S(W(ensemble(reads, flip=True)))})
    avg = float(real.loc["2012-06-01":].mean())
    rows.append({"set": name, "kind": f"constant {avg:.2f}", **S(W(pd.Series(avg, index=px.index)))})
t = pd.DataFrame(rows)
cols = ["cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "c_cagr", "c_mdd", "c_calmar", "c_sharpe", "gross"]
show(t[["set", "kind"] + cols])

# placebo: shift every reading of the set by the same random number of days (over the part after warm-up)
rng = np.random.default_rng(7)
first = int(px.index.searchsorted(pd.Timestamp("2012-06-01", tz="UTC")))
for name in ("e3", "price_wma200_mayer"):
    reads = {c: q[c].to_numpy(float) for c in SETS[name]}
    n = len(px) - first
    pl = []
    for k in range(300):
        sh = int(rng.integers(180, n - 180))
        rr = {}
        for c, r in reads.items():
            z = r.copy()
            z[first:] = np.roll(r[first:], sh)
            rr[c] = z
        pl.append({"set": name, "shift": sh, **S(W(ensemble(rr)))})
    pl = pd.DataFrame(pl)
    pl.to_csv(f"research/cycle_value/placebo_{name}.csv", index=False)
    real = t[(t.set == name) & (t.kind == "real")].iloc[0]
    print(f"\nplacebo {name} (300 shifts): share of placebos BELOW the real value, and placebo median")
    for m in ("calmar", "sharpe", "h2_sharpe", "c_calmar", "c_sharpe", "cagr"):
        print(f"   {m:9s} real {real[m]:6.2f}  placebo median {pl[m].median():6.2f}  p90 {pl[m].quantile(.9):6.2f}  "
              f"beaten {float((pl[m] < real[m]).mean()):.0%}")
    log_sweep("cycle_value", f"placebo_{name}", pl, what="CONTROL, not a strategy: ensemble ratchet with the valuation "
              "readings shifted to wrong dates")
