"""Round 2 final entry of trend_slow: the audited `primary`, not re-tuned (PROTOCOL, Additions, round 2).

Seven majors, spot long / flat, decided once a day (rule in _common.py, repeated here only so that its
comparisons can be rounded). Changes against `primary`, and no others:
  1. the lab-wide liquidity rule: a coin's target is zero unless `lab.tools.tradable` is True for it at the
     decision time (applied to the finished daily target, before the no-trade band, so that a coin that
     drops out is sold at once and a coin that comes in is bought at once);
  2. settings exposed for the judge (as in `primary`);
  3. the two comparisons are rounded to 10 decimals, so a tie is a tie on every machine: a trend question that
     is exactly tied answers 0, and a move of exactly `band` is not "more than the band" (no order). In
     `primary` about 1% of the band comparisons are exact ties and floating-point dust decided them.
The share of a coin that is not tradable stays idle: the divisor is still the number of coins with a view.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.longhist import long_bars
from lab.tools import tradable
from strategies.trend_slow._common import SPEEDS

PARAMS = {"speeds": SPEEDS, "vol_target": 0.5, "vol_days": 30, "smooth_days": 5, "band": 0.2, "btc_gate": 0}
NEIGHBOURS = {"speeds": [(7, 15, 35, 75, 150, 225), (15, 30, 75, 150, 300, 365)], "vol_target": [0.35, 0.7],
              "vol_days": [20, 60], "smooth_days": [3, 7], "band": [0.1, 0.3]}
META = {"family": "trend_slow", "name": "final",
        "desc": "7 majors spot long/flat while liquid: net vote of 12 SMA+momentum rules (10-300d), vol-scaled, "
                "5-day tranches, 20% band",
        "params": {k: list(v) if isinstance(v, tuple) else v for k, v in PARAMS.items()}}
FIRST = pd.Timestamp("2020-09-23", tz="UTC")
STAMP = pd.Timedelta("5min")                     # the daily candle is published a few minutes after 00:00
COINS = list(MAJORS)


def view(c: pd.DataFrame, speeds) -> pd.DataFrame:
    """Mean of the +1 / -1 answers of all rules (a tie answers 0), floored at zero."""
    parts = []
    for n in speeds:
        for ref in (c.rolling(n).mean(), c.shift(n)):
            parts.append(np.sign((c / ref - 1.0).round(10)).where(c.notna()).to_numpy(float))
    stack = np.stack(parts)
    cnt = (~np.isnan(stack)).sum(axis=0)
    out = np.where(cnt >= len(parts) // 2, np.nansum(stack, axis=0) / np.maximum(cnt, 1), np.nan)
    return pd.DataFrame(out, index=c.index, columns=c.columns).clip(lower=0)


def targets(ctx, coins, p: dict) -> pd.DataFrame:
    """Daily targets before the liquidity rule and the band, indexed by the close they are computed from."""
    c = long_bars(ctx, list(coins))["close"][list(coins)]
    sig = view(c, p["speeds"])
    vol = np.log(c).diff().rolling(p["vol_days"], min_periods=max(10, p["vol_days"] // 2)).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1)
    w = (sig * (p["vol_target"] / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    if p.get("btc_gate"):
        g = (c["btc"] > c["btc"].rolling(p["btc_gate"]).mean()).astype(float)
        gated = w.mul(g, axis=0)
        gated["btc"] = w["btc"]
        w = gated
    return w.rolling(p["smooth_days"], min_periods=1).mean()


def band_filter(w: pd.DataFrame, band: float) -> pd.DataFrame:
    """NaN = send no order (the holding drifts). An order when the target moved MORE than `band` x its size
    since the last order, or opened / closed."""
    v = w.to_numpy(float)
    out = np.full(v.shape, np.nan)
    for j in range(v.shape[1]):
        last = 0.0
        for i in range(v.shape[0]):
            x = v[i, j]
            ref = max(abs(x), abs(last))
            if ref == 0.0:
                if i == 0:
                    out[i, j] = 0.0
                continue
            if round(abs(x - last) - band * ref, 10) > 0 or (x == 0.0) != (last == 0.0):
                out[i, j] = x
                last = x
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def liquid(ctx, w: pd.DataFrame) -> pd.DataFrame:
    """Zero the target of every coin that is not tradable at the decision time (close + STAMP)."""
    ok = tradable(ctx).reindex(w.index + STAMP, method="ffill").fillna(False)[list(w.columns)]
    return w.where(ok.to_numpy(bool), 0.0)


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = targets(ctx, COINS, p)
    w = liquid(ctx, w)
    w = band_filter(w.loc[w.index >= FIRST], p["band"])
    w.columns = [f"{c}:spot" for c in w.columns]
    w.index = w.index + STAMP
    return w.loc[w.index <= ctx.end]
