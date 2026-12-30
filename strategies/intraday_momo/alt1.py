import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _core import Data, breakout_states, target, to_weights

RISK = 0.0070

META = {"family": "intraday_momo", "name": "alt1",
        "desc": "momentum only: long when price breaks above the day's usual noise band, sell at session end; coin above 50d mean",
        "params": {"risk": RISK, "trend_days": 50, "starts_utc_min": [720, 810, 900], "m": [1.5, 2.0, 2.5],
                   "check_every_min": [30, 60, 240], "noise_look_sessions": 14}}


def make_weights(ctx):
    D = Data(ctx)
    return to_weights(D, target(D, breakout_states(D), RISK, 0.4 * RISK / 0.01))
