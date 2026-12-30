

def test_traded_dollars_equal_the_panel_except_for_sol():
    import numpy as np
    import pandas as pd
    from lab.data import Ctx
    ctx = Ctx("dev")
    a, b = ctx.dollar_volume("1h"), ctx.traded_dollars("1h")
    assert a.index.equals(b.index) and list(a.columns) == list(b.columns)
    for c in a.columns:
        if c != "sol":
            assert np.array_equal(a[c].to_numpy(), b[c].to_numpy(), equal_nan=True), c
    both = pd.concat([a["sol"], b["sol"]], axis=1).dropna()
    both = both[both.iloc[:, 1] > 0]
    assert 0.1 < float((both.iloc[:, 0] / both.iloc[:, 1]).median()) < 0.4       # the panel carries spot volume
    cut = Ctx("dev", cut="2023-03-10 13:07")
    bc = cut.traded_dollars("1h")
    assert bc.index[-1] <= cut.end
    pd.testing.assert_frame_equal(bc, b.loc[:bc.index[-1]])


def test_sol_is_tradable_on_its_real_perpetual_dollars():
    import pandas as pd
    from lab.data import Ctx
    from lab.tools import tradable
    t = tradable(Ctx("dev"))["sol"]
    first = t[t].index[0]
    assert first == pd.Timestamp("2021-03-11", tz="UTC")
    assert bool(t.loc[first:].all())                                              # never drops out afterwards

def test_a_new_listing_needs_thirty_days_of_its_own_history():
    """Independent check of 2026-12-26: days before a listing were counted as zero dollars, which let a busy
    new coin in after about 16 days. The rule is 30 days of history."""
    import pandas as pd
    from lab.data import Ctx
    from lab.tools import tradable
    ctx = Ctx("dev")
    ok = tradable(ctx)
    daily = ctx.traded_dollars("1h").resample("1D", label="right", closed="right").sum(min_count=1)
    for coin in ok.columns:
        if not ok[coin].any():
            continue
        first_day = daily[coin].first_valid_index()
        assert ok[coin].idxmax() >= first_day + pd.Timedelta(days=29), coin
    if "hype" in ok.columns and ok["hype"].any():
        assert ok["hype"].idxmax() >= pd.Timestamp("2025-06-28", tz="UTC")


def test_sol_shows_no_spot_volume_before_its_perpetual_existed():
    import pandas as pd
    from lab.data import Ctx
    early = Ctx("dev", cut=pd.Timestamp("2020-08-20 12:00", tz="UTC"))
    assert early.traded_dollars("1h")["sol"].isna().all()
    assert early.traded_dollars("1h")["btc"].notna().any()


def test_the_long_history_cache_holds_no_candle_that_closes_after_the_end():
    import pandas as pd
    from lab.data import Ctx
    from lab.longhist import DAY, _candles, long_bars
    ctx = Ctx("dev", cut="2023-05-17 13:37")
    d = _candles(ctx, "bitstamp_btcusd_1d")
    h = _candles(ctx, "spot_eth_1h")
    assert len(d) and (d["ts"] + DAY).max() <= ctx.end
    assert len(h) and (h["ts"] + pd.Timedelta(hours=1)).max() <= ctx.end
    assert (h["ts"] + pd.Timedelta(hours=1)).max() == pd.Timestamp("2023-05-17 13:00", tz="UTC")    # the last whole hour is kept
    b = long_bars(ctx)
    assert b["close"].index.max() == pd.Timestamp("2023-05-17", tz="UTC")
    for key, v in ctx._cache.items():
        if isinstance(key, tuple) and key[0] == "candles":
            assert v["ts"].max() < ctx.end
