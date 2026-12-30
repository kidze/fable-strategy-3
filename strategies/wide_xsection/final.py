"""Every published cross-sectional factor at once, equal weights: the book with no factor picked.

Once a day at 00:00 UTC, over every coin the liquidity rule allows that day: seven factor books (momentum,
short-term reversal, funding carry, low volatility, low beta, small traded dollars, small recent jumps), each the
average of its published look-backs, all with the same share. The held book is the average of the last 7 daily
books (a coin's position at most 5% x min(1, median daily dollars / 250 million), the same execution
rule as alt1.py); its BTC beta (60 days) is then taken out with a BTC position (the low-beta factor is defined that way).
"""
from strategies.wide_xsection import _lib as L

PARAMS = {"look_scale": 1.0, "smooth": 7, "cap": 0.05, "vol_days": 30, "beta_days": 60,
          "liq_full": 250e6}
NEIGHBOURS = {"look_scale": [0.7, 1.5], "smooth": [4, 11], "cap": [0.035, 0.075], "vol_days": [20, 45],
              "beta_days": [40, 90], "liq_full": [170e6, 375e6]}
META = {"family": "wide_xsection", "name": "final",
        "desc": "all tradable coins: seven published factors in equal shares (momentum, reversal, carry, low vol, "
                "low beta, size, MAX), BTC-beta neutral, daily, 7-day tranches, 5% cap a coin scaled down below 250M dollars",
        "params": PARAMS}


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    d = L.Panel.from_ctx(ctx, int(p["vol_days"]))
    el = L.universe(d, universe)
    cap, side = (5 * p["cap"], 2) if universe == "majors" else (p["cap"], L.MIN_SIDE)
    W = 0.0
    for family, looks in L.LOOKS.items():
        ls = tuple(max(1, int(round(n * p["look_scale"]))) for n in looks)
        W = W + L.family_book(d, family, el, looks=ls, cap=cap, min_side=side)
    W = L.liquidity_limit(L.smooth(W / len(L.LOOKS), int(p["smooth"]), el), d, cap, p["liq_full"])
    return L.finish(L.beta_hedge(W, d, int(p["beta_days"])))
