"""Shared code of the cycle_value entries (not an entry itself: the leading underscore keeps the judge off it).

One daily decision clock (00:00 UTC). On-chain values are placed on that clock by their publication time
(ctx.ext_on) BEFORE any percentile is taken. Percentiles are expanding: each value against its own past only.

THE RATCHET (one reading, one pair of levels, one slice length):
  cheap day = reading percentile under `lo` AND price above its `ma`-day mean  -> add 1/slice of a full position
  rich      = reading percentile above `hi` (remembered until the next cheap day)
  after a rich reading, each day the price closes under its `ma`-day mean      -> remove 1/slice
  otherwise                                                                    -> hold what is there
The book's weight is the plain average of the ratchets over every reading x level pair x slice length,
so no single setting is picked.
"""
import numpy as np
import pandas as pd

from lab.longhist import long_bars

FIRST = pd.Timestamp("2010-08-01", tz="UTC")
# The long-history prices are published a little after the day ends (Bitstamp: day end + 5 minutes), so a
# decision about day D is stamped 00:05, not 00:00. On the long daily grid it then fills a whole day later
# (conservative); on the 5-minute grid it fills at 00:10.
STAMP = pd.Timedelta(minutes=5)


def clock(ctx) -> pd.DatetimeIndex:
    return pd.date_range(FIRST + STAMP, (ctx.end - STAMP).floor("1D") + STAMP, freq="1D").as_unit("ns")


def weights(ctx, w: pd.Series, column: str = "btc:spot") -> pd.DataFrame:
    """Decisions as the account wants them. The long grid ends at the last midnight of the data scope, so the
    one decision stamped 00:05 on that last day is left out (it could not fill anyway). The limit depends on
    the scope's fixed end (H or T), never on a look-ahead cut."""
    end = (ctx.T if ctx.scope == "full" else ctx.H).floor("1D")
    w = w.clip(0.0, 1.0).loc[pd.Timestamp("2012-05-01", tz="UTC"):end]
    return pd.DataFrame({column: w})


def prices(ctx, coin: str) -> pd.Series:
    """Daily close (exchange history; the published Coin Metrics price fills the warm-up before it)."""
    days = clock(ctx)
    cm = ctx.ext_on("onchain", f"cm_{coin}_daily", days, col="price_usd").astype(float)
    if coin != "btc" and ctx.end < pd.Timestamp("2017-09-01", tz="UTC"):
        return cm                            # no exchange history yet (only ever reached by a look-ahead cut)
    ex = long_bars(ctx, [coin])["close"][coin]
    ex.index = ex.index.as_unit("ns") + STAMP
    ex = ex.reindex(days)
    return ex.where(ex.notna(), cm)


def readings(ctx, coin: str, names) -> pd.DataFrame:
    """Raw valuation readings (high = rich)."""
    days = clock(ctx)
    s = f"cm_{coin}_daily"
    px = prices(ctx, coin)
    out = pd.DataFrame(index=days)
    for n in names:
        if n == "mvrv":                      # today's price over the latest published realised price
            mvrv = ctx.ext_on("onchain", s, days, col="cap_mvrv_cur").astype(float)
            usd = ctx.ext_on("onchain", s, days, col="price_usd").astype(float)
            out[n] = px / (usd / mvrv)
        elif n == "wma200":                  # price over its 200-week mean (mean from 100 weeks on)
            out[n] = px / px.rolling(1400, min_periods=700).mean()
        elif n == "puell":                   # newly issued coins in dollars over their 365-day mean
            iss = ctx.ext_on("onchain", s, days, col="iss_tot_usd").astype(float)
            out[n] = iss / iss.rolling(365, min_periods=365).mean()
        else:
            raise ValueError(n)
    return out


def ratchet(price: np.ndarray, mean: np.ndarray, rank: np.ndarray, lo: float, hi: float, slices: int) -> np.ndarray:
    out = np.zeros(len(price))
    w, armed = 0.0, False
    for i in range(len(price)):
        if rank[i] < lo and price[i] > mean[i]:
            w, armed = min(1.0, w + 1.0 / slices), False
        armed = armed or rank[i] > hi
        if armed and price[i] < mean[i]:
            w = max(0.0, w - 1.0 / slices)
        out[i] = w
    return out


def ensemble(ctx, coin: str, names, *, ma: int, level: float, slice_days: int, min_history: int,
             state_of: str | None = None) -> pd.Series:
    """Average weight (0..1) over readings x levels {level-0.1, level, level+0.1} x slices {0.5, 1.5} x slice_days.

    `state_of`: take the readings from another coin (e.g. BTC's cycle state) and the price from `coin`.
    """
    px = prices(ctx, coin)
    q = readings(ctx, state_of or coin, names).expanding(min_periods=min_history).rank(pct=True)
    a = px.to_numpy(float)
    m = px.rolling(ma).mean().to_numpy(float)
    parts = []
    for n in names:
        r = q[n].to_numpy(float)
        for lo in (level - 0.1, level, level + 0.1):
            for sl in (int(round(0.5 * slice_days)), int(round(1.5 * slice_days))):
                parts.append(ratchet(a, m, r, lo, 1.0 - lo, sl))
    return pd.Series(np.mean(parts, axis=0), index=px.index)


def trend_sized(px: pd.Series, target_vol: float) -> pd.Series:
    """The plain yardstick: share of the 20/50/100/200-day means the price is above, x min(1, target / 30d vol)."""
    share = sum((px > px.rolling(n).mean()).astype(float) for n in (20, 50, 100, 200)) / 4.0
    share = share.where(px.rolling(200).mean().notna())
    vol = np.log(px).diff().rolling(30).std() * np.sqrt(365.0)
    return (share * (target_vol / vol).clip(upper=1.0)).fillna(0.0)
