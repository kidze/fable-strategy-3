"""The capitulation rule on any hourly price panel, plus the hourly SPOT grid used for 2017+ checks."""
import numpy as np, pandas as pd
from research.volatility.common import *
from lab.engine import daily_grid


def capit_w(c, thr=(0.07,), win=24, hold=24, step=4, offset=0, kind="abs", gate=None, size=1.0, coins=None,
            vol_scale=False):
    """c: hourly closes (index = close time). Target = `size` spread over the live coins while a market-wide
    fall of more than thr over `win` hours was seen at a check in the last `hold` hours. Several thresholds =
    equal slices (bigger fall, bigger position)."""
    mk = c.pct_change(win, fill_method=None).mean(axis=1)
    if kind == "sig":
        one = c.pct_change(fill_method=None).mean(axis=1)
        sd = one.rolling(720, min_periods=360).std().shift(win) * np.sqrt(win)
        mk = mk / sd
    check = (c.index.hour % step) == (offset % step)
    idx = c.index[check]
    m = mk[check]
    level = 0.0
    for t in thr:
        trig = (m < -t)
        if gate is not None:
            trig = trig & gate.reindex(idx, method="ffill").fillna(False).astype(bool)
        level = level + (trig.astype(float).rolling(f"{hold}h", min_periods=1).max() > 0).astype(float)
    level = level / len(thr)
    cc = c[coins] if coins else c
    cc = cc.reindex(idx)
    live = cc.notna().astype(float)
    if vol_scale:
        v = np.log(c).diff().rolling(720, min_periods=360).std().reindex(idx)[cc.columns] * np.sqrt(8760)
        base = (0.8 / v).clip(upper=1.5).where(cc.notna()).fillna(0.0) / len(cc.columns)
    else:
        base = live.div(live.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    W = base.mul(level * size, axis=0)
    changed = level.ne(level.shift(1))
    W = W.where(changed, np.nan, axis=0) if False else W.mask(~np.repeat(changed.values[:, None], W.shape[1], 1))
    return W


def perp_close():
    return ctx.bars("1h")["close"][MAJORS]


_S = None
def spot_bars():
    global _S
    if _S is None:
        per = {}
        for c in MAJORS:
            h = ctx.ext("prices", f"spot_{c}_1h").reset_index()
            h["t"] = h["ts"] + pd.Timedelta(hours=1)
            per[c] = h[h.t <= ctx.end].drop_duplicates("t", keep="last").set_index("t")[["open", "high", "low", "close"]].sort_index()
        idx = pd.date_range(min(v.index[0] for v in per.values()), max(v.index[-1] for v in per.values()), freq="1h")
        _S = {f: pd.DataFrame({c: per[c][f].reindex(idx) for c in MAJORS}) for f in ("open", "high", "low", "close")}
        cl = _S["close"].ffill()
        for f in ("open", "high", "low", "close"):
            _S[f] = _S[f].where(_S[f].notna(), cl)
    return _S


def spot_run(W, start="2017-09-15", end="2020-10-01", delay=0, **kw):
    b = spot_bars()
    g = daily_grid(b["close"], b["open"], b["high"], b["low"])
    W = W.copy(); W.columns = [f"{c}:spot" for c in W.columns]
    return simulate(W, ctx, grid=g, start=pd.Timestamp(start, tz="UTC"), end=pd.Timestamp(end, tz="UTC"), delay=delay, **kw)
