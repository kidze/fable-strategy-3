"""The same features with NO learning: the equal-weight mean of the ranked features, each with a sign taken from
the published literature and written down before any result (research/ml_combo/PREDECLARED.md). Same book as
final.py: dollar neutral, rank over volatility, 5% cap a coin, 5 daily tranches. Judged from 2022 for a like
for like comparison, although it needs no training."""
import numpy as np

from strategies.ml_combo import _lib as L

PARAMS = {"smooth": 5, "cap": 0.05, "vol_days": 30}
NEIGHBOURS = {"smooth": [3, 9], "cap": [0.035, 0.075], "vol_days": [20, 45]}
META = {"family": "ml_combo", "name": "alt1", "params": PARAMS,
        "desc": "all tradable coins, market neutral: equal-weight mean of 18 signed features, no learning, 5% cap"}
START = "2022-01-01"


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    d = L.features(ctx.widen(), int(p["vol_days"]))
    sign = np.array([L.SIGNS.get(f, 0) for f in L.FEATS], dtype=np.float32)
    score = (d["X"] * sign).sum(axis=2) / len(L.SIGNS)
    score = np.where(d["ok"].to_numpy(), score, np.nan)
    W = L.book(score, d, shape="rank", smooth=int(p["smooth"]), cap=p["cap"])
    return W.loc[W.index >= "2022-01-01"]
