import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _core import Data, breakout_states, rebound_states, target, to_weights

RISK_BREAKOUT = 0.0066      # account risk per coin and day of each rule (set for a ~25% in-bar worst drop)
RISK_REBOUND = 0.0066

META = {"family": "intraday_momo", "name": "primary",
        "desc": "one account: long-only intraday band breakout (momentum) + buy-the-sharp-fall rebound, majors, coin above 50d mean",
        "params": {"risk_breakout": RISK_BREAKOUT, "risk_rebound": RISK_REBOUND, "trend_days": 50,
                   "breakout": "starts 12:00/13:30/15:00 UTC, m 1.5/2/2.5, every 30/60/240 min, look 14, exit session end",
                   "rebound": "W 4h/12h, m 3/4/5 x 90d vol, hold 4h/12h/24h"}}


def make_weights(ctx):
    D = Data(ctx)
    P = (target(D, breakout_states(D), RISK_BREAKOUT, 0.4 * RISK_BREAKOUT / 0.01)
         + target(D, rebound_states(D), RISK_REBOUND, 0.4 * RISK_REBOUND / 0.01))
    return to_weights(D, P)
