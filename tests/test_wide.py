"""The wide universe store (data/panels_wide). Skipped until the store is built, audited and marked READY."""
import numpy as np
import pandas as pd
import pytest

from lab import config as cfg

pytestmark = pytest.mark.skipif(not cfg.wide_ready(), reason="the wide store is not ready")


def test_the_first_columns_are_the_main_store():
    from lab.data import _store
    m, w = _store(False), _store(True)
    k = len(cfg.COINS)
    assert w["coins"][:k] == list(cfg.COINS) and len(w["coins"]) > k
    assert np.array_equal(m["ts"], w["ts"])
    for f in ("open", "high", "low", "close", "volume", "valid", "funding", "fundset"):
        step = 50_000                                              # in blocks: the files are large
        for a in range(0, m[f].shape[0], step):
            assert np.array_equal(np.asarray(m[f][a:a + step]), np.asarray(w[f][a:a + step, :k]), equal_nan=True), f


def test_a_main_coin_book_is_the_same_through_the_wide_store():
    from lab.data import Ctx
    from lab.engine import simulate
    ctx = Ctx("dev")
    idx = pd.date_range("2023-01-01", "2023-06-01", freq="1D", tz="UTC")
    W = pd.DataFrame({"btc": np.where(np.arange(len(idx)) % 3 == 0, 0.6, -0.3), "eth:spot": 0.4}, index=idx)
    a = simulate(W, ctx)
    b = simulate(W, ctx.widen())
    assert np.array_equal(a.equity.to_numpy(), b.equity.to_numpy(), equal_nan=True)
    assert np.array_equal(a.eq_low.to_numpy(), b.eq_low.to_numpy(), equal_nan=True)


def test_the_wide_context_shows_nothing_after_its_end():
    from lab.data import Ctx
    from lab.tools import tradable
    t = pd.Timestamp("2023-03-10 13:00", tz="UTC")
    full, cut = Ctx("dev").widen(), Ctx("dev", cut=t).widen()
    assert cut.end == t and cut.grid()["ts"].shape[0] < full.grid()["ts"].shape[0]
    a, b = tradable(full), tradable(cut)
    pd.testing.assert_frame_equal(b, a.loc[:b.index[-1]], check_freq=False)
    fa, fb = full.funding(), cut.funding()
    pd.testing.assert_frame_equal(fb, fa.loc[:t])


def test_a_strategy_may_widen_the_context_it_is_given_but_not_build_one():
    from lab.data import Ctx, forbid_new_ctx
    ctx = Ctx("dev")
    with forbid_new_ctx():
        w = ctx.widen()
        assert w.end == ctx.end and len(w.coins) > len(ctx.coins)
        with pytest.raises(PermissionError):
            Ctx("dev")


def test_a_wide_coin_book_runs_and_no_life_has_a_hole():
    from lab.data import Ctx
    from lab.engine import simulate
    w = Ctx("dev").widen()
    g = w.grid()
    valid = np.asarray(g["valid"]) > 0
    close = np.asarray(g["close"])
    for j in range(len(cfg.COINS), len(w.coins)):
        v = valid[:, j]
        if not v.any():
            continue
        a, b = int(np.argmax(v)), int(len(v) - 1 - np.argmax(v[::-1]))
        assert v[a:b + 1].all() and np.isfinite(close[a:b + 1, j]).all(), w.coins[j]
    new = [c for c in w.coins if c not in cfg.COINS][:3]
    idx = pd.date_range("2024-01-01", "2024-03-01", freq="1D", tz="UTC")
    W = pd.DataFrame({c: 0.2 for c in new}, index=idx)
    r = simulate(W, Ctx("dev"))                                     # the account widens by itself
    assert not r.equity.isna().any()