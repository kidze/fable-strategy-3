"""wide_shock / final: buy a coin that has just fallen more than 30% in a day; hold one day.

The variant a blind walk-forward picked (sweep 1: chosen for 2023 and 2024 from the years before; its 12-hour
sister for 2022). It is also the best of the 30 capitulation variants on the full window, so its past figures
are flattered: their plain average (scratch/wide_shock/capit_average.py) has much less.

Every hour, every tradable coin of the wide universe: if the 24-hour return is below -30% the coin is held,
until 24 hours after that was last true. Long only. 10% of the account per coin at size 1, at most 100%.
A live position is re-sent once a day (00:00 UTC), which restores the cap.
"""
from strategies.wide_shock import _lib as L

PARAMS = {"fall": 0.30, "window_h": 24, "hold_h": 24, "cap": 0.10, "check_h": 1}
NEIGHBOURS = {"fall": [0.225, 0.40], "window_h": [18, 30], "hold_h": [16, 36], "cap": [0.07, 0.15], "check_h": [2, 4]}
META = {"family": "wide_shock", "name": "final",
        "desc": "buy any liquid coin down more than 30% in 24h, hold 24h after the last such hour; long only, 10% a coin",
        "params": PARAMS}


def make_weights(ctx, universe="all", **overrides):
    par = {**PARAMS, **overrides}
    p = L.Panel(ctx, universe, free=True)
    X, index, traded = L.crash_targets(p, "coin", (par["fall"],), par["hold_h"], window_h=par["window_h"],
                                       check_h=par["check_h"], cap=par["cap"])
    return L.finish(X, index, p.cols, traded)
