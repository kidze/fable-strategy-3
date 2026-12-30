"""Sweep 3: residual strength (BTC's move taken out).  4: funding carry rank.  5: relative volume change.
6: low volatility / low beta.  7: nearness to the N-day high."""
from common import *

low_priority()
d = D()
lc, c = d.lc, d.c

dl = lc[lc.index.hour == 0]                    # daily closes (00:00 UTC) for betas and volatility
r1 = dl.diff()


def beta_btc(win):
    cov = r1.rolling(win, min_periods=win // 2).cov(r1["btc"])
    return cov.div(r1["btc"].rolling(win, min_periods=win // 2).var(), axis=0)


def to4h(x):
    return x.reindex(lc.index, method="ffill")


vs = []
for bw in (30, 90):
    b = to4h(beta_btc(bw))
    for L in (3, 7, 14, 30, 60, 90):
        for skip in (0, 1):
            ri = lc.shift(skip * BPD) - lc.shift((skip + L) * BPD)
            res = ri - b.mul(ri["btc"], axis=0)
            res = res.where(ri.notna())
            for kind, s in (("alts6", res.drop(columns="btc")), ("all7", res)):
                w0 = BUILD["rank"](s).reindex(columns=c.columns).fillna(0.0)
                for K, hold in ((6, "1d"), (42, "7d")):
                    vs.append(({"beta_win": bw, "L": L, "skip": skip, "set": kind, "hold": hold}, tranche(w0, K)))
t, wf, cur = sweep(d, "residual_strength", vs,
                   what="rank on L-day return minus beta x BTC's return (beta 30/90d), skip 0/1, hold 1d/7d; 6 alts or all 7")
print(brief("residual_strength", t, wf, ["beta_win", "L", "set"]))

vs = []
for days in (1, 3, 7, 14, 30, 60):
    fs = d.f4.rolling(days * BPD, min_periods=days * BPD).sum().where(c.notna())
    for b in ("rank", "top2"):
        w0 = BUILD[b](-fs)                      # long the cheapest funding, short the dearest
        for K, hold in ((1, "4h"), (6, "1d"), (18, "3d"), (42, "7d")):
            vs.append(({"days": days, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "carry_rank", vs,
                   what="long lowest summed funding of last N days, short highest; funding P&L included")
print(brief("carry_rank", t, wf, ["days", "hold", "build"]))

vs = []
dv = d.dv.where(c.notna())
for sh in (1, 3, 7, 14):
    for lg in (30, 60, 90):
        ratio = np.log(dv.rolling(sh * BPD, min_periods=sh * BPD).mean() / dv.rolling(lg * BPD, min_periods=lg * BPD // 2).mean())
        for sign, lab in ((1, "long_rising"), (-1, "long_fading")):
            for b in ("rank", "top2"):
                w0 = BUILD[b](sign * ratio)
                for K, hold in ((6, "1d"), (42, "7d")):
                    vs.append(({"short": sh, "long": lg, "side": lab, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "relative_volume", vs,
                   what="rank on dollar volume of last N days vs last M days, both directions")
print(brief("relative_volume", t, wf, ["side", "short", "long"]))

vs = []
for win in (14, 30, 60, 90, 180):
    vol = to4h(r1.rolling(win, min_periods=win // 2).std()).where(c.notna())
    bet = to4h(beta_btc(win)).where(c.notna())
    for what_, x in (("vol", vol), ("beta", bet)):
        for b in ("rank", "top2"):
            w0 = BUILD[b](-x)                   # long the calm, short the wild
            for K, hold in ((6, "1d"), (42, "7d")):
                vs.append(({"win": win, "what": what_, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "low_risk", vs, what="long low vol / low beta coins, short high (dollar neutral)")
print(brief("low_risk", t, wf, ["what", "win"]))

vs = []
for N in (7, 14, 30, 90, 180, 365):
    hi = c.rolling(N * BPD, min_periods=min(N, 30) * BPD).max()
    s = (c / hi).where(c.notna())
    for b in ("rank", "top2"):
        w0 = BUILD[b](s)
        for K, hold in ((6, "1d"), (18, "3d"), (42, "7d")):
            vs.append(({"N": N, "hold": hold, "build": b}, tranche(w0, K)))
t, wf, cur = sweep(d, "near_high", vs, what="long the coins nearest their N-day high, short the furthest")
print(brief("near_high", t, wf, ["N", "hold"]))
