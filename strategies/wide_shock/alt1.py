"""wide_shock / alt1: squeeze continuation. Buy a coin that has jumped in a day on a burst of volume.

No variant is picked inside the idea: the book is the plain average of the 18 LONG squeeze variants of sweep 1
(24-hour rise above 15 / 25 / 40%; 24-hour dollars above 3 or 8 times the usual day; held 1, 3 or 7 days after it
was last true). That the long side is taken and not the short side WAS decided after the sweep.
A coin gets at most 10% of the account, the book at most 100%. Checked every hour.
"""
import numpy as np

from strategies.wide_shock import _lib as L

UPS, VOLS, HOLDS = (0.15, 0.25, 0.40), (3.0, 8.0), (24, 72, 168)

PARAMS = {"up_scale": 1.0, "vol_scale": 1.0, "hold_scale": 1.0, "cap": 0.10}
NEIGHBOURS = {"up_scale": [0.75, 1.25], "vol_scale": [0.67, 1.5], "hold_scale": [0.67, 1.5], "cap": [0.07, 0.15]}
META = {"family": "wide_shock", "name": "alt1",
        "desc": "buy a coin up 15/25/40% in 24h on 3x/8x its usual volume, hold 1/3/7 days; equal mix, long only, 10% a coin",
        "params": PARAMS}


def make_weights(ctx, universe="all", **overrides):
    par = {**PARAMS, **overrides}
    p = L.Panel(ctx, universe, free=True)
    X = np.zeros(p.C.shape)
    n = 0
    for up in UPS:
        for vm in VOLS:
            for h in HOLDS:
                X += L.squeeze_targets(p, up * par["up_scale"], vm * par["vol_scale"], 1,
                                       max(1, int(round(h * par["hold_scale"]))), cap=par["cap"])[0]
                n += 1
    return L.finish(X / n, p.ih, p.cols, p.traded)
