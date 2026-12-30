"""Universe B: the seven majors with price, funding, positioning, on-chain and macro inputs. The same two
learners as final.py, pooled over the coins, forecasting each coin's own 7-day return over its volatility (market
timing, not coin against coin). Quarterly walk-forward. Long and short, 20% cap a coin, 5 daily tranches."""
from strategies.ml_combo import _lib as L

PARAMS = {"h": 7, "alpha": 0.1, "depth": 4, "smooth": 5, "cap": 0.20}
NEIGHBOURS = {"h": [5, 10], "alpha": [0.03, 0.3], "depth": [3, 6], "smooth": [3, 9], "cap": [0.14, 0.3]}
META = {"family": "ml_combo", "name": "alt2", "params": PARAMS,
        "desc": "seven majors, time series: ridge + random forest on 26 price/funding/positioning/on-chain/macro "
                "features, quarterly walk-forward, long and short"}
START = "2022-01-01"


def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    d = L.majors_features(ctx)
    idx, X, ok = d["c"].index, d["X"], d["ok"]
    h = int(p["h"])
    Y = L.majors_labels(d, h)
    a, _ = L.walk_forward(X, ok, Y, idx, "ridge", p["alpha"], h)
    b, _ = L.walk_forward(X, ok, Y, idx, "rf", (p["depth"], 0.005), h)
    W = L.majors_book((a + b) / 2.0, d, "trail", mode="ls", smooth=int(p["smooth"]), cap=p["cap"])
    return W.loc[W.index >= "2022-01-01"]
