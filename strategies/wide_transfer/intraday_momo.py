"""Twin of strategies/intraday_momo/final.py on the wide universe (a measurement; never a finalist).

Same two rules and settings. The final's size per coin has no explicit 1/7: its account risk of 0.0066 per coin
(and the cap tied to it) was set for seven coins, so here it is multiplied by 7 / number of coins tradable at the
decision time (fixed at a member's entry, as the final fixes its size). The rules are computed coin by coin, which
is what the final's column-wise code does, so that the wide store never needs gigabytes at once.
"""
import numpy as np
import pandas as pd

from lab import config as cfg
from lab.data import from_ns, to_ns
from strategies.intraday_momo._core import BAR_NS, BREAKOUT, Data, breakout_states, rebound_states
from strategies.intraday_momo.final import NEIGHBOURS, PARAMS, RISK_BREAKOUT, RISK_REBOUND
from strategies.wide_transfer._common import universe as uni

META = {"family": "wide_transfer", "name": "intraday_momo",
        "desc": "intraday_momo/final, same settings, on every liquid coin, per-coin risk x 7/N",
        "params": PARAMS}
CHUNK = 40


def _target(D, states, risk, coin_cap, factor):
    """_core.target with the size of a member multiplied by `factor` of its entry bar."""
    states = list(states)
    n_m = len(states)
    size = np.nan_to_num(np.minimum(coin_cap, risk / D.daily_vol(30))) / n_m
    size = size * factor[:, None]
    P = np.zeros(D.C.shape)
    for s in states:
        first = s & ~np.vstack([np.zeros((1, s.shape[1]), bool), s[:-1]])
        held = np.where(first, size, np.nan)
        held = pd.DataFrame(held).ffill().to_numpy()
        P += np.where(s, np.nan_to_num(held), 0.0)
    return P


def make_weights(ctx, universe="all", **overrides):
    p = {**PARAMS, **overrides}
    s, mb, fw, mr, h = p["start_min"], p["m_breakout"], p["fall_window_min"], p["m_rebound"], p["hold_min"]
    w, coins, ok_days = uni(ctx, universe)
    g = w.grid()
    ts = g["ts"]
    n_bars = len(ts)
    decided = ts + BAR_NS
    day = np.searchsorted(to_ns(ok_days.index), decided, side="right") - 1
    ok_mat = ok_days.to_numpy(bool)
    if universe == "majors":
        factor = np.ones(n_bars)
    else:
        n_day = np.clip(ok_mat.sum(axis=1), 1, None)
        factor = len(cfg.MAJORS) / np.where(day >= 0, n_day[np.maximum(day, 0)], 1)

    # hours without a traded dollar (halts): no order there for a coin outside the 7
    dv = w.traded_dollars("1h")
    hour = np.searchsorted(to_ns(dv.index), decided, side="right") - 1

    events = []
    for a in range(0, len(coins), CHUNK):
        part = coins[a:a + CHUNK]
        j = [w.coins.index(c) for c in part]
        O, C = np.asarray(g["open"][:, j]), np.asarray(g["close"][:, j])
        for k, coin in enumerate(part):
            D = Data.__new__(Data)
            D.coins, D.ts, D.n, D.O, D.C = [coin], ts, n_bars, O[:, k:k + 1], C[:, k:k + 1]
            ok = np.where(day >= 0, ok_mat[np.maximum(day, 0), a + k], False)
            if not ok.any():
                continue
            breakout = breakout_states(D, p["trend_days"], starts=(s - 90, s, s + 90), ms=(mb - 0.5, mb, mb + 0.5),
                                       everys=BREAKOUT["everys"], look=p["noise_look"])
            rebound = rebound_states(D, p["trend_days"], windows=(fw, 3 * fw), ms=(mr - 1.0, mr, mr + 1.0),
                                     holds=(h // 3, h, 2 * h), vol_days=p["vol_days"])
            P = (_target(D, breakout, RISK_BREAKOUT, 0.4 * RISK_BREAKOUT / 0.01, factor)
                 + _target(D, rebound, RISK_REBOUND, 0.4 * RISK_REBOUND / 0.01, factor))[:, 0]
            P = np.where(ok, P, 0.0)
            prev = np.concatenate([[0.0], P[:-1]])
            rows = np.flatnonzero(np.abs(P - prev) > 1e-9)
            val = np.where(np.abs(P[rows]) < 1e-9, 0.0, P[rows])
            if coin not in cfg.MAJORS and len(rows):
                h_dv = dv[coin].to_numpy()
                halted = (hour[rows] >= 0) & (h_dv[np.maximum(hour[rows], 0)] == 0.0)
                rows, val = rows[~halted], val[~halted]
            events.append((a + k, rows, val))
        del O, C

    all_rows = np.unique(np.concatenate([e[1] for e in events]))
    W = np.full((len(all_rows), len(coins)), np.nan)
    for col, rows, val in events:
        W[np.searchsorted(all_rows, rows), col] = val
    return pd.DataFrame(W, index=from_ns(ts[all_rows] + BAR_NS), columns=coins, copy=False)
