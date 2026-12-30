"""Learned combination on the wide universe, strictly walk-forward. Named before any result
(research/ml_combo/PREDECLARED.md): the average of a ridge regression's and a shallow random forest's forecasts
of each coin's 7-day return rank, from 28 trailing features ranked across the day's tradable coins (the
Gu-Kelly-Xiu recipe). Refit each calendar quarter on rows whose label ended at least 7 days before it. Dollar
neutral, weight by forecast rank over volatility, 5% of the account at most per coin, 5 daily tranches."""
from strategies.ml_combo import _lib as L

PARAMS = {"h": 7, "alpha": 0.1, "depth": 4, "smooth": 5, "cap": 0.05, "vol_days": 30}
NEIGHBOURS = {"h": [5, 10], "alpha": [0.03, 0.3], "depth": [3, 6], "smooth": [3, 9], "cap": [0.035, 0.075],
              "vol_days": [20, 45]}
META = {"family": "ml_combo", "name": "final", "params": PARAMS,
        "desc": "all tradable coins, market neutral: ridge + random forest on 28 trailing features, 7-day rank label, "
                "quarterly walk-forward, 5% cap a coin"}
START = "2022-01-01"


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    d = L.features(ctx.widen(), int(p["vol_days"]))
    idx, X, ok = d["c"].index, d["X"], d["ok"]
    h = int(p["h"])
    Y = L.labels(d, h, "rank")
    a, _ = L.walk_forward(X, ok, Y, idx, "ridge", p["alpha"], h, first="2021-10-01")
    b, _ = L.walk_forward(X, ok, Y, idx, "rf", (p["depth"], 0.005), h, first="2021-10-01")
    score = (L.standardise(a) + L.standardise(b)) / 2.0
    W = L.book(score, d, shape="rank", smooth=int(p["smooth"]), cap=p["cap"])
    return W.loc[W.index >= "2022-01-01"]
