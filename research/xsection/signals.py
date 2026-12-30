"""The ensemble signals used in the deeper analysis (raw 4h weights, gross 1, market neutral)."""
from common import *


def w_carry(d, days=(3, 7, 14, 30), cols=MAJORS, build="rank"):
    c = d.c[list(cols)]
    out = 0
    for n in days:
        fs = d.f4[list(cols)].rolling(n * BPD, min_periods=n * BPD).sum().where(c.notna())
        out = out + BUILD[build](-fs)
    return out / len(days)


def beta4h(d, win, cols):
    lc = d.lc
    r1 = lc[lc.index.hour == 0].diff()
    cov = r1[list(cols)].rolling(win, min_periods=win // 2).cov(r1["btc"])
    b = cov.div(r1["btc"].rolling(win, min_periods=win // 2).var(), axis=0)
    return b.reindex(lc.index, method="ffill")


def w_resid(d, looks=(7, 14, 30, 60), betas=(30, 90), cols=MAJORS, build="rank", skip=0):
    lc = d.lc
    out = 0
    for bw in betas:
        b = beta4h(d, bw, cols)
        for L in looks:
            ri = lc[list(cols)].shift(skip * BPD) - lc[list(cols)].shift((skip + L) * BPD)
            rb = lc["btc"].shift(skip * BPD) - lc["btc"].shift((skip + L) * BPD)
            res = (ri - b.mul(rb, axis=0)).where(ri.notna())
            out = out + BUILD[build](res)
    return out / (len(betas) * len(looks))


def w_mom(d, looks=(7, 14, 30, 60), cols=MAJORS, build="rank"):
    lc = d.lc[list(cols)]
    out = 0
    for L in looks:
        out = out + BUILD[build](lc - lc.shift(L * BPD))
    return out / len(looks)


def w_trend_btc(d, means=(20, 50, 100)):
    """BTC's own trend in [-1, 1] on the 4h grid (daily closes)."""
    b = d.c["btc"][d.c.index.hour == 0]
    s = sum(np.sign(b / b.rolling(n).mean() - 1.0) for n in means) / len(means)
    return s.reindex(d.c.index, method="ffill").fillna(0.0)
