"""intraday_momo, round-2 final entry: the audited primary.py under the lab-wide liquidity rule.

Nothing is re-tuned. Differences from primary.py, all from the closed round-2 list:
  1. a coin's target is non-zero only while lab.tools.tradable is True for it at the decision time
     (when it stops being tradable the target goes to zero);
  2. eight settings are exposed for the judge; each default is the audited value;
  3. fixed coin order (lab.config.MAJORS, as before); no ranking, so no ties; no randomness, no files.

Each exposed number is the middle (or the base) of an averaged group of the audited entry:
  start_min       session starts  (s - 90, s, s + 90) minutes after 00:00 UTC
  m_breakout      band multipliers (m - 0.5, m, m + 0.5)
  noise_look      sessions behind the "usual move"
  fall_window_min return windows  (w, 3w) minutes
  m_rebound       fall multipliers (m - 1, m, m + 1)
  hold_min        holding times   (h // 3, h, 2h) minutes
  trend_days      a coin must have closed above its mean of this many days
  vol_days        days of daily volatility behind the size of a fall
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

from _core import BAR_NS, BREAKOUT, Data, breakout_states, rebound_states, target, to_weights
from lab.data import from_ns
from lab.tools import tradable

RISK_BREAKOUT = 0.0066      # as audited: account risk per coin and day of each rule
RISK_REBOUND = 0.0066

PARAMS = {"trend_days": 50, "start_min": 810, "m_breakout": 2.0, "noise_look": 14,
          "fall_window_min": 240, "m_rebound": 4.0, "hold_min": 720, "vol_days": 90}
NEIGHBOURS = {"trend_days": [30, 75], "start_min": [630, 990], "m_breakout": [1.5, 2.5], "noise_look": [10, 20],
              "fall_window_min": [180, 360], "m_rebound": [3.0, 5.0], "hold_min": [480, 1080], "vol_days": [60, 120]}

META = {"family": "intraday_momo", "name": "final",
        "desc": "audited primary (long-only intraday band breakout + buy-the-sharp-fall rebound, majors, coin above "
                "50d mean), a coin only while tradable",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    unknown = set(overrides) - set(PARAMS)
    if unknown:
        raise TypeError(f"unknown settings: {sorted(unknown)}")
    p = {**PARAMS, **overrides}
    s, mb, w, mr, h = p["start_min"], p["m_breakout"], p["fall_window_min"], p["m_rebound"], p["hold_min"]

    D = Data(ctx)
    breakout = breakout_states(D, p["trend_days"], starts=(s - 90, s, s + 90), ms=(mb - 0.5, mb, mb + 0.5),
                               everys=BREAKOUT["everys"], look=p["noise_look"])
    rebound = rebound_states(D, p["trend_days"], windows=(w, 3 * w), ms=(mr - 1.0, mr, mr + 1.0),
                             holds=(h // 3, h, 2 * h), vol_days=p["vol_days"])
    P = (target(D, breakout, RISK_BREAKOUT, 0.4 * RISK_BREAKOUT / 0.01)
         + target(D, rebound, RISK_REBOUND, 0.4 * RISK_REBOUND / 0.01))

    decided = from_ns(D.ts + BAR_NS)                                   # the moment each bar's target is known
    ok = tradable(ctx).reindex(decided, method="ffill", fill_value=False)[D.coins].to_numpy(bool)
    return to_weights(D, np.where(ok, P, 0.0))
