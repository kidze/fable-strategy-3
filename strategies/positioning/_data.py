"""Daily "who holds what" features, shared by the positioning entries and sweeps.

Decision days close at 01:00 UTC. Every value uses only rows whose available_at is <= that moment
(rows come from ctx.ext, which hides anything published after the context's end).
Rows the deriv pack flags as suspect are blanked, and so is the frozen BTC stretch of 2021-05-21/22
(data/ext/deriv/AUDIT_NOTES.md). Gaps are never filled.
"""
import numpy as np
import pandas as pd

from lab.config import MAJORS

OFFSET = "1h"
FROZEN_BTC = (pd.Timestamp("2021-05-21 11:00", tz="UTC"), pd.Timestamp("2021-05-22 04:00", tz="UTC"))


def price(ctx) -> pd.DataFrame:
    """Close of the decision day (01:00 UTC to 01:00 UTC), the seven majors."""
    return ctx.close("1d", offset=OFFSET)[MAJORS]


def _daily(s, idx, how="mean", min_count=12):
    """Aggregate an hourly series indexed by available_at into the decision days (D-1 01:00, D 01:00]."""
    shift = pd.Timedelta(OFFSET)                       # resample ignores offset= on tz-aware daily bins: shift instead
    s = pd.Series(s.to_numpy(dtype=float), index=s.index - shift)
    r = s.resample("1D", label="right", closed="right")
    out = getattr(r, how)()
    out = out.where(r.count() >= min_count)
    out.index = out.index + shift
    return out.reindex(idx)


def _metrics(ctx, coin):
    m = ctx.ext("deriv", f"metrics_{coin}_1h").copy()
    bad = m["suspect"] > 0
    if coin == "btc":
        bad = bad | ((m["ts"] >= FROZEN_BTC[0]) & (m["ts"] < FROZEN_BTC[1]))
    cols = [c for c in m.columns if c not in ("ts", "suspect")]
    m.loc[bad, cols] = np.nan
    return m


def crowd(ctx, field) -> pd.DataFrame:
    """Daily mean of log(long/short ratio). field: ls_acct_ratio, top_acct_ratio or top_pos_ratio."""
    idx = price(ctx).index
    out = {}
    for c in MAJORS:
        s = _metrics(ctx, c)[field]
        out[c] = _daily(np.log(s.where(s > 0)), idx)
    return pd.DataFrame(out, index=idx)[MAJORS]


def open_interest(ctx) -> pd.DataFrame:
    """Log open interest in coins (not dollars), last snapshot of the decision day."""
    idx = price(ctx).index
    out = {}
    for c in MAJORS:
        s = _metrics(ctx, c)["oi_contracts"]
        out[c] = _daily(np.log(s.where(s > 0)), idx, how="last", min_count=12)
    return pd.DataFrame(out, index=idx)[MAJORS]


def taker(ctx) -> pd.DataFrame:
    """Share of the day's perpetual dollars bought by takers, minus one half (from the hourly klines)."""
    idx = price(ctx).index
    out = {}
    for c in MAJORS:
        k = ctx.ext("deriv", f"perpkl_{c}_1h")
        b = _daily(k["taker_buy_quote"], idx, how="sum")
        q = _daily(k["quote_volume"], idx, how="sum")
        out[c] = b / q.where(q > 0) - 0.5
    return pd.DataFrame(out, index=idx)[MAJORS]


def premium(ctx) -> pd.DataFrame:
    """Daily mean of the hourly premium-index closes (perpetual over index)."""
    idx = price(ctx).index
    out = {c: _daily(ctx.ext("deriv", f"premium_{c}_1h")["close"], idx) for c in MAJORS}
    return pd.DataFrame(out, index=idx)[MAJORS]


# ------------------------------------------------------------------ market-wide (bitcoin) series
def coinbase_premium(ctx) -> pd.Series:
    """Daily mean of (Coinbase BTC-USD / Binance BTCUSDT spot - 1), hour by hour."""
    idx = price(ctx).index
    cb = ctx.ext("flows", "coinbase_btcusd_1h")
    bn = ctx.ext("prices", "spot_btc_1h")
    a = pd.Series(cb["close"].to_numpy(float), index=pd.DatetimeIndex(cb["ts"]))
    b = pd.Series(bn["close"].to_numpy(float), index=pd.DatetimeIndex(bn["ts"]))
    a, b = a[~a.index.duplicated()], b[~b.index.duplicated()]
    p = (a / b.reindex(a.index) - 1.0)
    p.index = p.index + pd.Timedelta("1h1min")
    return _daily(p, idx)


def korea_premium(ctx) -> pd.Series:
    """Upbit KRW-BTC daily close / USDKRW (last published, weekly and late) / Binance spot close - 1."""
    idx = price(ctx).index
    up = ctx.ext("flows", "upbit_krwbtc_1d")
    bn = ctx.ext("prices", "spot_btc_1h")
    end = pd.DatetimeIndex(up["ts"]) + pd.Timedelta("1D")          # the moment the Korean day closed
    b = pd.Series(bn["close"].to_numpy(float), index=pd.DatetimeIndex(bn["ts"]) + pd.Timedelta("1h"))
    b = b[~b.index.duplicated()]
    fx = ctx.ext_on("flows", "usdkrw", up.index, col="value")
    p = pd.Series(up["close"].to_numpy(float) / fx.to_numpy(float) / b.reindex(end).to_numpy(float) - 1.0,
                  index=up.index)
    return _daily(p, idx, how="last", min_count=1)


def stable_supply(ctx) -> pd.Series:
    """Log of USDT + USDC supply (Coin Metrics), latest day published by the decision time."""
    idx = price(ctx).index
    t = ctx.ext_on("flows", "stables_usdt_cm", idx, col="usd", max_age="10D")
    c = ctx.ext_on("flows", "stables_usdc_cm", idx, col="usd", max_age="10D")
    return np.log(t + c)


def cot_net(ctx, group) -> pd.Series:
    """CME bitcoin futures: (long - short) / open interest of a CFTC group (lev_money or asset_mgr)."""
    idx = price(ctx).index
    d = ctx.ext_on("flows", "cot_btc", idx, max_age="21D")
    return (d[f"{group}_long"] - d[f"{group}_short"]) / d["open_interest"]


def etf_flow(ctx) -> pd.Series:
    """US spot bitcoin ETF net flow of the latest published trading day (USD millions)."""
    idx = price(ctx).index
    d = ctx.ext("flows", "etf_btc_flows")
    return _daily(d["total_musd"], idx, how="sum", min_count=1).where(idx >= d.index.min())


# ------------------------------------------------------------------ one transformation for the crowd and its price twin
def zscore(x, window: int):
    """Trailing z-score (needs half a window of real values)."""
    m = x.rolling(window, min_periods=window // 2).mean()
    s = x.rolling(window, min_periods=window // 2).std()
    return (x - m) / s.where(s > 0)


def level_z(x, window: int, smooth: int = 1):
    """z-score of a LEVEL (a ratio, a supply, a price), after a `smooth`-day mean."""
    if smooth > 1:
        x = x.rolling(smooth, min_periods=max(1, smooth // 2)).mean()
    return zscore(x, window).where(x.notna())


def change_z(x, days: int, window: int):
    """z-score of the `days`-day change of a LEVEL."""
    d = x - x.shift(days)
    return zscore(d, window).where(d.notna())


def log_price(ctx) -> pd.DataFrame:
    return np.log(price(ctx))


def returns(ctx) -> pd.DataFrame:
    return np.log(price(ctx)).diff()
