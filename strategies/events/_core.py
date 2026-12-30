"""Building blocks of the events family. Every sleeve returns a list of holdings (open, close, {coin: weight}).

`open` / `close` are DECISION times; the account fills five minutes later.

Calendars known ahead of time:
  * monthly options / futures expiry: the last Friday of the month, 08:00 UTC (a rule, no data needed);
  * FOMC statements: the Fed publishes its meeting dates a year or more ahead (list below: scheduled
    meetings only, the unscheduled cuts of March 2020 are not in it). 2026 dates are the schedule the
    Fed had published before 2025-12-26; nothing about what happened on them is used.
The reaction rule does not use this list: it sees a meeting only through ctx.ext (from one minute after
the statement).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from lab.config import MAJORS

M5 = pd.Timedelta(minutes=5)

# statement days, 14:00 New York (converted below)
FOMC_DAYS = """
2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
""".split()


def fomc_calendar() -> pd.DatetimeIndex:
    local = pd.DatetimeIndex([pd.Timestamp(d + " 14:00") for d in FOMC_DAYS]).tz_localize("America/New_York")
    return local.tz_convert("UTC")


def expiry_calendar(start: pd.Timestamp, end: pd.Timestamp) -> pd.DatetimeIndex:
    """Last Friday of every month at 08:00 UTC, from `start` to the end of the month of `end`."""
    months = pd.date_range(start.normalize().replace(day=1), end.normalize() + pd.Timedelta(days=40), freq="MS")
    out = []
    for m in months:
        last = m + pd.offsets.MonthEnd(0)
        fri = last - pd.Timedelta(days=(last.dayofweek - 4) % 7)
        out.append(fri + pd.Timedelta(hours=8))
    return pd.DatetimeIndex(out)


def _coins(universe: str) -> list[str]:
    return {"btc": ["btc"], "btc_eth": ["btc", "eth"], "majors": list(MAJORS)}[universe]


def sleeve_expiry(ctx, hours: float = 4, universe: str = "majors", size: float = 1.0, side: float = -1.0):
    """Short from `hours` before the monthly expiry until the expiry."""
    start = pd.Timestamp("2020-10-01", tz="UTC")
    coins = _coins(universe)
    w = {c: side * size / len(coins) for c in coins}
    return [(t - pd.Timedelta(hours=hours) - M5, t - M5, w) for t in expiry_calendar(start, ctx.end)]


def sleeve_pre_fomc(ctx, hours: float = 12, universe: str = "majors", size: float = 1.0):
    """Long from `hours` before a scheduled FOMC statement until shortly before it."""
    coins = _coins(universe)
    w = {c: size / len(coins) for c in coins}
    return [(t - pd.Timedelta(hours=hours) - M5, t - pd.Timedelta(minutes=15), w) for t in fomc_calendar()]


def sleeve_reaction(ctx, first_min: int = 30, hold_h: float = 48, universe: str = "majors", size: float = 1.0,
                    sign_from: str = "own", events: str = "fomc", side: float = 1.0, times=None):
    """After a release: hold the direction of the first `first_min` minutes until `hold_h` hours after it.

    The dates come from ctx.ext (known one minute after the release), so nothing is assumed in advance.
    """
    if times is not None:                       # research only (placebo calendars)
        times = pd.DatetimeIndex(times).sort_values()
    elif events == "fomc":
        f = ctx.ext("macro", "fomc_events")
        times = pd.DatetimeIndex(f[f["scheduled"] == 1]["ts"]).sort_values()
    else:
        times = pd.DatetimeIndex(ctx.ext("macro", f"{events}_releases")["ts"]).sort_values()
    times = times[times >= pd.Timestamp("2020-10-01", tz="UTC")]
    coins = _coins(universe)
    px = ctx.close("5min")
    out = []
    for t0 in times:
        t1 = t0 + pd.Timedelta(minutes=first_min)
        if t1 > ctx.end or t0 not in px.index or t1 not in px.index:
            continue
        move = np.log(px.loc[t1, coins] / px.loc[t0, coins])
        if sign_from == "btc":
            move = pd.Series(np.log(px.at[t1, "btc"] / px.at[t0, "btc"]), index=coins)
        w = {c: side * size * float(np.nan_to_num(np.sign(move[c]))) / len(coins) for c in coins}
        out.append((t1, t0 + pd.Timedelta(hours=hold_h), w))
    return out


def build(ctx, holdings: list) -> pd.DataFrame:
    """Sum of the holdings active at each moment something starts or ends (rows only up to ctx.end)."""
    times = sorted({t for a, b, _ in holdings for t in (a, b) if t <= ctx.end})
    first = pd.Timestamp("2020-10-01", tz="UTC")
    times = [t for t in times if t >= first]
    idx = pd.DatetimeIndex([first] + times).unique()
    W = np.zeros((len(idx), len(MAJORS)))
    col = {c: j for j, c in enumerate(MAJORS)}
    for a, b, w in holdings:
        i, k = idx.searchsorted(a), idx.searchsorted(b)          # held on the rows a <= t < b
        for c, v in w.items():
            W[i:k, col[c]] += v
    return pd.DataFrame(W, index=idx, columns=MAJORS)
