"""Real Binance SPOT 5-minute bars on the lab's grid (data/panels/ts.npy, coin order lab.config.COINS).

    python -X utf8 scripts\\build_spot_panels.py             download what is missing, then build
    python -X utf8 scripts\\build_spot_panels.py --offline   rebuild from the local files only (no network)
    options:  --out DIR      write the panels somewhere else than data/panels
              --overwrite    allow replacing spot panel files that already exist (never while a job maps them)

Output: spot_open/high/low/close/volume/valid.npy (float64 [bars, coins]) and spot_meta.json.
Conventions of the perpetual panels (lab/build_panels.py): bar OPEN time; before the coin's first spot bar NaN
(valid 0); a hole inside its life is open = high = low = close = previous close, volume 0, valid 0;
volume in the base coin. A coin without a Binance spot market stays NaN throughout.

Downloads are kept under data/spot_raw/<SYM>/ and never fetched twice: monthly archive files, daily files (the
running month, a month without a monthly file, days with holes), REST klines for what the archive lacks (api/),
and `.missing` markers for archive files that answered 404. HTTP 418 or 429 stops all further requests.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.config import COINS, DATA, PANELS, SYMBOL  # noqa: E402

RAWDIR = DATA / "spot_raw"
ARCHIVE = "https://data.binance.vision/data/spot"
API = "https://api.binance.com/api/v3"
STEP_MS = 300_000
FIELDS = ("open", "high", "low", "close", "volume")
TIMEOUT = 60
WORKERS = 4

_stop = threading.Event()
_local = threading.local()


class RateLimited(RuntimeError):
    pass


def _get(url: str, params: dict | None = None) -> requests.Response:
    """GET with a timeout and a few retries. 418 / 429 sets the stop flag: no request is sent after it."""
    if not hasattr(_local, "s"):
        _local.s = requests.Session()
    last = None
    for attempt in range(5):
        if _stop.is_set():
            raise RateLimited("stopped after HTTP 418/429")
        try:
            r = _local.s.get(url, params=params, timeout=TIMEOUT)
        except requests.RequestException as e:
            last = repr(e)
            time.sleep(2 + 3 * attempt)
            continue
        if r.status_code in (418, 429):
            _stop.set()
            raise RateLimited(f"HTTP {r.status_code} from {url}: all requests stopped")
        if r.status_code >= 500:
            last = f"HTTP {r.status_code}"
            time.sleep(2 + 3 * attempt)
            continue
        return r
    raise RuntimeError(f"gave up on {url}: {last}")


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, path)


# ------------------------------------------------------------------ parsing
def _parse_zip(path: Path) -> np.ndarray:
    """[n, 6]: open time in ms, open, high, low, close, base volume."""
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    if not raw.strip():
        return np.empty((0, 6))
    skip = 0 if raw[:1].isdigit() else 1                      # some files carry a header row
    a = np.loadtxt(io.BytesIO(raw), delimiter=",", usecols=range(6), skiprows=skip, ndmin=2, dtype=np.float64)
    if a[:, 0].max() > 1e14:                                  # microseconds (2025-01-01 on)
        a[:, 0] = np.floor_divide(a[:, 0], 1000)
    return a


def _parse_api(path: Path) -> np.ndarray:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not rows:
        return np.empty((0, 6))
    return np.array([[float(x) for x in r[:6]] for r in rows], dtype=np.float64)


# ------------------------------------------------------------------ downloading
def _status(sym: str, offline: bool) -> dict:
    """Does the spot market exist, and when did its first 5-minute bar open?"""
    f = RAWDIR / sym / "status.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    if offline:
        raise FileNotFoundError(f"{f} missing: run once with the network")
    r = _get(f"{API}/exchangeInfo", {"symbol": sym})
    if r.status_code == 400 and r.json().get("code") == -1121:
        out = {"symbol": sym, "spot_market": False, "note": "exchangeInfo: invalid symbol (-1121)"}
    else:
        r.raise_for_status()
        info = r.json()["symbols"][0]
        k = _get(f"{API}/klines", {"symbol": sym, "interval": "5m", "startTime": 0, "limit": 1})
        k.raise_for_status()
        out = {"symbol": sym, "spot_market": True, "status": info["status"], "first_open_ms": int(k.json()[0][0])}
    out["checked_at"] = datetime.now(timezone.utc).isoformat()
    _write_atomic(f, json.dumps(out, indent=1).encode())
    return out


def _fetch_zip(sym: str, kind: str, stamp: str) -> str:
    """kind 'monthly' (stamp YYYY-MM) or 'daily' (YYYY-MM-DD). Returns 'have', 'got' or 'missing'."""
    name = f"{sym}-5m-{stamp}.zip"
    f = RAWDIR / sym / name
    miss = RAWDIR / sym / (name + ".missing")
    if f.exists():
        return "have"
    if miss.exists():
        return "missing"
    r = _get(f"{ARCHIVE}/{kind}/klines/{sym}/5m/{name}")
    if r.status_code == 404:
        # a file of the last few days (or of the month just ended) may simply not be published yet
        d = datetime.strptime(stamp + ("-28" if kind == "monthly" else ""), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) - d > timedelta(days=12 if kind == "monthly" else 3):
            _write_atomic(miss, b"404")
        return "missing"
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        if z.testzip() is not None:
            raise RuntimeError(f"damaged download: {name}")
    _write_atomic(f, r.content)
    return "got"


def _many(jobs: list[tuple[str, str, str]]) -> dict[str, int]:
    count = {"have": 0, "got": 0, "missing": 0}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for res in ex.map(lambda j: _fetch_zip(*j), jobs):
            count[res] += 1
    return count


def _months(a_ms: int, b_ms: int) -> list[str]:
    a = datetime.fromtimestamp(a_ms / 1000, tz=timezone.utc)
    b = datetime.fromtimestamp(b_ms / 1000, tz=timezone.utc)
    y, m, out = a.year, a.month, []
    while (y, m) <= (b.year, b.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _day(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def _days_of_month(month: str, a_ms: int, b_ms: int) -> list[str]:
    d = datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=timezone.utc)
    out = []
    while d.strftime("%Y-%m") == month:
        s = d.strftime("%Y-%m-%d")
        if _day(a_ms) <= s <= _day(b_ms):
            out.append(s)
        d += timedelta(days=1)
    return out


# ------------------------------------------------------------------ assembling one coin
def _load(sym: str) -> tuple[np.ndarray, dict]:
    """All local rows of a symbol, one per open time (monthly file first, then daily, then API)."""
    d = RAWDIR / sym
    monthly = sorted(p for p in d.glob(f"{sym}-5m-*.zip") if len(p.stem) == len(sym) + 11)
    daily = sorted(p for p in d.glob(f"{sym}-5m-*.zip") if len(p.stem) == len(sym) + 14)
    api = sorted((d / "api").glob("*.json"))
    parts, src = [], []
    for rank, (files, parse) in enumerate(((monthly, _parse_zip), (daily, _parse_zip), (api, _parse_api))):
        for p in files:
            a = parse(p)
            parts.append(a)
            src.append(np.full(len(a), rank))
    a = np.concatenate(parts) if parts else np.empty((0, 6))
    src = np.concatenate(src) if src else np.empty(0, dtype=int)
    off = a[:, 0].astype("int64") % STEP_MS != 0
    note = {"monthly_files": len(monthly), "daily_files": len(daily), "api_files": len(api),
            "rows_off_the_5m_grid_dropped": int(off.sum())}
    a, src = a[~off], src[~off]
    order = np.lexsort((src, a[:, 0]))
    a, src = a[order], src[order]
    keep = np.ones(len(a), dtype=bool)
    keep[1:] = a[1:, 0] != a[:-1, 0]
    a, src = a[keep], src[keep]
    note["rows_from"] = {n: int((src == i).sum()) for i, n in enumerate(("monthly", "daily", "api"))}
    return a, note


def _missing(a: np.ndarray, life: np.ndarray) -> np.ndarray:
    return life[~np.isin(life, a[:, 0].astype("int64"))]


def download(sym: str, first_ms: int, g0: int, g1: int) -> None:
    start = max(first_ms, g0)
    running = _months(g1, g1)[0]
    months = [m for m in _months(start, g1) if m != running]
    print(f"  {sym:12s} monthly {_many([(sym, 'monthly', m) for m in months])}", flush=True)
    days = _days_of_month(running, start, g1)
    for m in months:                                    # a past month without a monthly file: take its days
        if not (RAWDIR / sym / f"{sym}-5m-{m}.zip").exists():
            days += _days_of_month(m, start, g1)
    print(f"  {sym:12s} daily   {_many([(sym, 'daily', d) for d in days])}", flush=True)

    life = np.arange(start, g1 + STEP_MS, STEP_MS, dtype="int64")
    a, _ = _load(sym)
    holes = _missing(a, life)
    if len(holes):                                      # days with holes: the daily file may have them
        extra = sorted({_day(int(t)) for t in holes} - set(days))
        if extra:
            print(f"  {sym:12s} patch   {_many([(sym, 'daily', d) for d in extra])}", flush=True)
            a, _ = _load(sym)
            holes = _missing(a, life)

    # what the archive still lacks (and the last hours): REST klines. Each window is asked once.
    asked_file = RAWDIR / sym / "api_asked.json"
    asked = set(json.loads(asked_file.read_text()) if asked_file.exists() else [])
    todo = [int(t) for t in holes if int(t) not in asked]
    calls = 0
    while todo:
        s = todo[0]
        r = _get(f"{API}/klines", {"symbol": sym, "interval": "5m", "startTime": s, "endTime": g1, "limit": 1000})
        r.raise_for_status()
        rows = r.json()
        calls += 1
        covered = int(rows[-1][0]) if len(rows) == 1000 else g1
        if rows:
            _write_atomic(RAWDIR / sym / "api" / f"{s}_{covered}.json", json.dumps(rows).encode())
        # an empty answer about the last day is not proof that the bar will never exist
        asked |= {t for t in todo if t <= covered and t < time.time() * 1000 - 86_400_000}
        todo = [t for t in todo if t > covered]
        time.sleep(0.25)
    _write_atomic(asked_file, json.dumps(sorted(asked)).encode())
    print(f"  {sym:12s} rest api calls {calls}", flush=True)


def build(out: Path, offline: bool, overwrite: bool) -> None:
    ts = np.load(PANELS / "ts.npy")
    grid = ts // 1_000_000
    n, g0, g1 = len(grid), int(grid[0]), int(grid[-1])
    assert np.all(np.diff(grid) == STEP_MS)
    names = [f"spot_{k}.npy" for k in FIELDS] + ["spot_valid.npy", "spot_meta.json"]
    there = [x for x in names if (out / x).exists()]
    if there and not overwrite:
        raise SystemExit(f"{out} already holds {there}: use --overwrite (only when no job has them mapped)")

    fields = {k: np.full((n, len(COINS)), np.nan) for k in FIELDS}
    valid = np.zeros((n, len(COINS)), dtype=np.float64)
    per_coin: dict[str, dict] = {}
    for j, c in enumerate(COINS):
        sym = SYMBOL[c]
        st = _status(sym, offline)
        if not st["spot_market"] or st["first_open_ms"] > g1:
            per_coin[c] = {"symbol": sym, "first_bar": None, "last_bar": None, "bars": 0, "holes_in_life": 0,
                           "days_with_holes": [], "source": {"note": st.get("note", "listed after the grid ends")}}
            continue
        if not offline:
            download(sym, st["first_open_ms"], g0, g1)
        a, note = _load(sym)
        t = a[:, 0].astype("int64")
        inside = (t >= g0) & (t <= g1)
        idx = (t[inside] - g0) // STEP_MS
        for i, k in enumerate(FIELDS):
            fields[k][idx, j] = a[inside, i + 1]
        valid[idx, j] = 1.0
        first = int(idx.min())

        # holes inside the coin's life: flat bar at the previous close (which may lie before the grid)
        life0 = max(st["first_open_ms"], g0)
        start = (life0 - g0) // STEP_MS
        before = a[t < g0]
        prev = float(before[-1, 4]) if len(before) else np.nan
        cl = fields["close"][:, j]
        have = np.where(valid[:, j] == 1, np.arange(n), -1)
        have = np.maximum.accumulate(have)
        filled = np.where(have >= 0, cl[np.maximum(have, 0)], prev)
        if np.isnan(filled[start:]).any():
            start = first                               # nothing to carry forward before the first bar
        hole = (valid[:, j] == 0) & (np.arange(n) >= start)
        for k in ("open", "high", "low", "close"):
            fields[k][hole, j] = filled[hole]
        fields["volume"][hole, j] = 0.0

        hole_days: dict[str, int] = {}
        for ms in grid[hole]:
            hole_days[_day(int(ms))] = hole_days.get(_day(int(ms)), 0) + 1
        iso = lambda i: datetime.fromtimestamp(int(grid[i]) / 1000, tz=timezone.utc).isoformat()
        per_coin[c] = {"symbol": sym, "spot_listing": datetime.fromtimestamp(st["first_open_ms"] / 1000,
                                                                               tz=timezone.utc).isoformat(),
                       "first_bar": iso(min(start, first)), "last_bar": iso(int(idx.max())),
                       "bars": int(valid[:, j].sum()), "holes_in_life": int(hole.sum()),
                       "zero_volume_real_bars": int(((valid[:, j] == 1) & (fields["volume"][:, j] == 0)).sum()),
                       "days_with_holes": hole_days, "source": note}
        print(f"  {c:9s} bars {per_coin[c]['bars']:>8,}  first {per_coin[c]['first_bar'][:16]}  "
              f"last {per_coin[c]['last_bar'][:16]}  holes {per_coin[c]['holes_in_life']}", flush=True)

    out.mkdir(parents=True, exist_ok=True)
    for k, arr in list(fields.items()) + [("valid", valid)]:
        buf = io.BytesIO()
        np.save(buf, arr)
        _write_atomic(out / f"spot_{k}.npy", buf.getvalue())
    meta = {"coins": COINS, "n_bars": n, "grid_start": datetime.fromtimestamp(g0 / 1000, tz=timezone.utc).isoformat(),
            "grid_end_bar_open": datetime.fromtimestamp(g1 / 1000, tz=timezone.utc).isoformat(),
            "source": {"market": "Binance SPOT, 5-minute klines, <COIN>USDT",
                       "archive": ARCHIVE + "/{monthly,daily}/klines/<SYM>/5m/", "rest": API + "/klines",
                       "conventions": "bar open time; before the first bar NaN; hole = previous close, volume 0, "
                                      "valid 0; volume in base coin"},
            "per_coin": per_coin, "built_at": datetime.now(timezone.utc).isoformat()}
    _write_atomic(out / "spot_meta.json", json.dumps(meta, indent=1).encode())
    print(f"written to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="rebuild from data/spot_raw only")
    ap.add_argument("--out", type=Path, default=PANELS)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    try:
        build(args.out, args.offline, args.overwrite)
    except RateLimited as e:
        print(f"RATE LIMITED: {e}")
        sys.exit(3)
