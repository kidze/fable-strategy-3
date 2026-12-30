"""FOMC reaction, final entry: after a scheduled Fed statement, follow Bitcoin's first move for about three days.

The rule is the audited primary.py, every setting unchanged. The one addition is the lab-wide liquidity rule
(lab.tools.tradable): a coin gets a target only while it is tradable at the decision time. Meetings and release
moments come from ctx.ext (known one minute after the statement). Nothing here depends on where the data ends.
"""
from lab.tools import tradable
from strategies.events import _core as C

COINS = ["btc", "eth"]                        # the only coins this rule holds, in a fixed order

PARAMS = {"first_mins": (15, 30, 60), "hold_h": 72}
NEIGHBOURS = {"first_mins": [(10, 15, 30), (30, 60, 120)], "hold_h": [48, 96]}

META = {"family": "events", "name": "final",
        "desc": "after each scheduled FOMC statement hold BTC and ETH (half each) in the direction of BTC's first "
                "15/30/60 minutes (three equal parts), each part closed after 48/72/96 hours (three equal parts); "
                "a coin only while the lab's liquidity rule allows it",
        "params": PARAMS}


def holdings(ctx, first_mins, hold_h):
    out = []
    n = len(first_mins) * 3
    for f in first_mins:
        for h in (hold_h - 24, hold_h, hold_h + 24):
            out += C.sleeve_reaction(ctx, first_min=f, hold_h=h, universe="btc_eth", sign_from="btc", size=1.0 / n)
    return out


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    W = C.build(ctx, holdings(ctx, p["first_mins"], p["hold_h"]))

    # liquidity rule: a row is added where a coin's status flips, so a held target drops to zero at that moment
    ok = tradable(ctx)[COINS]
    flips = ok.index[ok.ne(ok.shift(fill_value=False)).any(axis=1)]
    flips = flips[(flips > W.index[0]) & (flips <= ctx.end)]
    if len(flips):
        W = W.reindex(W.index.union(flips), method="ffill")
    gate = ok.reindex(W.index, method="ffill").fillna(False).astype(bool)
    W[COINS] = W[COINS].where(gate, 0.0)
    return W
