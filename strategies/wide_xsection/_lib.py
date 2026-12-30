"""Shared code of the wide cross-sectional books (no entry: the judge skips files that start with "_").

Factor signs are the published ones (higher score = long): momentum long winners, short-term reversal long
losers, funding carry long the lowest funding, low volatility / low beta long the calm ones, size/liquidity long
the thinly traded, MAX (lottery) short the coins with the biggest recent daily jump.

Portfolio form, fixed before any result: linear rank weights over every eligible coin, divided by the coin's
own 30-day volatility (floor 30% a year), each side scaled to half of the account, a cap per coin, nothing held
with fewer than MIN_SIDE coins a side, and the heavier side cut to the lighter one after the cap.
"""
import numpy as np
import pandas as pd

from lab.config import COINS, MAJORS
from lab.tools import tradable

LOOKS = {"mom": (7, 14, 21, 28), "rev": (1, 2, 3), "carry": (1, 3, 7, 14), "lowvol": (30, 60),
         "lowbeta": (60, 90), "liq": (30,), "max": (7, 30)}
CAP = 0.05
MIN_SIDE = 5
VOL_DAYS = 30
VOL_FLOOR = 0.30


class Panel:
    """Daily arrays at the decision moments (index = 00:00 UTC, the close of the day just ended)."""

    def __init__(self, close, fund, dv, ok, vol_days=VOL_DAYS):
        self.c, self.fund, self.dv, self.ok = close, fund, dv, ok
        self.lr = np.log(close).diff()
        self.vol = (self.lr.rolling(vol_days, min_periods=(2 * vol_days) // 3).std() * np.sqrt(365.0)).clip(lower=VOL_FLOOR)
        # listed, liquid by the lab rule, and really traded in the day just ended (no halted coin)
        self.live = ok & close.notna() & (dv > 0)
        self._beta = {}

    @classmethod
    def from_ctx(cls, ctx, vol_days=VOL_DAYS):
        w = ctx.widen()
        c = w.close("1d")
        f = w.funding()
        fd = f.resample("1D", label="right", closed="right").sum(min_count=1).reindex(c.index)
        dv = w.traded_dollars("1h").resample("1D", label="right", closed="right").sum(min_count=1).reindex(c.index)
        ok = tradable(w).reindex(c.index, method="ffill").fillna(False).astype(bool)
        return cls(c, fd, dv, ok, vol_days)

    def beta(self, days):
        if days not in self._beta:
            r = self.c.pct_change(fill_method=None)
            b = r["btc"]
            mp = days // 2
            mx = r.rolling(days, min_periods=mp).mean()
            mb = b.rolling(days, min_periods=mp).mean()
            cov = r.mul(b, axis=0).rolling(days, min_periods=mp).mean() - mx.mul(mb, axis=0)
            self._beta[days] = cov.div(b.rolling(days, min_periods=mp).var(ddof=0), axis=0)
        return self._beta[days]

    def score(self, family, n):
        c = self.c
        if family == "mom":
            return c / c.shift(n) - 1.0
        if family == "rev":
            return -(c / c.shift(n) - 1.0)
        if family == "carry":
            # after a coin's first settlement an empty day counts as zero; before it the coin has no score
            f = self.fund.fillna(0.0).where(self.fund.notna().cummax())
            return -f.rolling(n, min_periods=n).sum()
        if family == "lowvol":
            return -self.lr.rolling(n, min_periods=(2 * n) // 3).std()
        if family == "lowbeta":
            return -self.beta(n)
        if family == "liq":
            return -np.log(self.dv.where(self.dv > 0).rolling(n, min_periods=(2 * n) // 3).median())
        if family == "max":
            return -c.pct_change(fill_method=None).rolling(n, min_periods=max(5, (2 * n) // 3)).max()
        raise ValueError(family)


def universe(p, which="all"):
    """Eligible coins at each decision: all / majors / outside9 / topN (by 30-day median dollars, point in time)."""
    e = p.live
    cols = list(e.columns)
    if which == "all":
        return e
    if which == "majors":
        return e & pd.Series([k in MAJORS for k in cols], index=cols)
    if which == "outside9":
        return e & pd.Series([k not in COINS for k in cols], index=cols)
    if which.startswith("top"):
        med = p.dv.rolling(30, min_periods=30).median().where(e)
        return e & (med.rank(axis=1, ascending=False, method="first") <= int(which[3:]))
    raise ValueError(which)


def rank_book(score, elig, vol, cap=CAP, min_side=MIN_SIDE):
    """One market-neutral rank book: DataFrame of weights (gross at most 1, dollar neutral)."""
    x = score.where(elig & vol.notna()).round(10)
    r = x.rank(axis=1, method="average").to_numpy(float)
    n = np.isfinite(r).sum(axis=1)
    z = r - ((n + 1) / 2.0)[:, None]
    iv = np.nan_to_num(z / vol.to_numpy(float))
    lo = np.where(iv > 0, iv, 0.0)
    sh = np.where(iv < 0, -iv, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        lo = np.nan_to_num(0.5 * lo / lo.sum(axis=1)[:, None])
        sh = np.nan_to_num(0.5 * sh / sh.sum(axis=1)[:, None])
    lo, sh = np.minimum(lo, cap), np.minimum(sh, cap)
    sl, ss = lo.sum(axis=1), sh.sum(axis=1)
    m = np.minimum(sl, ss)
    with np.errstate(invalid="ignore", divide="ignore"):
        lo = lo * np.nan_to_num(m / sl)[:, None]
        sh = sh * np.nan_to_num(m / ss)[:, None]
    enough = ((lo > 0).sum(axis=1) >= min_side) & ((sh > 0).sum(axis=1) >= min_side)
    out = np.where(enough[:, None], lo - sh, 0.0)
    return pd.DataFrame(out, index=score.index, columns=score.columns)


def smooth(W, days, elig):
    """Average of the last `days` daily books (overlapping tranches); a coin that is not eligible is closed."""
    if days > 1:
        W = W.rolling(days, min_periods=1).mean()
    return W.where(elig, 0.0)


def liquidity_limit(W, p, cap, full):
    """Size by liquidity (execution rule): a coin's position is at most cap x min(1, median daily dollars of the
    last 30 days / full), so a coin about to leave the tradable list holds little and its exit order is small.
    The heavier side is then cut to the lighter one, so the book stays dollar neutral."""
    med = p.dv.rolling(30, min_periods=20).median()
    limit = (cap * (med / full).clip(upper=1.0)).fillna(0.0).to_numpy()
    a = W.to_numpy(float)
    a = np.clip(np.nan_to_num(a), -limit, limit)
    lo, sh = np.where(a > 0, a, 0.0), np.where(a < 0, -a, 0.0)
    sl, ss = lo.sum(axis=1), sh.sum(axis=1)
    m = np.minimum(sl, ss)
    with np.errstate(invalid="ignore", divide="ignore"):
        a = lo * np.nan_to_num(m / sl)[:, None] - sh * np.nan_to_num(m / ss)[:, None]
    return pd.DataFrame(a, index=W.index, columns=W.columns)


def family_book(p, family, elig, looks=None, **kw):
    """Equal-weight average of the books of one factor's look-backs."""
    looks = looks or LOOKS[family]
    out = 0.0
    for n in looks:
        out = out + rank_book(p.score(family, n), elig, p.vol, **kw)
    return out / len(looks)


def beta_hedge(W, p, days=60):
    """Take the book's BTC beta out with a BTC position (coins without a beta yet count as 1)."""
    b = p.beta(days).where(p.beta(days).notna(), 1.0)
    expo = (W * b).sum(axis=1)
    out = W.copy()
    out["btc"] = out["btc"] - expo
    return out


def finish(W, first=100):
    """Columns the rule ever used, after the warm-up."""
    used = [k for k in W.columns if bool((W[k] != 0.0).any())]
    return W[used].iloc[first:]
