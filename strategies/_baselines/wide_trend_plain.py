"""Benchmark on the wide universe: the plainest trend book over every coin the liquidity rule allows that day.

Once a day at 00:00 UTC each tradable coin gets the average sign of its close against its 20-, 50- and
100-day mean (+1 long, -1 short), scaled to the same risk (30-day volatility); the account's risk is shared
equally among the coins tradable that day, with a cap per coin. Untuned: the bar for every wide-universe idea.
"""
import numpy as np

from lab.tools import tradable

META = {"family": "_baselines", "name": "wide_trend_plain",
        "desc": "every tradable coin of the wide universe, sign of close vs 20/50/100-day mean, equal risk, long and short, daily",
        "params": {"means": [20, 50, 100], "vol_days": 30, "risk": 0.5, "cap": 0.25}}

PARAMS = {"risk": 0.5, "cap": 0.25, "vol_days": 30}
NEIGHBOURS = {"vol_days": [20, 45], "cap": [0.15, 0.4]}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = ctx.widen()
    c = w.close("1d")
    ok = tradable(w).reindex(c.index, method="ffill").fillna(False).astype(bool) & c.notna()
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
    vol = np.log(c).diff().rolling(int(p["vol_days"])).std() * np.sqrt(365.0)
    n = ok.sum(axis=1).clip(lower=1)
    W = (sig * (p["risk"] / vol)).div(n, axis=0).clip(-p["cap"], p["cap"])
    W = W.where(ok, 0.0).fillna(0.0)
    used = [k for k in W.columns if bool((W[k] != 0.0).any())]
    return W[used].iloc[100:]
