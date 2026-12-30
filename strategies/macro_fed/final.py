"""FINAL entry of family macro_fed (round 2). Self-contained: freezing this one file freezes the whole rule.

The audited round-1 entry (primary.py) plus the lab-wide liquidity rule; nothing re-tuned.

  1. Trend, per major coin (btc eth sol xrp ada doge bnb): the average sign of the daily close (spot and long
     daily data) against its 20-, 50- and 100-day mean, floored at zero, times 0.5 / 30-day volatility (at most
     1), shared equally among the coins that have a price.
  2. Traded LONG or flat on the USDT perpetuals, five minutes after the daily candle closes.
  3. Sized by the "Fed and liquidity" score, 0..1: the mean of three yes/no questions, each over 63 and 126
     calendar days, on publication-time data only:
       no_hike       the Fed funds rate is not higher than n days ago
       netliq_up     Fed balance sheet - Treasury account - reverse repo is higher than n days ago
       m2_growth_up  M2 growth year on year is higher than n days ago
     `floor` = the size left when the score is 0 (0 = flat).
  4. Liquidity rule (lab.tools.tradable): a coin's target is zero unless it is tradable at the decision time.
     The money of an untradable coin stays idle: it is not shared out among the others.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.longhist import long_bars
from lab.tools import tradable

PARAMS = {"inputs": ("no_hike", "netliq_up", "m2_growth_up"), "lookbacks": (63, 126), "floor": 0.0,
          "means": (20, 50, 100), "vol_days": 30, "risk": 0.5}
NEIGHBOURS = {"lookbacks": [(42, 90), (90, 180)], "floor": [0.25, 0.5],
              "inputs": [("no_hike", "netliq_up"), ("no_hike", "m2_growth_up"), ("netliq_up", "m2_growth_up")],
              "means": [(15, 35, 70), (30, 75, 150)], "vol_days": [20, 45], "risk": [0.35, 0.7]}
META = {"family": "macro_fed", "name": "final",
        "desc": "7 majors perp long/flat trend (sign vs 20/50/100d mean) x score of: Fed not hiking, net liquidity "
                "up, M2 growth up (63/126d); a coin is held only while liquid (lab rule 100/50 million a day)",
        "params": {"inputs": ["no_hike", "netliq_up", "m2_growth_up"], "lookbacks": [63, 126], "floor": 0.0,
                   "means": [20, 50, 100], "vol_days": 30, "risk": 0.5}}
FIRST = pd.Timestamp("2020-09-25", tz="UTC")     # first decision of the audited entry
GRID0 = pd.Timestamp("2009-01-01", tz="UTC")     # first calendar day of the outside series


def long_trend(ctx, coins, means, vol_days, risk):
    """Target per coin, index = day close (00:00 UTC), columns = coin names."""
    coins = list(coins)
    c = long_bars(ctx, coins)["close"][coins]
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in means) / len(means)
    sig = sig.clip(lower=0).where(c.rolling(max(means)).mean().notna())
    vol = np.log(c).diff().rolling(vol_days).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1)
    w = (sig * (risk / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    return w.iloc[max(means):]


def signal(ctx, name, n, index):
    """1.0 = risk on, 0.0 = risk off (1.0 where the input does not exist yet).

    Changes are taken on the as-of series of calendar days, so a value counts only from the day it had been
    published.
    """
    days = pd.date_range(GRID0, ctx.end.floor("1D"), freq="1D")

    def v(series, col, max_age=None):
        return ctx.ext_on("macro", series, days, col=col, max_age=max_age)

    if name == "no_hike":            # policy rate not raised over n days
        s = v("dff", None)
        d = s - s.shift(n)
        on = d < 0.125
    elif name == "netliq_up":
        repo = v("rrpontsyd", "value", max_age="10D").fillna(0.0) * 1000.0      # billions -> millions
        s = v("walcl", "value") - v("wtregen", "value") - repo
        d = s - s.shift(n)
        on = d > 0
    elif name == "m2_growth_up":     # M2 year-on-year growth higher than n days ago
        s = v("m2sl", "value") / v("m2sl", "yago_value") - 1.0
        d = s - s.shift(n)
        on = d > 0
    else:
        raise KeyError(name)
    g = on.astype(float).where(d.notna(), 1.0)
    out = g.reindex(pd.DatetimeIndex(index).floor("1D"))
    out.index = pd.DatetimeIndex(index)
    return out.fillna(1.0)


def dial(ctx, index, inputs, lookbacks, floor):
    parts = [signal(ctx, name, n, index).to_numpy(float) for name in inputs for n in lookbacks]
    score = sum(parts) / len(parts)
    return floor + (1.0 - floor) * score


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = long_trend(ctx, MAJORS, p["means"], p["vol_days"], p["risk"])
    w.index = w.index + pd.Timedelta("5min")          # the daily candle is published a few minutes after 00:00
    w = w.loc[(w.index >= FIRST) & (w.index <= ctx.end)]
    w = w.mul(dial(ctx, w.index, p["inputs"], p["lookbacks"], p["floor"]), axis=0)     # perpetuals, long only
    ok = tradable(ctx).reindex(w.index, method="ffill").fillna(False).astype(bool)
    return w.where(ok[w.columns], 0.0)
