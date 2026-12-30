"""The "Fed and liquidity" score, 0..1: the plain mean of three yes/no questions, each asked over every
look-back of `lookbacks` (calendar days), on publication-time data only (see _signals.py):
  no_hike      the Fed funds rate is not higher than n days ago
  netliq_up    Fed balance sheet - Treasury account - reverse repo is higher than n days ago
  m2_growth_up M2 growth year on year is higher than n days ago
`floor` = the size left when the score is 0 (0 = flat)."""
import pandas as pd

from strategies.macro_fed._signals import signal

INPUTS = ("no_hike", "netliq_up", "m2_growth_up")


def dial(ctx, index, inputs, lookbacks, floor):
    days = pd.DatetimeIndex(index).floor("1D")
    parts = [signal(ctx, name, n, days).to_numpy(float) for name in inputs for n in lookbacks]
    score = sum(parts) / len(parts)
    return floor + (1.0 - floor) * score
