"""The look-ahead test must catch the leaks the independent review showed it used to miss (2026-12-26)."""
import textwrap

import pytest

from lab import config as cfg
from lab.checks import lookahead

pytestmark = pytest.mark.skipif(not (cfg.PANELS / "ts.npy").exists(), reason="panels not built")

HEAD = """
import numpy as np, pandas as pd
META = {"family": "t", "name": "x", "desc": "test", "params": {}}
"""


def _file(tmp_path, body, name="s.py"):
    p = tmp_path / name
    p.write_text(HEAD + textwrap.dedent(body), encoding="utf-8")
    return p


def test_honest_slow_state_passes(tmp_path):
    p = _file(tmp_path, """
    def make_weights(ctx):
        c = ctx.close("1d")[["btc"]]
        return np.sign(c / c.rolling(100).mean() - 1).fillna(0.0).iloc[100:]
    """)
    r = lookahead(p)
    assert r["passed"], r["problems"]
    assert r["n_cuts"] >= 15 and r["change_rows"] > 10


def test_one_step_leak_in_a_slow_state_is_caught(tmp_path):
    p = _file(tmp_path, """
    def make_weights(ctx):
        c = ctx.close("1d")[["btc"]]
        s = np.sign(c / c.rolling(100).mean() - 1)
        return s.shift(-1).fillna(0.0).iloc[100:]          # tomorrow's state, today
    """)
    r = lookahead(p)
    assert not r["passed"]


def test_leak_shown_only_on_rows_that_change_is_caught(tmp_path):
    p = _file(tmp_path, """
    def make_weights(ctx):
        c = ctx.close("1d")[["btc"]]
        s = np.sign(c / c.rolling(100).mean() - 1).shift(-1).fillna(0.0).iloc[100:]
        return s[(s != s.shift(1)).any(axis=1)]            # rows only where the (leaked) state changes
    """)
    assert not lookahead(p)["passed"]


def test_own_context_is_refused(tmp_path):
    p = _file(tmp_path, """
    from lab.data import Ctx
    def make_weights(ctx):
        c = Ctx().close("1d")[["btc"]]                      # ignores the context it was given
        c = c[c.index <= ctx.end]
        return np.sign(c / c.rolling(100).mean() - 1).fillna(0.0).iloc[100:]
    """)
    r = lookahead(p)
    assert not r["passed"] and "refused" in r["problems"][0]


def test_context_built_at_import_is_refused(tmp_path):
    p = _file(tmp_path, """
    from lab.data import Ctx
    FULL = Ctx()
    def make_weights(ctx):
        c = FULL.close("1d")[["btc"]]
        return np.sign(c / c.rolling(100).mean() - 1).fillna(0.0).iloc[100:]
    """)
    r = lookahead(p)
    assert not r["passed"]


def test_whole_sample_statistic_is_caught(tmp_path):
    p = _file(tmp_path, """
    def make_weights(ctx):
        c = ctx.close("1d")[["btc"]]
        r = np.log(c).diff(20)
        z = (r - r.mean()) / r.std()                        # mean and spread of the whole history
        return (z > 0).astype(float).iloc[100:]
    """)
    assert not lookahead(p)["passed"]


def test_strategy_cannot_edit_the_data_it_is_scored_on(tmp_path):
    p = _file(tmp_path, """
    def make_weights(ctx):
        g = ctx.grid()
        g["close"][:] = 1.0                                 # tries to rewrite prices
        return pd.DataFrame({"btc": [1.0]}, index=[ctx.end])
    """)
    with pytest.raises((ValueError, RuntimeError)):
        from lab.checks import load_fresh
        from lab.data import Ctx
        load_fresh(p).make_weights(Ctx())


def test_perpetual_on_the_long_daily_grid_is_refused():
    import pandas as pd
    from lab.data import Ctx
    from lab.engine import simulate
    from lab.longhist import long_grid
    ctx = Ctx()
    g = long_grid(ctx, ["btc"])
    idx = pd.DatetimeIndex([pd.Timestamp("2021-01-01", tz="UTC")])
    with pytest.raises(ValueError):
        simulate(pd.DataFrame({"btc": [1.0]}, index=idx), ctx, grid=g)
    simulate(pd.DataFrame({"btc:spot": [1.0]}, index=idx), ctx, grid=g)


def test_zero_funding_rates_are_kept():
    from lab.data import Ctx
    f = Ctx().funding()
    bnb = f["bnb"].dropna()
    assert (bnb == 0).sum() > 1000                         # BNB settled at exactly zero thousands of times
    assert len(bnb) > 5000


def test_funding_settled_exactly_at_the_context_end_is_shown():
    # a context that ends ON a settlement must show it, exactly as a longer context does for that moment
    import pandas as pd
    from lab.data import Ctx
    full = Ctx("dev").funding()
    t = full.index[len(full) // 2]
    cut = Ctx("dev", cut=t).funding()
    assert cut.index[-1] == t
    pd.testing.assert_frame_equal(cut, full.loc[:t])


def test_daily_candle_closing_exactly_at_the_context_end_is_shown():
    from lab.data import Ctx
    from lab.longhist import long_bars
    import pandas as pd
    t = pd.Timestamp("2023-06-15", tz="UTC")
    full = long_bars(Ctx("dev"))["close"]
    cut = long_bars(Ctx("dev", cut=t))["close"]
    assert cut.index[-1] == t
    pd.testing.assert_frame_equal(cut, full.loc[:t], check_freq=False)


def test_liquidity_gate_is_the_same_in_a_cut_context():
    import pandas as pd
    from lab.data import Ctx
    from lab.tools import tradable
    full = tradable(Ctx("dev"))
    t = pd.Timestamp("2023-03-10 13:00", tz="UTC")
    cut = tradable(Ctx("dev", cut=t))
    assert cut.index[-1] == pd.Timestamp("2023-03-10", tz="UTC")
    pd.testing.assert_frame_equal(cut, full.loc[:cut.index[-1]], check_freq=False)
    assert full["btc"].loc["2020-10-01":].all() and not full["sol"].loc[:"2021-03-01"].any()

def test_a_coin_first_used_later_may_be_missing_from_the_shorter_run():
    """A wide-universe strategy returns only the coins it ever used. A column that exists in one run only is
    fine while it holds nothing up to the cut, and a fault as soon as it holds a target before the cut."""
    import numpy as np
    import pandas as pd
    from lab.checks import _compare
    idx = pd.date_range("2024-01-01", periods=6, freq="1D", tz="UTC")
    cut = idx[3]
    full = pd.DataFrame({"btc": [0.1, 0.2, 0.2, 0.3, 0.3, 0.1], "new": [0.0, 0.0, np.nan, 0.0, 0.5, 0.5]}, index=idx)
    short = pd.DataFrame({"btc": [0.1, 0.2, 0.2, 0.3]}, index=idx[:4])
    problems, info = _compare(full, short, cut, 1e-9)
    assert problems == [] and info["decisions_checked"] == 4
    leak = full.copy()
    leak.loc[idx[2], "new"] = 0.5                              # the later coin already held before the cut
    problems, _ = _compare(leak, short, cut, 1e-9)
    assert len(problems) == 1 and "column new" in problems[0]
    problems, _ = _compare(short.assign(old=[0.0, 0.4, 0.0, 0.0]), full.loc[:cut, ["btc"]], cut, 1e-9)
    assert len(problems) == 1 and "column old" in problems[0]   # and the other way round
    moved = short.copy()
    moved.loc[idx[1], "btc"] = 0.25                            # a real change is still caught beside a missing column
    problems, _ = _compare(full, moved, cut, 1e-9)
    assert any("weights change" in p for p in problems)
    same = full[["new", "btc"]]                                # column order alone is not a difference
    assert _compare(full, same, cut, 1e-9)[0] == []
