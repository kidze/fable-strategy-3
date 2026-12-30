"""7 majors long/flat plain trend (20/50/100-day) on perps, sized by the Fed-and-liquidity score (_gate.py).
Perps, not spot: the same rule on spot fails the order-size mark (switching seven coins at once is too big
for the spot books); on perps it passes and pays funding instead."""
import pandas as pd

from lab.config import MAJORS
from strategies.macro_fed._gate import INPUTS, dial
from strategies.macro_fed._trend import long_trend

PARAMS = {"inputs": INPUTS, "lookbacks": (63, 126), "floor": 0.0}
NEIGHBOURS = {"lookbacks": [(42, 90), (90, 180)], "floor": [0.25, 0.5],
              "inputs": [("no_hike", "netliq_up"), ("no_hike", "m2_growth_up"), ("netliq_up", "m2_growth_up")]}
META = {"family": "macro_fed", "name": "primary",
        "desc": "7 majors perp long/flat trend (sign vs 20/50/100d mean) x score of: Fed not hiking, net liquidity up, M2 growth up (63/126d)",
        "params": {"inputs": list(INPUTS), "lookbacks": [63, 126], "floor": 0.0}}
FIRST = pd.Timestamp("2020-09-25", tz="UTC")


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = long_trend(ctx, MAJORS)
    w.index = w.index + pd.Timedelta("5min")          # the daily candle is published a few minutes after 00:00
    w = w.loc[(w.index >= FIRST) & (w.index <= ctx.end)]
    w.columns = [c.split(":")[0] for c in w.columns]  # the perpetual, long only
    return w.mul(dial(ctx, w.index, p["inputs"], p["lookbacks"], p["floor"]), axis=0)
