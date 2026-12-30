import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _core import Data, rebound_states, target, to_weights

RISK = 0.0095

META = {"family": "intraday_momo", "name": "alt2",
        "desc": "rebound only: buy a coin after a 4h/12h fall beyond 3-5 usual moves, hold 4-24h; coin above 50d mean",
        "params": {"risk": RISK, "trend_days": 50, "windows_min": [240, 720], "m": [3, 4, 5],
                   "hold_min": [240, 720, 1440], "vol_days": 90}}


def make_weights(ctx):
    D = Data(ctx)
    return to_weights(D, target(D, rebound_states(D), RISK, 0.4 * RISK / 0.01))
