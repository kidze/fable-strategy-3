"""FOMC reaction: after a scheduled Fed statement, follow Bitcoin's first move for about three days."""
from strategies.events import _core as C

PARAMS = {"first_mins": (15, 30, 60), "hold_h": 72}
NEIGHBOURS = {"first_mins": [(10, 15, 30), (30, 60, 120)], "hold_h": [48, 96]}

META = {"family": "events", "name": "primary",
        "desc": "after each scheduled FOMC statement hold BTC and ETH (half each) in the direction of BTC's first "
                "15/30/60 minutes (three equal parts), each part closed after 48/72/96 hours (three equal parts)",
        "params": PARAMS}


def holdings(ctx, first_mins, hold_h, size=1.0):
    out = []
    n = len(first_mins) * 3
    for f in first_mins:
        for h in (hold_h - 24, hold_h, hold_h + 24):
            out += C.sleeve_reaction(ctx, first_min=f, hold_h=h, universe="btc_eth", sign_from="btc", size=size / n)
    return out


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    return C.build(ctx, holdings(ctx, p["first_mins"], p["hold_h"]))
