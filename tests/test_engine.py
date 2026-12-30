"""Money formula by hand, plus an independent slow replay. Run:  python -m pytest -q tests"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lab.data import from_ns
from lab.engine import simulate

BAR = 300 * 10**9
T0 = int(pd.Timestamp("2024-01-01", tz="UTC").value)


def make_grid(opens, closes, highs=None, lows=None, funding=None, coins=("x",), valid=None):
    o = np.atleast_2d(np.array(opens, dtype=float))
    c = np.atleast_2d(np.array(closes, dtype=float))
    if o.shape[0] == 1 and len(coins) == 1:
        o, c = o.T, c.T
    n = o.shape[0]
    h = np.maximum(o, c) if highs is None else np.array(highs, dtype=float).reshape(n, -1)
    l = np.minimum(o, c) if lows is None else np.array(lows, dtype=float).reshape(n, -1)
    f = np.zeros_like(c) if funding is None else np.array(funding, dtype=float).reshape(n, -1)
    v = np.ones_like(c) if valid is None else np.array(valid, dtype=float).reshape(n, -1)
    return {"ts": T0 + BAR * np.arange(n, dtype=np.int64), "bar_ns": BAR, "coins": list(coins),
            "open": o, "close": c, "high": h, "low": l, "funding": f, "valid": v}


def at(i):
    """Timestamp of the OPEN of bar i (= the close of bar i-1)."""
    return from_ns([T0 + BAR * i])[0]


def W(rows, cols=("x",)):
    idx = pd.DatetimeIndex([at(i) for i, _ in rows])
    return pd.DataFrame([r for _, r in rows], index=idx, columns=list(cols), dtype=float)


def run(w, g, **kw):
    kw.setdefault("delay", 0)
    kw.setdefault("cost_bps", 10.0)
    kw.setdefault("eq0", 1000.0)
    kw.setdefault("min_trade", 0.0)
    kw.setdefault("start", at(0))
    return simulate(w, grid=g, **kw)


def test_long_win_by_hand():
    g = make_grid([100, 100, 110, 121], [100, 110, 121, 121])
    r = run(W([(1, [1.0])]), g)
    # fill at open of bar 1 = 100: 10 units, cost 1000 * 10bp = 1 -> cash -1
    assert r.equity.iloc[0] == pytest.approx(1000.0)
    assert r.equity.iloc[1] == pytest.approx(-1 + 10 * 110)
    assert r.equity.iloc[3] == pytest.approx(-1 + 10 * 121)


def test_short_loss_and_win_by_hand():
    g = make_grid([100, 100, 110, 50], [100, 110, 50, 50])
    r = run(W([(1, [-1.0])]), g)
    # short 10 units at 100: cash 1000 + 1000 - 1 = 1999
    assert r.equity.iloc[1] == pytest.approx(1999 - 10 * 110)     # price +10% -> -10.1%
    assert r.equity.iloc[3] == pytest.approx(1999 - 10 * 50)      # price -50% -> +49.9%, NOT +100%


def test_short_is_not_entry_over_exit():
    g = make_grid([100, 100, 25], [100, 100, 25])
    r = run(W([(1, [-1.0])]), g, cost_bps=0.0)
    assert r.equity.iloc[-1] == pytest.approx(1750.0)             # +75%, the wrong formula gives +300%


def test_open_position_is_marked_at_the_end():
    g = make_grid([100, 100, 90, 80], [100, 90, 80, 70])
    r = run(W([(1, [1.0])]), g, cost_bps=0.0)
    assert r.equity.iloc[-1] == pytest.approx(700.0)              # still open: the loss is in the account
    assert r.stats["mdd"] == pytest.approx(-0.30)


def test_funding_long_pays_short_receives():
    f = [0, 0, 0.001, 0]
    g = make_grid([100, 100, 120, 120], [100, 120, 120, 120], funding=f)
    long = run(W([(1, [1.0])]), g, cost_bps=0.0)
    short = run(W([(1, [-1.0])]), g, cost_bps=0.0)
    assert long.equity.iloc[-1] == pytest.approx(10 * 120 - 10 * 120 * 0.001)
    assert short.equity.iloc[-1] == pytest.approx(2000 - 10 * 120 + 10 * 120 * 0.001)
    assert long.by_instrument.loc["x", "pnl_funding"] == pytest.approx(-1.2)


def test_funding_is_charged_on_the_position_held_before_the_fill():
    f = [0, 0.01, 0, 0]
    g = make_grid([100, 100, 100, 100], [100, 100, 100, 100], funding=f)
    r = run(W([(1, [1.0])]), g, cost_bps=0.0)        # opens AT the settlement bar: holds nothing before it
    assert r.equity.iloc[-1] == pytest.approx(1000.0)
    r2 = run(W([(0, [1.0]), (1, [0.0])]), g, cost_bps=0.0)   # held into the settlement, closed at its open
    assert r2.equity.iloc[-1] == pytest.approx(1000.0 - 10.0)


def test_spot_has_no_funding_and_cannot_short():
    f = [0, 0, 0.001, 0]
    g = make_grid([100, 100, 120, 120], [100, 120, 120, 120], funding=f)
    r = run(W([(1, [1.0])], cols=("x:spot",)), g, cost_bps=0.0)
    assert r.equity.iloc[-1] == pytest.approx(1200.0)
    with pytest.raises(ValueError):
        run(W([(1, [-1.0])], cols=("x:spot",)), g)


def test_delay_moves_the_fill():
    g = make_grid([100, 100, 110, 120], [100, 110, 120, 120])
    r0 = run(W([(1, [1.0])]), g, cost_bps=0.0, delay=0)
    r1 = run(W([(1, [1.0])]), g, cost_bps=0.0, delay=1)
    assert r0.equity.iloc[-1] == pytest.approx(1200.0)
    assert r1.equity.iloc[-1] == pytest.approx(1000.0 / 110 * 120)


def test_small_orders_are_skipped_but_a_close_is_sent():
    g = make_grid([100, 100, 101, 101, 101], [100, 101, 101, 101, 101])
    w = W([(1, [1.0]), (2, [1.0]), (3, [0.0])])
    r = run(w, g, cost_bps=0.0, min_trade=0.05)
    assert r.stats["orders"] == 2                    # open and close; the 1% drift is not traded
    assert r.equity.iloc[-1] == pytest.approx(1010.0)
    tiny = run(W([(1, [0.01])]), g, cost_bps=0.0, min_trade=0.05)
    assert tiny.stats["orders"] == 0


def test_gross_cap_scales_targets():
    g = make_grid([[100, 50]] * 3, [[100, 50]] * 3, coins=("x", "y"))
    r = run(W([(1, [2.0, 2.0])], cols=("x", "y")), g, cost_bps=0.0, max_gross=3.0)
    assert r.gross.iloc[-1] == pytest.approx(3.0)
    assert r.stats["capped_decisions"] == 1


def test_nan_leaves_the_position_alone():
    g = make_grid([[100, 50]] * 4, [[100, 50]] * 4, coins=("x", "y"))
    w = W([(1, [0.5, 0.5]), (2, [np.nan, 0.0])], cols=("x", "y"))
    r = run(w, g, cost_bps=0.0)
    assert r.gross.iloc[-1] == pytest.approx(0.5)


def test_standing_target_is_carried_into_a_later_window():
    g = make_grid([100, 100, 100, 110, 121], [100, 100, 110, 121, 121])
    r = run(W([(1, [1.0])]), g, cost_bps=0.0, start=at(3))
    # enters at the open of bar 3 (110) with the standing target
    assert r.equity.iloc[-1] == pytest.approx(1000.0 / 110 * 121)


def test_account_dies_when_the_pessimistic_mark_hits_zero():
    g = make_grid([100, 100, 100, 100], [100, 100, 100, 100], highs=[100, 100, 140, 100], lows=[100, 100, 100, 100])
    r = run(W([(1, [-3.0])]), g, cost_bps=0.0)
    assert r.stats["bust"] is True
    assert r.equity.iloc[-1] == 0.0


def test_untradable_bar_defers_nothing_and_trades_nothing():
    g = make_grid([100, 100, 100], [100, 100, 100], valid=[1, 0, 1])
    r = run(W([(1, [1.0])]), g, cost_bps=0.0)
    assert r.stats["orders"] == 0


# ----------------------------------------------------------------------------- independent slow replay
def slow_replay(w, g, delay, cost_bps, min_trade, max_gross, eq0, perp):
    """Written separately from the engine: positions in dollars-at-entry bookkeeping, event by event."""
    ts, n = g["ts"], len(g["ts"])
    names = g["coins"]
    cols = [names.index(c.replace(":spot", "")) for c in w.columns]
    fills = {}
    for t, row in zip(w.index, w.to_numpy(float)):
        i = int(np.searchsorted(ts, t.value + delay * BAR, side="left"))
        if i < n:
            cur = fills.get(i, [np.nan] * len(cols))
            fills[i] = [r if not np.isnan(r) else c for r, c in zip(row, cur)]
    qty = [0.0] * len(cols)
    entry = [0.0] * len(cols)            # average entry price
    realised = 0.0
    out = []
    for i in range(n):
        for j, cj in enumerate(cols):
            if qty[j] and perp[j] and g["funding"][i, cj]:
                realised -= qty[j] * g["open"][i, cj] * g["funding"][i, cj]
        if i in fills:
            eq = eq0 + realised + sum(q * (g["open"][i, cj] - e) for q, e, cj in zip(qty, entry, cols))
            cur_w = [q * g["open"][i, cj] / eq for q, cj in zip(qty, cols)]
            ok = [not np.isnan(t) and g["valid"][i, cj] > 0 for t, cj in zip(fills[i], cols)]
            want = [t if o else c for t, o, c in zip(fills[i], ok, cur_w)]
            tot = sum(abs(x) for x in want)
            sc = 1.0
            if tot > max_gross + 1e-12:
                fixed = sum(abs(x) for x, o in zip(want, ok) if not o)
                sc = max(0.0, (max_gross - fixed) / (tot - fixed))
            for j, cj in enumerate(cols):
                if not ok[j]:
                    continue
                p = g["open"][i, cj]
                tgt = want[j] * sc * eq / p
                d = tgt - qty[j]
                if d == 0 or (want[j] * sc != 0 and abs(d) * p < min_trade * eq):
                    continue
                realised -= abs(d) * p * cost_bps / 1e4
                realised += qty[j] * (p - entry[j])      # realise everything, re-enter at p
                qty[j], entry[j] = tgt, p
        out.append(eq0 + realised + sum(q * (g["close"][i, cj] - e) for q, e, cj in zip(qty, entry, cols)))
    return np.array(out)


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_engine_equals_slow_replay_on_random_paths(seed):
    rng = np.random.default_rng(seed)
    n, k = 400, 3
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.004, (n, k)), axis=0))
    open_ = np.vstack([close[:1], close[:-1]]) * np.exp(rng.normal(0, 0.0005, (n, k)))
    high = np.maximum(open_, close) * 1.001
    low = np.minimum(open_, close) * 0.999
    funding = np.where(rng.random((n, k)) < 0.05, rng.normal(0, 0.001, (n, k)), 0.0)
    g = {"ts": T0 + BAR * np.arange(n, dtype=np.int64), "bar_ns": BAR, "coins": ["a", "b", "c"],
         "open": open_, "close": close, "high": high, "low": low, "funding": funding, "valid": np.ones((n, k))}
    rows = sorted(rng.choice(np.arange(1, n - 3), size=60, replace=False))
    vals = rng.normal(0, 0.6, (60, k))
    vals[rng.random((60, k)) < 0.2] = np.nan
    vals[rng.random((60, k)) < 0.1] = 0.0
    w = pd.DataFrame(vals, index=pd.DatetimeIndex([at(int(i)) for i in rows]), columns=["a", "b", "c"])
    for delay in (0, 1, 2):
        r = simulate(w, grid=g, delay=delay, cost_bps=7.0, min_trade=0.01, max_gross=1.2, eq0=1000.0, start=at(0))
        ref = slow_replay(w, g, delay, 7.0, 0.01, 1.2, 1000.0, [True, True, True])
        assert np.allclose(r.equity.to_numpy(), ref, rtol=1e-10, atol=1e-7)


def test_order_log_matches_the_account():
    # asking for the order log changes nothing in the account, and lists exactly the orders counted
    import numpy as np
    import pandas as pd
    from lab.data import Ctx
    from lab.engine import simulate
    ctx = Ctx("dev")
    idx = pd.date_range("2024-01-01", "2024-03-01", freq="1D", tz="UTC")
    W = pd.DataFrame({"btc": np.where(np.arange(len(idx)) % 2 == 0, 0.5, -0.25), "eth:spot": 0.3}, index=idx)
    a = simulate(W, ctx)
    b = simulate(W, ctx, orders=True)
    assert np.array_equal(a.equity.to_numpy(), b.equity.to_numpy(), equal_nan=True)
    assert a.orders is None and len(b.orders) == b.stats["orders"] > 50
    assert set(b.orders["instrument"]) == {"btc", "eth:spot"}
    assert (b.orders["share"] > 0).all() and not b.orders["carried_in"].any()
    assert abs(b.orders["share"].iloc[0] - 0.5) < 1e-9          # the first order opens half the account in BTC


def test_position_in_a_delisted_coin_is_settled_at_its_last_close():
    # the coin's data ends while the account still holds it: the position is paid out at the last close
    import numpy as np
    import pandas as pd
    import pytest
    from lab import config as cfg
    from lab.engine import daily_grid, simulate
    idx = pd.date_range("2024-01-02", periods=10, freq="1D", tz="UTC")
    close = pd.DataFrame({"aaa": [10, 11, 12, 13, 14, np.nan, np.nan, np.nan, np.nan, np.nan],
                          "bbb": [5.0] * 10}, index=idx)
    W = pd.DataFrame({"aaa": [1.0], "bbb": [0.0]}, index=[idx[0]])        # bought once, never sold
    r = simulate(W, grid=daily_grid(close), delay=0, cost_bps=0.0)
    assert not r.equity.isna().any()
    assert r.equity.iloc[-1] == pytest.approx(cfg.START_EQUITY * 1.4)
    assert r.equity.iloc[4] == pytest.approx(cfg.START_EQUITY * 1.4)     # nothing happens after the payout
    assert float(r.gross.iloc[-1]) == 0.0
