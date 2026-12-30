"""The plain trend rule of strategies/_baselines/trend_plain.py, long side only, on spot and long daily data:
per coin the average sign of the close against its 20-, 50- and 100-day mean, floored at zero, times
0.5 / 30-day volatility, shared equally among the coins that have a price."""
import numpy as np
import pandas as pd

from lab.longhist import long_bars


def long_trend(ctx, coins, means=(20, 50, 100), vol_days=30, risk=0.5):
    coins = list(coins)
    c = long_bars(ctx, coins)["close"][coins]
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in means) / len(means)
    sig = sig.clip(lower=0).where(c.rolling(max(means)).mean().notna())
    vol = np.log(c).diff().rolling(vol_days).std() * np.sqrt(365.0)
    n = sig.notna().sum(axis=1).clip(lower=1)
    w = (sig * (risk / vol).clip(upper=1.0)).div(n, axis=0).fillna(0.0)
    w.columns = [f"{x}:spot" for x in coins]
    return w.iloc[max(means):]
