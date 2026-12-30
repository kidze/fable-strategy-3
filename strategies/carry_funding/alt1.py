"""Funding alone across the seven majors, dollar neutral (perpetuals).

The funding half of primary.py with nothing added: once a day at 01:00 UTC rank the coins by trailing
funding (averaged over several look-backs), long the low payers and short the high payers, 1/volatility
inside each side, gross shrinking when volatility is high, target averaged over the last 3 days.
"""
from pathlib import Path
import importlib.util

_spec = importlib.util.spec_from_file_location("carry_funding_primary", Path(__file__).with_name("primary.py"))
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)

PARAMS = {"fund_days": (1, 3, 7, 14), "smooth": 3, "vol_days": 30, "vol_ref": 0.8, "hour": 1}
NEIGHBOURS = {"fund_days": [(1, 3, 7), (3, 7, 14, 30)], "smooth": [1, 5], "vol_days": [20, 45],
              "hour": [9, 17]}
META = {"family": "carry_funding", "name": "alt1",
        "desc": "7 majors, dollar neutral rank book: long low-funding, short high-funding coins, daily",
        "params": PARAMS}


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    return _base.make_weights(ctx, mix=1.0, **p)
