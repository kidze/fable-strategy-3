"""The only door to data for strategies: a context that shows nothing known after its end.

    ctx = Ctx()                      # research scope: everything known before H (the sealed year stays shut)
    b = ctx.bars("4h")               # dict of DataFrames open/high/low/close/volume, index = bar CLOSE time
    f = ctx.funding()                # funding rates, index = settlement time
    m = ctx.ext("macro", "dgs2")     # outside series, index = available_at (when it could be known)

Every index is the moment the row became KNOWN. A decision stamped t may use rows with index <= t.
"""
from __future__ import annotations

import os
from functools import lru_cache

import numpy as np
import pandas as pd

from . import config as cfg

_FIELDS = ("open", "high", "low", "close", "volume", "valid", "funding")

# Columns of outside series whose HISTORY WAS REWRITTEN after the fact (found by the pack audits of
# 2026-12-26): today's file is not what a trader saw then, so strategies never get them.
_EX_FLOWS = ["flow_in_ex_ntv", "flow_in_ex_usd", "flow_out_ex_ntv", "flow_out_ex_usd", "sply_ex_ntv", "sply_ex_usd"]
BLOCKED_COLUMNS: dict[tuple[str, str], list[str]] = {
    ("onchain", "cm_btc_daily"): _EX_FLOWS,       # net flow correlates 0.55 with an older copy, sign flips on 21% of days
    ("onchain", "cm_eth_daily"): _EX_FLOWS,       # 0.47, sign flips on 34% of days
}
_STABLES = ("DefiLlama stablecoin history has false steps and multi-day glitches that look like mints and burns "
            "(pack audit 2026-12-26); use flows/stables_usdt_cm and stables_usdc_cm with their own caveats")
BLOCKED_SERIES: dict[tuple[str, str], str] = {    # (pack, series) -> reason
    ("flows", "stables_total"): _STABLES,
    ("flows", "stables_usdt"): _STABLES,
    ("flows", "stables_usdc"): _STABLES,
}


@lru_cache(maxsize=2)
def _store(wide: bool = False) -> dict:
    """The panel store: the main one (the lab's 9 coins) or the wide one (same grid, same first 9 columns,
    plus every other coin of data/panels_wide)."""
    folder = cfg.PANELS_WIDE if wide else cfg.PANELS
    out = {"ts": np.load(folder / "ts.npy")}
    for k in _FIELDS:
        out[k] = np.load(folder / f"{k}.npy", mmap_mode="r")
    p = folder / "fundset.npy"                    # 1 where a funding settlement took place (a zero rate is a rate)
    if p.exists():
        out["fundset"] = np.load(p, mmap_mode="r")
    if wide:
        import json
        out["coins"] = list(json.loads((folder / "meta.json").read_text(encoding="utf-8"))["coins"])
        if out["coins"][: len(cfg.COINS)] != list(cfg.COINS):
            raise RuntimeError("the wide store must start with the main store's coins in the same order")
    else:
        out["coins"] = list(cfg.COINS)
    return out


_NO_NEW_CTX = 0
_BLOCK_BARS = 24_192                     # rows of the 5-minute grid handled at a time (a multiple of every bar size up to 7 days)


class forbid_new_ctx:
    """While active, building a Ctx is refused: a strategy must use the context it is given."""

    def __enter__(self):
        global _NO_NEW_CTX
        _NO_NEW_CTX += 1
        return self

    def __exit__(self, *exc):
        global _NO_NEW_CTX
        _NO_NEW_CTX -= 1
        return False


def to_ns(index) -> np.ndarray:
    """int64 nanoseconds since epoch for any tz-aware DatetimeIndex / Series / Timestamp list."""
    idx = pd.DatetimeIndex(index)
    if idx.tz is None:
        raise ValueError("timestamps must be tz-aware UTC")
    return idx.tz_convert("UTC").as_unit("ns").asi8


def from_ns(ns) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(np.asarray(ns, dtype="int64").view("datetime64[ns]"), tz="UTC")


def _minutes(freq: str) -> int:
    td = pd.Timedelta(freq)
    m = int(td.total_seconds() // 60)
    if m < 5 or m % 5:
        raise ValueError(f"bar size must be a multiple of 5 minutes, got {freq}")
    return m


class Ctx:
    """Data as known at `end`.

    scope "dev"  : end = H (default; all research)
    scope "full" : end = T (only after the freeze: needs the environment variable FS3_UNSEAL=1)
    cut          : an earlier moment; used by the look-ahead test to replay the past
    """

    def __init__(self, scope: str = "dev", cut=None, coins=None, *, _wide: bool = False, _end=None):
        if _NO_NEW_CTX and _end is None:
            raise PermissionError("a strategy must use the ctx it is given: a Ctx built inside make_weights "
                                  "(or when the file is imported) would show it data from after the decision")
        self.T = cfg.T()
        self.H = cfg.H()
        if scope == "dev":
            end = self.H
        elif scope == "full":
            if os.environ.get("FS3_UNSEAL") != "1":
                raise PermissionError("the last year is sealed: scope='full' needs FS3_UNSEAL=1 (after the freeze)")
            end = self.T
        else:
            raise ValueError(scope)
        if cut is not None:
            cut = pd.Timestamp(cut)
            if cut.tzinfo is None:
                cut = cut.tz_localize("UTC")
            end = min(end, cut)
        if _end is not None:                              # made by widen(): the very same moment in time
            end = _end
        self.scope = scope
        self.end = end
        self._wide = bool(_wide)
        s = _store(self._wide)
        names = s["coins"]
        self.coins = list(coins) if coins is not None else (list(names) if self._wide else list(cfg.COINS))
        self._cols = [names.index(c) for c in self.coins]
        # number of 5-minute bars whose CLOSE (open + 5 min) is <= end
        self._n = int(np.searchsorted(s["ts"] + cfg.BAR_NS, to_ns([end])[0], side="right"))
        self._cache: dict = {}

    def widen(self) -> "Ctx":
        """The same moment in time on the wide universe (every coin of data/panels_wide: the lab's 9 coins
        plus every Binance USDT perpetual that ever cleared the liquidity floor, delisted ones included).
        A strategy may call this on the context it is given; nothing after end becomes visible."""
        if self._wide:
            return self
        if "widen" not in self._cache:
            if not cfg.wide_ready():
                raise FileNotFoundError("the wide store (data/panels_wide) is not ready")
            w = Ctx.__new__(Ctx)
            Ctx.__init__(w, self.scope, _wide=True, _end=self.end)
            self._cache["widen"] = w
        return self._cache["widen"]

    # ------------------------------------------------------------------ 5-minute grid
    def grid(self) -> dict:
        """Raw 5-minute arrays (bar OPEN times in `ts`, int64 ns) up to the last bar closed by `end`."""
        if "grid" not in self._cache:
            s = _store(self._wide)
            ts = s["ts"][: self._n]
            ts.setflags(write=False)
            g = {"ts": ts}
            whole = self._cols == list(range(len(s["coins"])))
            for k in _FIELDS:
                if whole:
                    a = np.asarray(s[k][: self._n])            # a read-only view of the file: nothing is copied
                else:
                    a = np.asarray(s[k][: self._n][:, self._cols], dtype=np.float64)
                    a.setflags(write=False)
                g[k] = a
            self._cache["grid"] = g                            # read-only: a strategy cannot edit what it is scored on
        return self._cache["grid"]

    # ------------------------------------------------------------------ bars of any size
    def bars(self, freq: str = "1h", offset: str = "0min") -> dict:
        """OHLCV bars built from the 5-minute grid. Index = bar CLOSE time (the moment the bar is known).

        offset shifts the bar boundaries, e.g. bars("1d", offset="21h") closes each day at 21:00 UTC.
        Only complete bars are returned. A coin has NaN before its listing.
        """
        key = ("bars", freq, offset)
        if key in self._cache:
            return self._cache[key]
        g = self.grid()
        k = _minutes(freq) // 5
        L = k * cfg.BAR_NS
        off = int(pd.Timedelta(offset).value)
        ts = g["ts"]
        if len(ts) == 0:
            raise ValueError("no data before the cut")
        first_full = int(np.argmax((ts - off) % L == 0)) if ((ts - off) % L == 0).any() else len(ts)
        m = (len(ts) - first_full) // k
        nC = len(self.coins)
        res = {n: np.empty((m, nC)) for n in ("open", "high", "low", "close", "volume", "traded")}
        step = max(1, _BLOCK_BARS // k)          # in blocks of rows, so the wide store never needs gigabytes at once
        for a0 in range(0, m, step):
            a1 = min(m, a0 + step)
            rows = slice(first_full + a0 * k, first_full + a1 * k)

            def blk(a):
                return np.asarray(a[rows]).reshape(a1 - a0, k, nC)

            v = blk(g["valid"])
            o, h, l, c, vol = blk(g["open"]), blk(g["high"]), blk(g["low"]), blk(g["close"]), blk(g["volume"])
            live = ~np.isnan(c)
            any_live = live.any(axis=1)
            first_live = np.argmax(live, axis=1)
            last_live = k - 1 - np.argmax(live[:, ::-1, :], axis=1)
            open_ = np.take_along_axis(o, first_live[:, None, :], axis=1)[:, 0, :]
            close_ = np.take_along_axis(c, last_live[:, None, :], axis=1)[:, 0, :]
            with np.errstate(all="ignore"):
                high_ = np.nanmax(np.where(live, h, -np.inf), axis=1)
                low_ = np.nanmin(np.where(live, l, np.inf), axis=1)
                vol_ = np.nansum(np.where(live, vol, 0.0), axis=1)
            for a in (open_, close_, high_, low_, vol_):
                a[~any_live] = np.nan
            for name, a in (("open", open_), ("high", high_), ("low", low_), ("close", close_), ("volume", vol_),
                            ("traded", v.mean(axis=1))):
                res[name][a0:a1] = a
        idx = from_ns(ts[first_full:first_full + m * k][::k] + L)          # close time of each bar
        out = {name: pd.DataFrame(a, index=idx, columns=self.coins) for name, a in res.items()}
        self._cache[key] = out
        return out

    def close(self, freq: str = "1h", offset: str = "0min") -> pd.DataFrame:
        return self.bars(freq, offset)["close"]

    def dollar_volume(self, freq: str = "1d", offset: str = "0min") -> pd.DataFrame:
        """Traded dollars per bar (sum of 5-minute volume x close)."""
        key = ("dv", freq, offset)
        if key not in self._cache:
            g = self.grid()
            k = _minutes(freq) // 5
            L = k * cfg.BAR_NS
            off = int(pd.Timedelta(offset).value)
            ts = g["ts"]
            first_full = int(np.argmax((ts - off) % L == 0))
            m = (len(ts) - first_full) // k
            nC = len(self.coins)
            dv = np.empty((m, nC))
            step = max(1, _BLOCK_BARS // k)
            for a0 in range(0, m, step):
                a1 = min(m, a0 + step)
                rows = slice(first_full + a0 * k, first_full + a1 * k)
                c = np.asarray(g["close"][rows])
                x = np.nan_to_num(np.asarray(g["volume"][rows]) * c).reshape(a1 - a0, k, nC).sum(axis=1)
                x[np.isnan(c.reshape(a1 - a0, k, nC)).all(axis=1)] = np.nan
                dv[a0:a1] = x
            self._cache[key] = pd.DataFrame(dv, index=from_ns(ts[first_full:first_full + m * k][::k] + L),
                                            columns=self.coins)
        return self._cache[key]

    def traded_dollars(self, freq: str = "1h") -> pd.DataFrame:
        """Dollars traded in each coin's PERPETUAL per bar (hourly or coarser; index = close time of the bar).

        This is what the liquidity rule and the order-size check read. It equals dollar_volume() for every coin
        but SOL: the lab's SOL panel carries the SPOT market's volume before 2026-05 (measured: 17 to 32% of the
        perpetual's dollars in every year), so SOL's column is the real perpetual's hourly quote volume from the
        exchange's public archive (data/ext/deriv/perpkl_sol_1h), each hour known at its close. Before the
        perpetual existed the column is empty; an hour the archive lacks falls back to the panel's figure.
        (PROTOCOL, Additions, 2026-12-26.)
        """
        key = ("traded", freq)
        if key not in self._cache:
            m = _minutes(freq)
            if m % 60:
                raise ValueError("traded_dollars is hourly or coarser")
            dv = self.dollar_volume("1h").copy()
            p = cfg.EXT / "deriv" / "perpkl_sol_1h.parquet"
            if "sol" in dv.columns and p.exists():
                d = pd.read_parquet(p, columns=["ts", "quote_volume"])
                idx = pd.DatetimeIndex(d["ts"]).tz_convert("UTC").as_unit("ns") + pd.Timedelta("1h")
                q = pd.Series(d["quote_volume"].to_numpy(dtype=float), index=idx)
                q = q[(q.index <= self.end) & ~q.index.duplicated()].sort_index()
                if len(q):
                    real = q.reindex(dv.index)
                    sol = real.where(real.notna(), dv["sol"])
                    sol[dv.index < q.index[0]] = np.nan
                    dv["sol"] = sol
                else:                                              # the context ends before the perpetual existed
                    dv["sol"] = np.nan
            if m > 60:
                k = m // 60
                first = int(np.argmax((to_ns(dv.index) - cfg.BAR_NS * 12) % (cfg.BAR_NS * 12 * k) == 0))
                n = (len(dv) - first) // k
                a = dv.to_numpy()[first:first + n * k].reshape(n, k, dv.shape[1])
                dv = pd.DataFrame(np.nansum(a, axis=1), index=dv.index[first + k - 1:first + n * k:k], columns=dv.columns)
            self._cache[key] = dv
        return self._cache[key]

    # ------------------------------------------------------------------ funding
    def funding(self) -> pd.DataFrame:
        """Funding rate per settlement (index = settlement time; NaN where a coin had none then).

        A long pays rate x position value at each settlement; a short receives it.
        """
        if "funding" not in self._cache:
            s = _store(self._wide)
            # A settlement at time s is known at s and sits on the bar OPENING at s. So the rows shown are
            # the bars whose OPEN is <= end (one more than the closed bars when `end` is itself a
            # settlement time). Before 2026-12-26 06:30 UTC a context ending exactly on a settlement
            # dropped that settlement, while a longer context showed it for the same decision time: the
            # strengthened look-ahead test read that as a leak (false alarm on 8-hour decision grids).
            m = int(np.searchsorted(s["ts"], to_ns([self.end])[0], side="right"))
            fund = np.asarray(s["funding"][:m])[:, self._cols]
            if "fundset" in s:
                took_place = np.asarray(s["fundset"][:m])[:, self._cols] > 0     # a zero rate is still a rate
            else:
                took_place = fund != 0
            rows = np.flatnonzero(took_place.any(axis=1))
            vals = np.where(took_place[rows], fund[rows], np.nan)
            f = pd.DataFrame(vals, index=from_ns(np.asarray(s["ts"][:m])[rows]), columns=self.coins)
            self._cache["funding"] = f[f.index <= self.end]
        return self._cache["funding"]

    # ------------------------------------------------------------------ outside data
    def ext(self, pack: str, series: str) -> pd.DataFrame:
        """Outside series as known at `end`: index = available_at, columns = ts + value columns.

        Rows are ordered by the moment they became known. Use `.asof` / `ext_on` to line them up
        with decision times.
        """
        key = ("ext", pack, series)
        if key not in self._cache:
            if (pack, series) in BLOCKED_SERIES:
                raise PermissionError(f"{pack}/{series} is blocked: {BLOCKED_SERIES[(pack, series)]}")
            p = cfg.EXT / pack / f"{series}.parquet"
            df = pd.read_parquet(p)
            df = df.drop(columns=[c for c in BLOCKED_COLUMNS.get((pack, series), []) if c in df.columns])
            for c in ("ts", "available_at"):
                df[c] = pd.DatetimeIndex(df[c]).tz_convert("UTC").as_unit("ns")
            df = df[df["available_at"] <= self.end].sort_values(["available_at", "ts"], kind="stable")
            self._cache[key] = df.set_index("available_at")
        return self._cache[key]

    def ext_on(self, pack: str, series: str, index, col: str | None = None, max_age=None) -> pd.Series | pd.DataFrame:
        """The value for the LATEST PERIOD known at each time of `index` (backward as-of join).

        "Latest period" = the row with the newest `ts` among the rows published by then. A row that is
        published late (an old day completed weeks afterwards) never replaces a newer period that was
        already known; a restated value of the same period does replace it, from its own publication.
        max_age (e.g. "10D") blanks values whose publication is older than that at the decision time.
        """
        df = self.ext(pack, series)
        vals = [c for c in df.columns if c != "ts"]
        left = pd.DataFrame({"t": pd.DatetimeIndex(index).tz_convert("UTC").as_unit("ns")})
        right = df.reset_index()                                  # sorted by available_at, then ts
        right = right[right["ts"] >= right["ts"].cummax()]        # drop late arrivals of older periods
        right = right[~right["available_at"].duplicated(keep="last")]
        j = pd.merge_asof(left, right, left_on="t", right_on="available_at", direction="backward")
        if max_age is not None:
            old = (j["t"] - j["available_at"]) > pd.Timedelta(max_age)
            j.loc[old, vals] = np.nan
        j.index = pd.DatetimeIndex(index)
        out = j[vals]
        if col is not None:
            return out[col]
        return out[vals[0]] if len(vals) == 1 else out

    def ext_list(self) -> dict:
        out = {}
        if cfg.EXT.exists():
            for d in sorted(cfg.EXT.iterdir()):
                if d.is_dir():
                    out[d.name] = sorted(p.stem for p in d.glob("*.parquet"))
        return out
