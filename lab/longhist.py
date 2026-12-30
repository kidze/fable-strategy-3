"""Long daily histories for slow (cycle / investing) strategies: BTC from 2011, other majors from 2017.

    from lab.longhist import long_bars, long_grid
    b = long_bars(ctx)                 # dict open/high/low/close, index = day CLOSE time (00:00 UTC), columns = coins
    GRID = lambda ctx: long_grid(ctx)  # in a strategy file: score it on the long daily grid

BTC: Bitstamp daily candles (2011-08-18 on). Other coins: Binance spot hourly bars rolled up to days.
Days close at 00:00 UTC. A decision stamped at a day's close fills at the next day's open, which is the
same moment (crypto trades around the clock); the "late" stress fills one whole day later.
On this grid there is no funding: write instruments as "btc:spot". Shorts before 2019 are not realistic.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Ctx
from .engine import daily_grid

LONG_COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb"]
DAY = pd.Timedelta(days=1)
_LENGTH = {"1d": DAY, "1h": pd.Timedelta(hours=1)}       # bar size by the series' name ending


def _candles(ctx: Ctx, series: str) -> pd.DataFrame:
    """Exchange candles of the prices pack, by their own clock.

    A candle is known the moment it closes, exactly like the lab's own 5-minute bars. The pack's
    `available_at` adds one to five minutes of download margin; using it here would make a decision
    stamped at the daily close fail the look-ahead test by those minutes (found 2026-12-26). The
    account's own delay (a fill five minutes after the decision) already covers that margin.
    Rows are cut by CLOSE time <= ctx.end right here, so not even the context's cache ever holds a candle
    that closes after the end (the callers cut again; that changes nothing).
    """
    key = ("candles", series)
    if key not in ctx._cache:
        from . import config as cfg
        length = _LENGTH[series.rsplit("_", 1)[-1]]            # a series of another bar size must be added on purpose
        df = pd.read_parquet(cfg.EXT / "prices" / f"{series}.parquet")
        df["ts"] = pd.DatetimeIndex(df["ts"]).tz_convert("UTC").as_unit("ns")
        df = df[df["ts"] + length <= ctx.end]
        ctx._cache[key] = df.sort_values("ts")
    return ctx._cache[key]


def _btc(ctx: Ctx) -> pd.DataFrame:
    d = _candles(ctx, "bitstamp_btcusd_1d").copy()
    d["t"] = d["ts"] + DAY
    d = d[d["t"] <= ctx.end].set_index("t")[["open", "high", "low", "close"]]
    return d[~d.index.duplicated(keep="last")].sort_index()


def _spot_daily(ctx: Ctx, coin: str) -> pd.DataFrame:
    h = _candles(ctx, f"spot_{coin}_1h")
    h = h[h["ts"] + pd.Timedelta(hours=1) <= ctx.end]
    day = h["ts"].dt.floor("1D")
    g = h.groupby(day)
    d = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "n": g["close"].size()})
    d = d[d["n"] >= 20]                      # complete days only (a few exchange outages allowed)
    d.index = d.index + DAY
    return d[d.index <= ctx.end][["open", "high", "low", "close"]]


def long_bars(ctx: Ctx, coins=None) -> dict:
    coins = list(coins) if coins is not None else LONG_COINS
    key = ("long_bars", tuple(coins))
    if key in ctx._cache:
        return ctx._cache[key]
    per = {}
    for c in coins:
        if c == "btc":
            per[c] = _btc(ctx)
        else:
            per[c] = _spot_daily(ctx, c)
    idx = pd.DatetimeIndex(sorted(set().union(*[set(v.index) for v in per.values()])))
    idx = pd.date_range(idx[0], idx[-1], freq="1D")
    out = {f: pd.DataFrame({c: per[c][f].reindex(idx) for c in coins}) for f in ("open", "high", "low", "close")}
    # a missing day inside a coin's life: flat at the last close
    cl = out["close"].ffill()
    for f in ("open", "high", "low", "close"):
        out[f] = out[f].where(out[f].notna(), cl.where(cl.notna()))
    ctx._cache[key] = out
    return out


def long_grid(ctx: Ctx, coins=None) -> dict:
    b = long_bars(ctx, coins)
    g = daily_grid(b["close"], b["open"], b["high"], b["low"])
    g["spot_only"] = True              # no funding history here: perpetual columns are refused by the engine
    return g
