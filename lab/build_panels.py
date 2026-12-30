"""Build the lab's aligned 5-minute panels from the owner's raw store (read-only).

    python -m lab.build_panels            (re-run after every raw-data refresh)

Output in data/panels/:  ts.npy (bar OPEN time, int64 ns UTC), open/high/low/close/volume.npy [n, coins],
valid.npy (1 = a real traded bar), funding.npy (rate charged at the START of that bar, else 0), meta.json.

Holes inside a coin's life are patched from Binance's public DAILY archive files where they exist
(the monthly files that fed the raw store lack a few days); what cannot be patched is kept as a flat
bar with valid = 0 and listed in meta.json. The raw store itself is never touched.
"""
from __future__ import annotations

import io
import json
import time
import zipfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

from .config import BAR_NS, COINS, PANELS, RAW, SYMBOL

DAILY_URL = "https://data.binance.vision/data/futures/um/daily/klines/{sym}/5m/{sym}-5m-{day}.zip"
FUNDING_URL = "https://fapi.binance.com/fapi/v1/fundingRate"
CACHE = PANELS / "_patch_cache"


def _load_raw(coin: str) -> pd.DataFrame:
    df = pd.read_parquet(RAW / f"{coin}_5m_binance_perp.parquet")
    df = df.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)
    return df[["timestamp", "open", "high", "low", "close", "volume"]]


def _fetch_day(sym: str, day: str) -> pd.DataFrame | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{sym}-5m-{day}.parquet"
    miss = CACHE / f"{sym}-5m-{day}.missing"
    if f.exists():
        return pd.read_parquet(f)
    if miss.exists():
        return None
    for attempt in range(4):
        try:
            r = requests.get(DAILY_URL.format(sym=sym, day=day), timeout=30)
        except requests.RequestException:
            time.sleep(2 + 2 * attempt)
            continue
        if r.status_code == 404:
            miss.write_text("404")
            return None
        if r.status_code == 200:
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                raw = z.read(z.namelist()[0]).decode()
            rows = [ln.split(",") for ln in raw.strip().splitlines()]
            if rows and not rows[0][0].isdigit():
                rows = rows[1:]
            df = pd.DataFrame(rows).iloc[:, :6]
            df.columns = ["timestamp", "open", "high", "low", "close", "volume"]
            df = df.astype({"timestamp": "int64", "open": float, "high": float, "low": float,
                            "close": float, "volume": float})
            df.to_parquet(f, index=False)
            time.sleep(0.25)
            return df
        time.sleep(2 + 2 * attempt)
    return None


def _patch(coin: str, df: pd.DataFrame, grid_ms: np.ndarray) -> tuple[pd.DataFrame, list[dict]]:
    """Fill missing bars between the coin's first and last bar from the daily archive."""
    have = set(df["timestamp"].tolist())
    first, last = int(df["timestamp"].iloc[0]), int(df["timestamp"].iloc[-1])
    life = grid_ms[(grid_ms >= first) & (grid_ms <= last)]
    missing = np.array([t for t in life if t not in have], dtype="int64")
    log: list[dict] = []
    if len(missing) == 0:
        return df, log
    days = sorted({datetime.fromtimestamp(t / 1000, tz=timezone.utc).strftime("%Y-%m-%d") for t in missing})
    add = []
    for day in days:
        got = _fetch_day(SYMBOL[coin], day)
        if got is not None:
            add.append(got)
    n_before = len(missing)
    if add:
        extra = pd.concat(add, ignore_index=True)
        extra = extra[extra["timestamp"].isin(set(missing.tolist()))]
        df = (pd.concat([df, extra], ignore_index=True).drop_duplicates("timestamp")
              .sort_values("timestamp").reset_index(drop=True))
        have = set(df["timestamp"].tolist())
        missing = np.array([t for t in life if t not in have], dtype="int64")
    log.append({"coin": coin, "missing_bars_raw": int(n_before), "patched": int(n_before - len(missing)),
                "still_missing": int(len(missing)), "days_touched": days[:40]})
    return df, log


def _funding(coin: str) -> pd.DataFrame:
    p = RAW / f"funding_binance_{coin}usdt.parquet"
    if p.exists():
        df = pd.read_parquet(p)[["timestamp_ms", "funding_rate"]]
    else:  # not in the owner's store (fartcoin): fetch into the lab's own folder
        own = PANELS / f"funding_{coin}.parquet"
        rows, cursor = [], 1_567_296_000_000          # 2019-09-01: startTime=0 is ignored by the API
        if own.exists():
            old = pd.read_parquet(own)
            rows = old.to_dict("records")
            cursor = int(old["timestamp_ms"].max()) + 1
        while True:
            r = requests.get(FUNDING_URL, params={"symbol": SYMBOL[coin], "startTime": cursor, "limit": 1000},
                             timeout=30)
            r.raise_for_status()
            page = r.json()
            if not page:
                break
            rows += [{"timestamp_ms": int(x["fundingTime"]), "funding_rate": float(x["fundingRate"])} for x in page]
            if len(page) < 1000:
                break
            cursor = int(page[-1]["fundingTime"]) + 1
            time.sleep(0.5)
        df = pd.DataFrame(rows).drop_duplicates("timestamp_ms").sort_values("timestamp_ms")
        df.to_parquet(own, index=False)
    return df


def build_fundset() -> None:
    """fundset.npy: 1 where a funding settlement took place for that coin (so a rate of exactly zero is kept).

    Written on its own, without touching the other panel files (they may be memory-mapped by running jobs).
    """
    ts = np.load(PANELS / "ts.npy")
    grid_ms = ts // 1_000_000
    pos = pd.Series(np.arange(len(grid_ms)), index=grid_ms)
    out = np.zeros((len(grid_ms), len(COINS)), dtype=np.float64)
    fund = np.load(PANELS / "funding.npy", mmap_mode="r")
    for j, c in enumerate(COINS):
        f = _funding(c)
        ft = ((f["timestamp_ms"].to_numpy() + 150_000) // 300_000) * 300_000
        fi = pos.reindex(ft).to_numpy()
        okf = ~np.isnan(fi)
        rows = fi[okf].astype(int)
        out[rows, j] = 1.0
        rates = f["funding_rate"].to_numpy()[okf]
        same = np.allclose(np.asarray(fund[rows, j]), rates)
        zeros = int((rates == 0).sum())
        print(f"  {c:9s} settlements {len(rows):6d}  of which rate exactly zero {zeros:5d}  panel agrees {same}")
    np.save(PANELS / "fundset.npy", out)


def main() -> None:
    PANELS.mkdir(parents=True, exist_ok=True)
    raw = {c: _load_raw(c) for c in COINS}
    start_ms = min(int(d["timestamp"].iloc[0]) for d in raw.values())
    end_ms = min(int(d["timestamp"].iloc[-1]) for d in raw.values())     # last bar every coin has
    grid_ms = np.arange(start_ms, end_ms + 1, 300_000, dtype="int64")
    n = len(grid_ms)
    pos = pd.Series(np.arange(n), index=grid_ms)

    fields = {k: np.full((n, len(COINS)), np.nan) for k in ("open", "high", "low", "close", "volume")}
    valid = np.zeros((n, len(COINS)), dtype=np.float64)
    funding = np.zeros((n, len(COINS)), dtype=np.float64)
    patch_log, listing, fund_note = [], {}, {}

    for j, c in enumerate(COINS):
        df, log = _patch(c, raw[c], grid_ms)
        patch_log += log
        df = df[(df["timestamp"] >= start_ms) & (df["timestamp"] <= end_ms)]
        idx = pos.reindex(df["timestamp"].to_numpy()).to_numpy()
        ok = ~np.isnan(idx)
        idx = idx[ok].astype(int)
        for k in fields:
            fields[k][idx, j] = df[k].to_numpy()[ok]
        valid[idx, j] = 1.0
        first = idx.min()
        listing[c] = pd.Timestamp(int(grid_ms[first]), unit="ms", tz="UTC").isoformat()
        # holes inside the coin's life: flat bar at the previous close, volume 0, valid 0
        cl = pd.Series(fields["close"][:, j]).ffill().to_numpy()
        hole = (valid[:, j] == 0) & (np.arange(n) > first)
        for k in ("open", "high", "low", "close"):
            fields[k][hole, j] = cl[hole]
        fields["volume"][hole, j] = 0.0

        f = _funding(c)
        ft = ((f["timestamp_ms"].to_numpy() + 150_000) // 300_000) * 300_000     # snap to the 5-minute grid
        fi = pos.reindex(ft).to_numpy()
        okf = ~np.isnan(fi)
        funding[fi[okf].astype(int), j] = f["funding_rate"].to_numpy()[okf]
        gaps_h = np.diff(np.sort(ft[okf])) / 3_600_000
        fund_note[c] = {"settlements": int(okf.sum()), "first": pd.Timestamp(int(ft[okf].min()), unit="ms", tz="UTC").isoformat(),
                        "interval_hours_seen": sorted({float(x) for x in np.round(gaps_h, 2) if x <= 24})[:6]}

    ts_ns = grid_ms * 1_000_000
    np.save(PANELS / "ts.npy", ts_ns)
    for k, a in fields.items():
        np.save(PANELS / f"{k}.npy", a)
    np.save(PANELS / "valid.npy", valid)
    np.save(PANELS / "funding.npy", funding)

    T = pd.Timestamp(int(ts_ns[-1] + BAR_NS), unit="ns", tz="UTC")
    from . import config as _cfg
    H = _cfg.H()                                   # the seal is a constant: a data refresh never moves it
    meta = {"T": T.isoformat(), "H": H.isoformat(), "grid_start": pd.Timestamp(int(ts_ns[0]), unit="ns", tz="UTC").isoformat(),
            "n_bars": int(n), "coins": COINS, "listing": listing, "funding": fund_note, "patch_log": patch_log,
            "invalid_bars_in_life": {c: int(((valid[:, j] == 0) & (np.arange(n) > np.argmax(valid[:, j]))).sum())
                                     for j, c in enumerate(COINS)},
            "built_at": datetime.now(timezone.utc).isoformat()}
    (PANELS / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"panels: {n:,} bars x {len(COINS)} coins   T = {T}   H = {H}")
    for c in COINS:
        print(f"  {c:9s} listed {listing[c][:16]}  invalid bars in life {meta['invalid_bars_in_life'][c]:>5}  funding {fund_note[c]}")
    for row in patch_log:
        print("  patch:", {k: v for k, v in row.items() if k != "days_touched"}, "days:", row["days_touched"][:8])


if __name__ == "__main__":
    main()
