"""Sweep 8: pairs and ratios as trend.  Sweep 9: the same ratios as mean reversion."""
from common import *

low_priority()
d = D()
lc, c = d.lc, d.c
ALTS = [x for x in c.columns if x != "btc"]

# daily-clock ratios rebuilt every 4 hours: N-day windows are N*6 bars of 4h closes
PAIRS = {"eth_btc": ("eth", "btc"), "sol_eth": ("sol", "eth"), "sol_btc": ("sol", "btc"), "bnb_btc": ("bnb", "btc"),
         "xrp_btc": ("xrp", "btc"), "ada_btc": ("ada", "btc"), "doge_btc": ("doge", "btc"), "alts_btc": (None, "btc")}

r4 = c.pct_change(fill_method=None)
alt_idx = np.log1p(r4[ALTS].mean(axis=1).fillna(0.0)).cumsum()     # equal-weight alt basket, rebalanced every bar


def ratio(pair):
    a, b = PAIRS[pair]
    x = alt_idx if a is None else lc[a]
    return (x - lc[b]).where(lc[b].notna())


def weights(pair, sig):
    """sig in [-1, 1]: long the numerator 0.5, short the denominator 0.5 (times sig)."""
    a, b = PAIRS[pair]
    w = pd.DataFrame(0.0, index=c.index, columns=c.columns)
    sig = sig.fillna(0.0)
    if a is None:
        live = c[ALTS].notna()
        share = live.astype(float).div(live.sum(axis=1).clip(lower=1), axis=0)
        w[ALTS] = share.mul(0.5 * sig, axis=0)
    else:
        w[a] = (0.5 * sig).where(c[a].notna(), 0.0)
    w[b] = w[b] - 0.5 * sig
    return w


vs = []
for pair in PAIRS:
    x = ratio(pair)
    for N in (2, 5, 10, 20, 50, 100, 200):
        n = N * BPD
        sig = np.sign(x - x.rolling(n, min_periods=min(n, 180)).mean())
        for K, hold in ((6, "1d"),):
            vs.append(({"pair": pair, "N": str(N), "hold": hold}, tranche(weights(pair, sig), K)))
    sig = sum(np.sign(x - x.rolling(N * BPD, min_periods=min(N * BPD, 180)).mean()) for N in (10, 20, 50, 100)) / 4
    vs.append(({"pair": pair, "N": "mix10_100", "hold": "1d"}, tranche(weights(pair, sig), 6)))
t, wf, cur = sweep(d, "ratio_trend", vs,
                   what="8 ratios (ETH/BTC SOL/ETH SOL BNB XRP ADA DOGE /BTC, alt basket/BTC): long ratio above its N-day mean, short below")
print(brief("ratio_trend", t, wf, ["pair", "N"]))

vs = []
for pair in PAIRS:
    x = ratio(pair)
    for N in (2, 5, 10, 20, 50, 100):
        n = N * BPD
        z = (x - x.rolling(n, min_periods=min(n, 180)).mean()) / x.rolling(n, min_periods=min(n, 180)).std()
        # continuous fade
        vs.append(({"pair": pair, "N": N, "rule": "fade"}, tranche(weights(pair, -(z / 2).clip(-1, 1)), 6)))
        # enter beyond 2 standard deviations, leave at the mean
        state = pd.Series(np.nan, index=z.index)
        state[z > 2] = -1.0
        state[z < -2] = 1.0
        cross = (z * z.shift(1)) <= 0
        state[cross & state.isna()] = 0.0
        state = state.ffill().fillna(0.0)
        vs.append(({"pair": pair, "N": N, "rule": "2sd"}, weights(pair, state)))
t, wf, cur = sweep(d, "ratio_reversion", vs,
                   what="the same 8 ratios faded: against the N-day z-score (continuous, or enter at 2 sd and leave at the mean)")
print(brief("ratio_reversion", t, wf, ["pair", "N", "rule"]))
