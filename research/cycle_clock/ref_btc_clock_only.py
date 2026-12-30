"""Reference (not an entry): primary.py with the clock leg ONLY, same sizing and band."""
from lab.longhist import long_grid
from strategies.cycle_clock import _clock as K
import pandas as pd

META = {"family": "cycle_clock", "name": "ref_btc_clock_only", "desc": "primary with the clock leg only", "params": {}}
START = "2016-07-10"
GRID = lambda ctx: long_grid(ctx, ["btc"])


def make_weights(ctx):
    cl = K.Clock(ctx)
    c = cl.c
    clock = sum(K.template(cl, half=h) for h in (45, 90, 135)) / 3.0
    tr = K.trend(c, (20, 50, 100))
    sig = clock if "clock" == "clock" else tr.where(clock.notna())
    W = pd.DataFrame({"btc:spot": sig * K.vol_size(c, 0.6, 30, cap=1.5)}).dropna()
    return K.banded(W, 0.1)
