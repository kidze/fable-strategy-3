"""Event book: the FOMC reaction, the drift into the statement, and the short into the monthly expiry."""
from strategies.events import _core as C
from strategies.events.primary import holdings as reaction

PARAMS = {"first_mins": (15, 30, 60), "hold_h": 72, "expiry_hours": 4, "pre_hours": 12}
NEIGHBOURS = {"first_mins": [(10, 15, 30), (30, 60, 120)], "hold_h": [48, 96],
              "expiry_hours": [2, 6], "pre_hours": [8, 24]}

META = {"family": "events", "name": "alt2",
        "desc": "primary (gross 1) + short BTC/ETH 4 hours before the monthly expiry (gross 2) + long BTC/ETH "
                "12 hours before each scheduled FOMC statement until 10 minutes before it (gross 0.5)",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    h = reaction(ctx, p["first_mins"], p["hold_h"])
    h += C.sleeve_expiry(ctx, hours=p["expiry_hours"], universe="btc_eth", size=2.0)
    h += C.sleeve_pre_fomc(ctx, hours=p["pre_hours"], universe="btc_eth", size=0.5)
    return C.build(ctx, h)
