"""The plain trend book (perps, long and short) sized by the Fed-and-liquidity score (_gate.py), both sides."""
from strategies._baselines import trend_plain
from strategies.macro_fed._gate import INPUTS, dial

PARAMS = {"inputs": INPUTS, "lookbacks": (63, 126), "floor": 0.0}
NEIGHBOURS = {"lookbacks": [(42, 90), (90, 180)], "floor": [0.25, 0.5],
              "inputs": [("no_hike", "netliq_up"), ("no_hike", "m2_growth_up"), ("netliq_up", "m2_growth_up")]}
META = {"family": "macro_fed", "name": "alt1",
        "desc": "trend_plain (7 majors perps long/short) x score of: Fed not hiking, net liquidity up, M2 growth up (63/126d)",
        "params": {"inputs": list(INPUTS), "lookbacks": [63, 126], "floor": 0.0}}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    w = trend_plain.make_weights(ctx)
    return w.mul(dial(ctx, w.index, p["inputs"], p["lookbacks"], p["floor"]), axis=0)
