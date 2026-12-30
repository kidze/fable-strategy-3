"""Sweep 10: mixing the parts that held, with other ways of building the two legs.
Sweep 11: a single daily rebalance at each of the six 4-hour closes (does one hour carry it?)."""
from common import *
from signals import *

low_priority()
d = D()
c = d.c
r1 = d.lc[d.lc.index.hour == 0].diff()
vol = r1.rolling(30, min_periods=15).std().reindex(c.index, method="ffill").where(c.notna())
beta = beta4h(d, 60, list(c.columns)).where(c.notna())


def sides(w):
    return w.clip(lower=0), (-w).clip(lower=0)


def norm_sides(long, short, gl=0.5, gs=0.5):
    l = long.div(long.sum(axis=1).replace(0, np.nan), axis=0) * gl
    s = short.div(short.sum(axis=1).replace(0, np.nan), axis=0) * gs
    return (l.fillna(0) - s.fillna(0))


def construct(w, how):
    if how == "rank":
        return w
    if how == "vol_scaled":                      # each name sized by 1/volatility, sides kept equal in dollars
        l, s = sides(w / vol)
        return norm_sides(l.fillna(0), s.fillna(0))
    if how == "beta_neutral":                    # sides sized so that the book has no beta to BTC, gross 1
        l, s = sides(w)
        l, s = norm_sides(l, s, 1, 0), -norm_sides(l, s, 0, 1)
        bl = (l * beta).sum(axis=1).clip(lower=0.2)
        bs = (s * beta).sum(axis=1).clip(lower=0.2)
        gl = bs / (bl + bs)
        return l.mul(gl, axis=0) - s.mul(1 - gl, axis=0)
    raise ValueError(how)


comp = {}
for build in ("rank", "top2"):
    comp[build] = {"carry": w_carry(d, build=build), "resid": w_resid(d, build=build), "mom": w_mom(d, build=build)}
MIXES = {"carry": ["carry"], "resid": ["resid"], "mom": ["mom"], "carry+resid": ["carry", "resid"],
         "carry+mom": ["carry", "mom"], "carry+resid+mom": ["carry", "resid", "mom"]}
vs = []
for mix, parts in MIXES.items():
    for build, how in (("rank", "rank"), ("top2", "rank"), ("rank", "vol_scaled"), ("rank", "beta_neutral")):
        w = sum(comp[build][p] for p in parts) / len(parts)
        w = construct(w, how)
        for K, hold in ((1, "4h"), (6, "1d"), (18, "3d")):
            vs.append(({"mix": mix, "legs": build if how == "rank" else how, "hold": hold}, tranche(w, K)))
t, wf, cur = sweep(d, "combo", vs,
                   what="ensembles of carry (3/7/14/30d), residual strength (7/14/30/60d, beta 30/90) and raw strength; 4 leg builds; hold 4h/1d/3d")
print(brief("combo", t, wf, ["mix", "legs", "hold"]))

vs = []
for mix, parts in MIXES.items():
    w = sum(comp["rank"][p] for p in parts) / len(parts)
    for h in (0, 4, 8, 12, 16, 20):
        one = w[w.index.hour == h].reindex(w.index).ffill().fillna(0.0)
        vs.append(({"mix": mix, "hour": h}, one))
t, wf, cur = sweep(d, "rebalance_hour", vs, what="one rebalance a day at a fixed 4h close (no tranches), six hours")
print(brief("rebalance_hour", t, wf, ["mix", "hour"]))
print(t.groupby("mix")[["cagr", "calmar", "sharpe"]].agg(["min", "max"]).round(2).to_string())
