"""Expiry short: short the majors in the hours before the monthly options / futures expiry."""
from strategies.events import _core as C

PARAMS = {"hours": 4}
NEIGHBOURS = {"hours": [2, 6]}

META = {"family": "events", "name": "alt1",
        "desc": "short BTC and ETH (half each, gross 1) from 4 hours before the last-Friday 08:00 UTC expiry "
                "until the expiry",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    return C.build(ctx, C.sleeve_expiry(ctx, hours=p["hours"], universe="btc_eth"))
