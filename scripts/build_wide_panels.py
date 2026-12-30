"""Build data/panels_wide/: the lab's second panel store (9 main coins + every large crypto perp ever listed).

    python -X utf8 scripts/build_wide_panels.py                   list, download, screen, build, verify
    python -X utf8 scripts/build_wide_panels.py --offline         rebuild from data/wide_raw, no network
    python -X utf8 scripts/build_wide_panels.py --stage screen    only the universe screen (daily klines)
    ... --overwrite                                               needed when a store already exists

Only source: the public archive data.binance.vision (and its S3 file listing). No exchange API.
Bars the kline files get wrong (short or flat filler bars although trades took place; daily, monthly and often
the 1d file carry the same fault) are rebuilt from the daily aggTrades files: see "aggTrades repair" below.
data/panels/ is only read.  The READY file is NOT written here (the lead adds it after the audit).
Same array format and meaning as lab/build_panels.py.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import unescape

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "data" / "panels"
OUT = ROOT / "data" / "panels_wide"
RAW = ROOT / "data" / "wide_raw"
REPORT = ROOT / "research" / "_wide_pack"
CACHE = ROOT / "scratch" / "wide_pack" / "cache"

LIST_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILE_URL = "https://data.binance.vision/data/futures/um/"
BASE = "data/futures/um/"
BAR_MS = 300_000
DAY_MS = 86_400_000
FIELDS = ("open", "high", "low", "close", "volume", "valid", "funding", "fundset")
WORKERS = 16

THRESHOLD = 100e6                     # median daily quote volume over a trailing 30 days
WINDOW = 30
FROM_DAY = "2020-01-01"

MAIN_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "BNBUSDT", "HYPEUSDT",
                "FARTCOINUSDT"]
# ---- exclusions by underlying (hand-classified; see BUILD.md) ----------------------------------------------
STABLE_FIAT = {"USDC", "BUSD", "TUSD", "FDUSD", "USDP", "DAI", "USDE", "USD1", "UST", "USTC_", "EUR", "GBP", "AUD",
               "JPY", "TRY", "BRL", "EURI", "AEUR", "XUSD", "RLUSD", "PYUSD", "USDS", "BFUSD", "U"}
BASKETS = {"BTCDOM", "DEFI", "BLUEBIRD", "FOOTBALL", "ALL"}
NOT_CRYPTO: dict[str, str] = {        # base -> what it is (every non-crypto name that reached the volume bar)
    **{b: "metal" for b in ("XAU", "XAG")},
    "PAXG": "gold-backed token (underlying is a metal)",
    **{b: "oil" for b in ("BZ", "CL")},
    **{b: "stock" for b in ("TSLA", "INTC", "CRCL", "MSTR", "GOOGL", "NVDA", "MU", "SNDK", "AMD", "MRVL", "NBIS",
                            "SAMSUNG", "SKHYNIX", "SKHY", "SPCX")},
    **{b: "fund (ETF, plain or leveraged)" for b in ("EWY", "QQQ", "SPY", "SOXL", "SOXS", "DRAM", "KORU", "TQQQ",
                                                     "SNXX", "MUU")},
}

# A symbol name that was used twice for DIFFERENT contracts: each life is judged (and stored) on its own.
# symbol -> [(lab name, first day or None, end day (exclusive) or None, what it is, non-crypto reason or None)]
SEGMENTS: dict[str, list[tuple]] = {
    "ANTUSDT": [("ant", None, "2026-01-01", "Aragon", None),
                ("ant_2026", "2026-01-01", None, "relisting of the ticker for a non-crypto underlying",
                 "not a crypto asset: stock-like (weekend volume about 0.1 of weekdays, listed 2026-11)")],
    "LITUSDT": [("lit", None, "2025-06-01", "Litentry", None),
                ("lit_2025", "2025-06-01", None, "Lighter", None)],
    "PUMPUSDT": [("pump_btc", None, "2025-07-01", "PumpBTC (the symbol was later renamed PUMPBTC)", None),
                 ("pump", "2025-07-01", None, "pump.fun", None)],
    "BNXUSDT": [("bnx_presplit", None, "2023-02-15", "BinaryX before its 1:100 unit change", None),
                ("bnx", "2023-02-15", None, "BinaryX after its 1:100 unit change", None)],
}

# ---- aggTrades repair --------------------------------------------------------------------------------------
# Market-wide faults of the kline files, found by the audit of 2026-12-26 (UTC bar open times, both ends included).
AGG_WINDOWS = {"2023-11-14": [("11:35", "11:35")],
               "2024-10-28": [("19:55", "21:10")],
               "2025-01-14": [("13:30", "13:30"), ("15:00", "15:00")],
               "2025-01-29": [("01:20", "02:40")]}
# A coin-day is compared with its trade record when it lies on a known fault day, has a zero-volume or missing bar
# (but is not wholly without trades), or its 5-minute volume is short of the 1d kline by more than AGG_SHORT_1D.
# A bar is rebuilt when the trades hold MORE volume than the kline:
#   inside a known window: by any amount above rounding;
#   elsewhere: by more than AGG_TOL_OUT AND something else shows that the kline is at fault - it is a zero-volume or
#   missing bar, or the whole day is short of the 1d kline, or it touches a bar that is being rebuilt.
# The second condition matters: the trade files also hold the SETTLEMENT trades of a contract being closed (in the
# bar of the delisting, often 100 to 100,000 times the kline volume), which neither the 5m nor the 1d klines count.
# (Smaller differences go both ways and are left as the archive has them.)
AGG_SHORT_1D = 0.001
AGG_TOL_IN = 1e-6
AGG_TOL_OUT = 0.02

_tl = threading.local()
OFFLINE = False
CHECKSUM_FAILS: list[str] = []


# ------------------------------------------------------------------------------------------------ network
def _session() -> requests.Session:
    s = getattr(_tl, "s", None)
    if s is None:
        s = _tl.s = requests.Session()
    return s


def _get(url: str, params: dict | None = None) -> requests.Response | None:
    """200 response, None on 404, raises after repeated failures."""
    if OFFLINE:
        raise RuntimeError("network use in --offline mode")
    last = ""
    for attempt in range(6):
        try:
            r = _session().get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
            last = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            last = type(e).__name__
            _tl.s = None
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"download failed ({last}): {url}")


def s3_list(prefix: str, delimiter: str | None = None, marker: str | None = None) -> tuple[list[str], list[str]]:
    keys, prefixes = [], []
    while True:
        p = {"prefix": prefix}
        if delimiter:
            p["delimiter"] = delimiter
        if marker:
            p["marker"] = marker
        r = _get(LIST_URL, p)
        x = r.content.decode("utf-8")
        k = [unescape(v) for v in re.findall(r"<Key>(.*?)</Key>", x)]
        c = [unescape(v) for v in re.findall(r"<CommonPrefixes><Prefix>(.*?)</Prefix>", x)]
        keys += k
        prefixes += c
        if "<IsTruncated>true</IsTruncated>" not in x:
            return keys, prefixes
        nm = re.search(r"<NextMarker>(.*?)</NextMarker>", x)
        marker = unescape(nm.group(1)) if nm else (k[-1] if k else c[-1])


def _sha_ok(path: Path) -> bool:
    ck = path.with_name(path.name + ".CHECKSUM")
    if not path.exists() or not ck.exists():
        return False
    want = ck.read_text(encoding="utf-8").split()[0].lower()
    return hashlib.sha256(path.read_bytes()).hexdigest() == want


def fetch(rel: str) -> Path | None:
    """rel = 'monthly/klines/SYM/5m/SYM-5m-2026-11.zip'. Verified local copy, or None if the archive has none."""
    path = RAW / rel
    if _sha_ok(path):
        return path
    miss = path.with_name(path.name + ".missing")
    if OFFLINE or miss.exists():
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    url = FILE_URL + quote(rel)
    for attempt in range(4):
        ck = _get(url + ".CHECKSUM")
        r = _get(url) if ck is not None else None
        if ck is None or r is None:
            miss.write_text("404")
            return None
        if hashlib.sha256(r.content).hexdigest() == ck.text.split()[0].lower():
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(r.content)
            tmp.replace(path)
            path.with_name(path.name + ".CHECKSUM").write_text(ck.text, encoding="utf-8")
            return path
        time.sleep(2 + 2 * attempt)
    CHECKSUM_FAILS.append(rel)
    return None


def fetch_many(rels: list[str], label: str) -> None:
    for r in rels:                       # these come from a fresh listing: an old "404" note must not block them
        (RAW / (r + ".missing")).unlink(missing_ok=True)
    t0, done = time.time(), 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for _ in ex.map(fetch, rels):
            done += 1
            if done % 2000 == 0:
                print(f"  {label}: {done}/{len(rels)}  {time.time() - t0:.0f}s", flush=True)
    print(f"  {label}: {len(rels)} files done in {time.time() - t0:.0f}s", flush=True)


# ------------------------------------------------------------------------------------------------ listing
def _zip_rels(keys: list[str]) -> list[str]:
    return sorted(k[len(BASE):] for k in keys if k.endswith(".zip"))


def _listing_path() -> Path:
    return RAW / "listing.json"


def load_listing() -> dict:
    p = _listing_path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"symbols": [], "files": {}}


def save_listing(lst: dict) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    tmp = _listing_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(lst, ensure_ascii=False), encoding="utf-8")
    tmp.replace(_listing_path())


def list_symbols() -> list[str]:
    out = set()
    for period in ("monthly", "daily"):
        _, pre = s3_list(f"{BASE}{period}/klines/", delimiter="/")
        out |= {p.rstrip("/").split("/")[-1] for p in pre}
    return sorted(out)


def list_klines(sym: str, tf: str) -> tuple[list[str], list[str]]:
    """(base, every daily zip): base = all monthly zips plus the daily zips of the days after the last monthly month."""
    m, _ = s3_list(f"{BASE}monthly/klines/{sym}/{tf}/")
    d, _ = s3_list(f"{BASE}daily/klines/{sym}/{tf}/")
    monthly, daily = _zip_rels(m), _zip_rels(d)
    last = monthly[-1][-11:-4] if monthly else ""                        # 'YYYY-MM'
    return monthly + [r for r in daily if r[-14:-7] > last], daily


def gap_dailies(base: list[str], daily: list[str], bars_per_day: int) -> list[str]:
    """Daily zips of the days for which the base files hold fewer than a full day of bars (a monthly file can
    lack days: at the start or end of a contract's life, or in the middle)."""
    a = read_klines(base)
    days, n = np.unique((a[:, 0] // DAY_MS).astype(np.int64), return_counts=True)
    full = {day_str(d * DAY_MS) for d, k in zip(days, n) if k >= bars_per_day}
    have = set(base)
    return [r for r in daily if r not in have and r[-14:-4] not in full]


def list_funding(sym: str) -> list[str]:
    m, _ = s3_list(f"{BASE}monthly/fundingRate/{sym}/")
    d, _ = s3_list(f"{BASE}daily/fundingRate/{sym}/")
    return _zip_rels(m) + _zip_rels(d)


# ------------------------------------------------------------------------------------------------ parsing
def _csv(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as z:
        txt = z.read(z.namelist()[0]).decode("utf-8-sig")
    lines = txt.split()
    if lines and not lines[0][0].isdigit():
        lines = lines[1:]
    return lines


def read_klines(rels: list[str]) -> np.ndarray:
    """[n, 7]: open_ms, open, high, low, close, volume, quote_volume. Later files win on equal timestamps."""
    parts = []
    for rel in rels:
        path = RAW / rel
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            raw = z.read(z.namelist()[0])
        if not raw.strip():
            continue
        skip = 0 if raw.lstrip()[:1].isdigit() else 1
        a = pd.read_csv(io.BytesIO(raw), header=None, skiprows=skip, usecols=[0, 1, 2, 3, 4, 5, 7],
                        dtype=np.float64).to_numpy()
        a[a[:, 0] > 1e14, 0] = np.floor(a[a[:, 0] > 1e14, 0] / 1000)     # microseconds -> milliseconds
        parts.append(a)
    if not parts:
        return np.empty((0, 7))
    a = np.concatenate(parts)
    order = np.argsort(a[:, 0], kind="stable")
    a = a[order]
    keep = np.append(a[1:, 0] != a[:-1, 0], True)
    return a[keep]


def day_str(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


def iso(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


# ------------------------------------------------------------------------------------------------ universe
def category(sym: str) -> str | None:
    """Reason to leave a symbol out by what it is (None = a candidate)."""
    if "SETTLE" in sym:
        return "archive stub of a settled contract (empty, or a copy of the base symbol's early history)"
    if "_" in sym:
        return "dated delivery contract (underscore in the symbol)"
    if not sym.endswith("USDT"):
        return "not USDT-margined"
    base = sym[:-4]
    if sym in MAIN_SYMBOLS:
        return "already in the main store"
    if base in STABLE_FIAT:
        return "stablecoin or fiat underlying"
    if base in BASKETS:
        return "basket or index"
    if base in NOT_CRYPTO:
        return "not a crypto asset: " + NOT_CRYPTO[base]
    return None


def screen(grid_end_ms: int) -> tuple[list[str], dict[str, str], dict[str, dict]]:
    lst = load_listing()
    if not OFFLINE:
        lst["symbols"] = list_symbols()
        cand = [s for s in lst["symbols"] if s.endswith("USDT") and "_" not in s]
        todo = cand
        print(f"symbols in the archive: {len(lst['symbols'])}, USDT perpetual names: {len(cand)}", flush=True)
        every = {}
        with ThreadPoolExecutor(WORKERS) as ex:
            for s, (rels, daily) in zip(todo, ex.map(lambda s: list_klines(s, "1d"), todo)):
                lst["files"].setdefault(s, {})["1d"] = rels
                every[s] = daily
        save_listing(lst)
        fetch_many([r for s in cand for r in lst["files"][s]["1d"]], "daily klines")
        gaps = {s: gap_dailies(lst["files"][s]["1d"], every[s], 1) for s in cand}
        fetch_many([r for s in cand for r in gaps[s]], "daily klines of days the monthly 1d files lack")
        for s in cand:
            lst["files"][s]["1d"] += gaps[s]
        save_listing(lst)
    excluded, stats, included, rows = {}, {}, [], []
    lo = pd.Timestamp(FROM_DAY, tz="UTC").value // 10**6
    for s in lst["symbols"]:
        why_sym = category(s)
        if not (s.endswith("USDT") and "_" not in s and "SETTLE" not in s):
            excluded[s] = why_sym
            rows.append({"symbol": s, "name": "", "included": False, "reason": why_sym})
            continue
        whole = read_klines(lst["files"].get(s, {}).get("1d", []))
        for name, d0, d1, what, seg_why in SEGMENTS.get(s, [(lab_name(s), None, None, "", None)]):
            key = f"{s} [{what}]" if what else s
            why = why_sym or seg_why
            a = segment(whole, d0, d1)
            a = a[a[:, 0] <= grid_end_ms]
            traded = a[a[:, 5] > 0]
            best, st = 0.0, {}
            if len(traded):
                days = np.arange(traded[0, 0], traded[-1, 0] + 1, DAY_MS)
                q = pd.Series(a[:, 6], index=a[:, 0]).reindex(days).fillna(0.0)
                med = q.rolling(WINDOW, min_periods=WINDOW).median()
                med = med[med.index >= lo]
                first_q = None
                if med.notna().any():
                    best = float(med.max())
                    hit = med[med >= THRESHOLD]
                    first_q = day_str(hit.index[0]) if len(hit) else None
                st = {"best_median_30d_usd": best, "first_qualified": first_q, "days": int(len(traded)),
                      "first_day": day_str(traded[0, 0]), "last_day": day_str(traded[-1, 0])}
                stats[name] = st
            if why is None and not len(traded):
                why = "no traded day in the archive"
            elif why is None and best < THRESHOLD:
                why = f"never reached the threshold (best 30-day median ${best / 1e6:.1f}M)"
            if why is None:
                included.append((name, s, d0, d1, what))
            else:
                excluded[key] = why
            rows.append({"symbol": s, "name": name, "included": why is None, "reason": why or "", "asset": what, **st})
    included.sort(key=lambda e: e[0])
    REPORT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(REPORT / "universe.csv", index=False, encoding="utf-8")
    print(f"screen: {len(included)} new coins, {len(excluded)} symbols left out", flush=True)
    return included, excluded, stats


def segment(a: np.ndarray, d0: str | None, d1: str | None) -> np.ndarray:
    if d0:
        a = a[a[:, 0] >= pd.Timestamp(d0, tz="UTC").value // 10**6]
    if d1:
        a = a[a[:, 0] < pd.Timestamp(d1, tz="UTC").value // 10**6]
    return a


def lab_name(sym: str) -> str:
    return sym[:-4].lower()


# ------------------------------------------------------------------------------------------------ download
def download(symbols: list[str]) -> None:
    if OFFLINE:
        return
    lst = load_listing()

    def one(s):
        return list_klines(s, "5m"), list_funding(s)

    todo, every = symbols, {}
    with ThreadPoolExecutor(WORKERS) as ex:
        for s, ((k, daily), f) in zip(todo, ex.map(one, todo)):
            lst["files"].setdefault(s, {})["5m"] = k
            lst["files"][s]["funding"] = f
            every[s] = daily
    save_listing(lst)
    fetch_many([r for s in symbols for r in lst["files"][s]["funding"]], "funding")
    fetch_many([r for s in symbols for r in lst["files"][s]["5m"]], "5m klines")
    gaps = {s: gap_dailies(lst["files"][s]["5m"], every[s], DAY_MS // BAR_MS) for s in symbols}
    fetch_many([r for s in symbols for r in gaps[s]], "daily 5m of days the monthly files lack in part or whole")
    for s in symbols:
        lst["files"][s]["5m"] += gaps[s]
    save_listing(lst)


# ------------------------------------------------------------------------------------------------ one coin
def suspicious_days(a: np.ndarray, ref: np.ndarray) -> dict[str, set]:
    """Days of the 5-minute data that deserve a comparison with that day's daily file."""
    out: dict[str, set] = {"missing": set(), "flat_run": set(), "spike": set(), "vs_1d": set()}
    nz = np.nonzero(a[:, 5] > 0)[0]
    if not len(nz):
        return out
    b = a[nz[0]: nz[-1] + 1]
    t, o, h, l, c, v = (b[:, i] for i in range(6))
    step = np.nonzero(np.diff(t) > BAR_MS)[0]
    for i in step:
        for d in np.arange((t[i] + BAR_MS) // DAY_MS, (t[i + 1] - BAR_MS) // DAY_MS + 1):
            out["missing"].add(int(d))
    flat = (v == 0) & (o == h) & (h == l) & (l == c)
    if flat.sum() >= 3:
        run = flat[:-2] & flat[1:-1] & flat[2:]
        for i in np.nonzero(run)[0]:
            out["flat_run"].update({int(t[i] // DAY_MS), int(t[i + 2] // DAY_MS)})
    if len(c) > 2:
        prev, cur, nxt = c[:-2], c[1:-1], c[2:]
        with np.errstate(all="ignore"):
            r = cur / prev - 1
            rev = (np.abs(r) > 0.15) & (np.abs(nxt / prev - 1) < np.abs(r) / 2)
        for i in np.nonzero(rev)[0]:
            out["spike"].add(int(t[i + 1] // DAY_MS))
    with np.errstate(all="ignore"):
        wick = (h > 1.15 * np.maximum(o, c)) | (l < 0.85 * np.minimum(o, c))
    out["spike"].update(int(x) for x in t[wick] // DAY_MS)
    # against the daily klines: high, low, close, base volume
    if len(ref):
        g = pd.DataFrame({"d": (t // DAY_MS).astype(np.int64), "h": h, "l": l, "c": c, "v": v}).groupby("d")
        m = g.agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"))
        r = pd.DataFrame(ref[:, [2, 3, 4, 5]], index=(ref[:, 0] // DAY_MS).astype(np.int64), columns=list("hlcv"))
        j = r.join(m.add_suffix("_5"), how="left")
        bad = j["h_5"].isna() & (j["v"] > 0)
        for k in "hlc":
            bad |= (j[k + "_5"] / j[k] - 1).abs() > 1e-9
        bad |= (j["v_5"] - j["v"]).abs() > 0.005 * j["v"].clip(lower=1e-12)
        out["vs_1d"].update(int(x) for x in j.index[bad.fillna(False)])
    return out


def agg_path(sym: str, day: str) -> str:
    return f"daily/aggTrades/{sym}/{sym}-aggTrades-{day}.zip"


def agg_bars(path: Path) -> np.ndarray:
    """5-minute bars [n, 7] (same columns as read_klines) from one aggTrades zip."""
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    skip = 0 if raw.lstrip()[:1].isdigit() else 1
    t = pd.read_csv(io.BytesIO(raw), header=None, skiprows=skip, usecols=[1, 2, 5],
                    dtype={1: np.float64, 2: np.float64, 5: np.int64})
    ms = t[5].to_numpy()
    ms = np.where(ms > 10**14, ms // 1000, ms)
    order = np.argsort(ms, kind="stable")                      # file order within one millisecond is kept
    k = ms[order] // BAR_MS
    p, q = t[1].to_numpy()[order], t[2].to_numpy()[order]
    start = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    end = np.r_[start[1:], len(k)] - 1
    return np.column_stack([k[start] * BAR_MS, p[start], np.maximum.reduceat(p, start), np.minimum.reduceat(p, start),
                            p[end], np.round(np.add.reduceat(q, start), 8), np.round(np.add.reduceat(p * q, start), 8)])


def agg_days(a: np.ndarray, ref: np.ndarray) -> list[str]:
    """Coin-days to compare with the trade record."""
    nz = np.nonzero(a[:, 5] > 0)[0]
    if not len(nz):
        return []
    b = a[nz[0]: nz[-1] + 1]
    d = (b[:, 0] // DAY_MS).astype(np.int64)
    g = pd.DataFrame({"d": d, "traded": b[:, 5] > 0, "v": b[:, 5]}).groupby("d").sum()
    out = {day_str(x * DAY_MS) for x in g.index[(g["traded"] > 0) & (g["traded"] < DAY_MS // BAR_MS)]}
    out |= {x for x in AGG_WINDOWS if pd.Timestamp(x, tz="UTC").value // 10**6 // DAY_MS in g.index}
    rv = pd.Series(ref[:, 5], index=(ref[:, 0] // DAY_MS).astype(np.int64))
    rv = rv[(rv.index >= d[0]) & (rv.index <= d[-1]) & (rv > 0)]
    short = g["v"].reindex(rv.index).fillna(0.0) < rv * (1 - AGG_SHORT_1D)
    out |= {day_str(x * DAY_MS) for x in rv.index[short]}
    return sorted(out)


def window_tol(t: np.ndarray, day: str) -> np.ndarray:
    """Per bar: the volume surplus of the trades (relative) above which the kline bar is replaced."""
    tol = np.full(len(t), AGG_TOL_OUT)
    d0 = pd.Timestamp(day, tz="UTC").value // 10**6
    for lo, hi in AGG_WINDOWS.get(day, []):
        a, b = (d0 + pd.Timedelta(x + ":00").value // 10**6 for x in (lo, hi))
        tol[(t >= a) & (t <= b)] = AGG_TOL_IN
    return tol


def rebuild_mask(t: np.ndarray, traded: np.ndarray, kline: np.ndarray, day: str, day_short: bool) -> np.ndarray:
    """Which bars of one day to take from the trade record (rule at the top of the file)."""
    tol = window_tol(t, day)
    inside = (tol == AGG_TOL_IN) & (traded > kline * (1 + AGG_TOL_IN))
    material = traded > kline * (1 + AGG_TOL_OUT)
    take = inside | (material & ((kline == 0) | day_short))
    while True:                                             # the partial bars at the edges of a faulty stretch
        more = material & ~take & (np.isin(t - BAR_MS, t[take]) | np.isin(t + BAR_MS, t[take]))
        if not more.any():
            return take
        take = take | more


def repair_with_trades(sym: str, a: np.ndarray, ref: np.ndarray, d0: str | None, d1: str | None) -> tuple[np.ndarray, dict]:
    days = agg_days(a, ref)
    rels = [agg_path(sym, d) for d in days]
    with ThreadPoolExecutor(WORKERS) as ex:
        got = list(ex.map(fetch, rels))
    note = {"days_checked": days, "days_without_file": [d for d, p in zip(days, got) if p is None],
            "bars_by_day": {}, "bars_in_known_windows": 0, "bars_outside_known_windows": 0,
            "bars_kline_holds_over_0p1pct_more": 0, "bars_trades_hold_more_left_as_kline": 0}
    nz = np.nonzero(a[:, 5] > 0)[0]
    if not len(nz):
        return a, note
    first, last = a[nz[0], 0], a[nz[-1], 0]                    # the trade record never extends a coin's life
    of_day = pd.Series(a[:, 5]).groupby((a[:, 0] // DAY_MS).astype(np.int64)).sum()
    of_1d = pd.Series(ref[:, 5], index=(ref[:, 0] // DAY_MS).astype(np.int64))
    new = []
    for day, path in zip(days, got):
        if path is None:
            continue
        x = segment(agg_bars(path), d0, d1)
        x = x[(x[:, 0] >= first) & (x[:, 0] <= last)]
        if not len(x):
            continue
        pos = np.minimum(np.searchsorted(a[:, 0], x[:, 0]), len(a) - 1)
        there = a[pos, 0] == x[:, 0]
        old = np.where(there, a[pos, 5], 0.0)
        d = pd.Timestamp(day, tz="UTC").value // 10**6 // DAY_MS
        day_short = bool(of_day.get(d, 0.0) < of_1d.get(d, 0.0) * (1 - AGG_SHORT_1D))
        take = rebuild_mask(x[:, 0], x[:, 5], old, day, day_short)
        tol = window_tol(x[:, 0], day)
        note["bars_trades_hold_more_left_as_kline"] += int((~take & (x[:, 5] > old * (1 + AGG_TOL_OUT))).sum())
        note["bars_kline_holds_over_0p1pct_more"] += int((there & (x[:, 5] < old * (1 - 1e-3))).sum())
        if take.any():
            new.append(x[take])
            note["bars_by_day"][day] = int(take.sum())
            note["bars_in_known_windows"] += int((take & (tol == AGG_TOL_IN)).sum())
            note["bars_outside_known_windows"] += int((take & (tol != AGG_TOL_IN)).sum())
    if new:
        b = np.concatenate([a] + new)
        b = b[np.argsort(b[:, 0], kind="stable")]
        a = b[np.append(b[1:, 0] != b[:-1, 0], True)]          # the rebuilt bar wins
    return a, note


def build_coin(sym: str, grid_ms: np.ndarray, name: str | None = None, d0: str | None = None,
               d1: str | None = None) -> dict | None:
    lst = load_listing()["files"] if sym not in _LISTING else _LISTING
    files = lst[sym]
    name = name or lab_name(sym)
    monthly = [r for r in files["5m"] if r.startswith("monthly")]
    daily = [r for r in files["5m"] if r.startswith("daily")]
    ref = segment(read_klines(files["1d"]), d0, d1)
    a = segment(read_klines(monthly + daily), d0, d1)
    last_month = max((r[-11:-4] for r in monthly), default="")
    plain = segment(read_klines(monthly + [r for r in daily if r[-14:-7] > last_month]), d0, d1)
    from_gap_files = int((~np.isin(a[:, 0], plain[:, 0])).sum())
    # days to check against their daily file (the daily file wins)
    sus = suspicious_days(a, ref)
    days = sorted(set().union(*sus.values()))
    rels = [f"daily/klines/{sym}/5m/{sym}-5m-{day_str(d * DAY_MS)}.zip" for d in days]
    with ThreadPoolExecutor(WORKERS) as ex:
        got = list(ex.map(fetch, rels))
    have = [r for r, p in zip(rels, got) if p is not None]
    changed = added = 0
    if have:
        extra = segment(read_klines(have), d0, d1)
        old = {row[0]: row[1:6] for row in a[np.isin(a[:, 0], extra[:, 0])]}
        for row in extra:
            if row[0] not in old:
                added += 1
            elif not np.array_equal(old[row[0]], row[1:6]):
                changed += 1
        b = np.concatenate([a, extra])
        b = b[np.argsort(b[:, 0], kind="stable")]
        a = b[np.append(b[1:, 0] != b[:-1, 0], True)]
    a, repair = repair_with_trades(sym, a, ref, d0, d1)
    left = suspicious_days(a, ref)

    g0, n = int(grid_ms[0]), len(grid_ms)
    t = a[:, 0].astype(np.int64)
    off_grid = int(((t - g0) % BAR_MS != 0).sum())
    idx = (t - g0) // BAR_MS
    ok = ((t - g0) % BAR_MS == 0) & (idx >= 0) & (idx < n)
    a, idx = a[ok], idx[ok]
    nz = idx[a[:, 5] > 0]
    if not len(nz):
        return None
    i0, i1 = int(nz[0]), int(nz[-1]) + 1
    m = (idx >= i0) & (idx < i1)
    a, idx = a[m], idx[m] - i0
    L = i1 - i0
    real = np.zeros(L, dtype=bool)
    real[idx] = True
    arr = {k: np.full(L, np.nan) for k in ("open", "high", "low", "close")}
    for k, col in (("open", 1), ("high", 2), ("low", 3), ("close", 4)):
        arr[k][idx] = a[:, col]
    vol, qv = np.zeros(L), np.zeros(L)
    vol[idx], qv[idx] = a[:, 5], a[:, 6]
    cl = pd.Series(arr["close"]).ffill().to_numpy()
    for k in ("open", "high", "low", "close"):
        arr[k][~real] = cl[~real]
    arr["volume"] = vol
    arr["valid"] = np.ones(L)

    # funding
    fund, fset = np.zeros(L), np.zeros(L)
    rows = []
    for rel in files["funding"]:
        p = RAW / rel
        if p.exists():
            rows += [ln.split(",") for ln in _csv(p)]
    note = {"settlements": 0, "interval_hours_seen": [], "months_without_file": [], "gaps": [], "collisions": 0}
    if rows:
        f = np.array([[float(r[0]), float(r[1]) if r[1] else np.nan, float(r[2])] for r in rows])
        f[f[:, 0] > 1e14, 0] //= 1000
        f = f[np.argsort(f[:, 0], kind="stable")]
        f = f[np.append(np.diff(f[:, 0]) != 0, True)]
        ft = ((f[:, 0].astype(np.int64) + 150_000) // BAR_MS) * BAR_MS
        fi = (ft - g0) // BAR_MS - i0
        inlife = (fi >= 0) & (fi < L)
        fi, ft, f = fi[inlife], ft[inlife], f[inlife]
        note["collisions"] = int(len(fi) - len(np.unique(fi)))
        fund[fi] = f[:, 2]
        fset[fi] = 1.0
        note["settlements"] = int(fset.sum())
        note["interval_hours_seen"] = sorted({float(x) for x in f[:, 1] if np.isfinite(x)})
        if len(ft):
            note["first"], note["last"] = iso(ft[0]), iso(ft[-1])
            gap = np.diff(ft) / 3_600_000
            for i in np.nonzero(gap > 8.1)[0]:
                note["gaps"].append([iso(ft[i]), iso(ft[i + 1]), round(float(gap[i]), 1)])
    have_months = {r[-11:-4] for r in files["funding"] if (RAW / r).exists()}
    life_months = pd.period_range(day_str(grid_ms[i0])[:7], day_str(grid_ms[i1 - 1])[:7], freq="M")
    note["months_without_file"] = [str(x) for x in life_months if str(x) not in have_months]
    spans = []                                                  # [i0, i1) on the grid: funding is UNKNOWN here
    for m in note["months_without_file"]:
        lo, hi = pd.Period(m, freq="M"), pd.Period(m, freq="M") + 1
        lo, hi = (int(np.searchsorted(grid_ms, v.start_time.tz_localize("UTC").value // 10**6)) for v in (lo, hi))
        lo, hi = max(lo, i0), min(hi, i1)
        if lo >= hi:
            continue
        if spans and spans[-1][1] >= lo:
            spans[-1][1] = hi
        else:
            spans.append([lo, hi])
    note["unknown_spans"] = [{"i0": x, "i1": y, "from": iso(grid_ms[x]), "to": iso(grid_ms[y - 1])} for x, y in spans]
    for x, y in spans:                                          # nothing may be booked inside an unknown span
        assert not fset[x - i0:y - i0].any()
    # a stretch of more than 8 h without a settlement at either end of the life, outside the unknown spans
    known = np.ones(L, dtype=bool)
    for x, y in spans:
        known[x - i0:y - i0] = False
    note["gaps_at_ends"] = []
    si = np.flatnonzero(fset > 0)
    for lo, hi in ((0, int(si[0]) if len(si) else L), (int(si[-1]) + 1 if len(si) else L, L)):
        h = int(known[lo:hi].sum()) / 12
        if h > 8.1:
            note["gaps_at_ends"].append([iso(grid_ms[i0 + lo]), iso(grid_ms[i0 + hi - 1]), round(h, 1)])
    arr["funding"], arr["fundset"] = fund, fset

    # statistics
    zero = arr["volume"] == 0
    edges = np.flatnonzero(np.diff(np.concatenate([[0], zero.astype(np.int8), [0]])))
    halts = [[iso(grid_ms[i0 + s]), iso(grid_ms[i0 + e - 1]), int(e - s), int((~real[s:e]).sum())]
             for s, e in zip(edges[::2], edges[1::2]) if e - s >= 288]
    c = arr["close"]
    ret = c[1:] / c[:-1] - 1
    big = np.flatnonzero(np.abs(ret) > 0.30) + 1
    # daily quote dollars: 5-minute sum against the 1d klines
    d5 = pd.Series(qv).groupby(grid_ms[i0:i1] // DAY_MS).sum()
    rq = pd.Series(ref[:, 6], index=(ref[:, 0] // DAY_MS).astype(np.int64))
    lastday = int(grid_ms[i1 - 1] // DAY_MS)
    rq = rq[(rq.index >= grid_ms[i0] // DAY_MS) & (rq.index <= lastday) & (rq > 0)]
    diff = (d5.reindex(rq.index).fillna(0.0) / rq - 1).abs()
    st = {"symbol": sym, "i0": i0, "i1": i1, "first_bar": iso(grid_ms[i0]), "last_bar": iso(grid_ms[i1 - 1]),
          "patched_bars": int((~real).sum()), "zero_volume_archive_bars": int((zero & real).sum()),
          "halted_spans_1d_plus": halts, "moves_over_30pct_5m": int(len(big)),
          "moves_over_30pct_before_2025_12_26_at": [iso(grid_ms[i0 + i]) for i in big
                                                    if iso(grid_ms[i0 + i]) < "2025-12-26"][:12],
          "off_grid_rows": off_grid,
          "days_checked_with_daily_file": len(days), "daily_files_found": len(have),
          "bars_changed_by_daily": changed, "bars_added_by_daily": added,
          "bars_added_by_daily_files_of_gap_days": from_gap_files, "aggtrades_repair": repair,
          "suspicious_days_left": {k: len(v) for k, v in left.items()},
          "dollar_days_compared": int(len(diff)), "dollar_days_off_0p5pct": int((diff > 0.005).sum()),
          "dollar_worst_rel_diff": float(diff.max()) if len(diff) else 0.0,
          "dollar_days_off_list": [day_str(d * DAY_MS) for d in diff.index[diff > 0.005][:20]],
          "funding": note}
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(CACHE / f"{name}.npz", **arr)
    return st


_LISTING: dict = {}


def repair_summary(info: dict) -> dict:
    by_day: dict[str, list[int]] = {}
    for x in info.values():
        for d, k in x["aggtrades_repair"]["bars_by_day"].items():
            by_day.setdefault(d, [0, 0])
            by_day[d][0] += 1
            by_day[d][1] += k
    r = [x["aggtrades_repair"] for x in info.values()]
    return {"known_fault_windows_utc": AGG_WINDOWS,
            "rule": (f"coin-days on a known fault day, with a zero-volume or missing bar, or short of the 1d volume by "
                     f"more than {AGG_SHORT_1D:.1%} are compared with daily aggTrades; a bar is rebuilt from the trades "
                     f"when they hold more volume than the kline: any surplus inside a known window; elsewhere more "
                     f"than {AGG_TOL_OUT:.0%} and only if the bar is a zero/missing one, the day is short of the 1d "
                     f"kline, or the bar touches a rebuilt one (so settlement trades of closing contracts stay out)"),
            "coin_days_checked": sum(len(x["days_checked"]) for x in r),
            "coin_days_without_aggtrades_file": sum(len(x["days_without_file"]) for x in r),
            "bars_rebuilt_in_known_windows": sum(x["bars_in_known_windows"] for x in r),
            "bars_rebuilt_outside_known_windows": sum(x["bars_outside_known_windows"] for x in r),
            "bars_with_over_2pct_more_trades_left_as_kline": sum(x["bars_trades_hold_more_left_as_kline"] for x in r),
            "coins_and_bars_by_day": dict(sorted(by_day.items()))}


# ------------------------------------------------------------------------------------------------ store
def build(symbols: list[str], excluded: dict, ustats: dict) -> dict:
    ts = np.load(MAIN / "ts.npy")
    grid_ms = ts // 1_000_000
    n = len(grid_ms)
    _LISTING.update(load_listing()["files"])
    main_meta = json.loads((MAIN / "meta.json").read_text(encoding="utf-8"))
    coins, info = [], {}
    t0 = time.time()
    for k, (name, s, d0, d1, what) in enumerate(symbols):
        st = build_coin(s, grid_ms, name, d0, d1)
        if st is None:
            excluded[name] = "no real 5-minute bar inside the grid"
            continue
        st["asset_note"] = what
        coins.append(name)
        info[name] = st
        if (k + 1) % 25 == 0:
            print(f"  coins built {k + 1}/{len(symbols)}  {time.time() - t0:.0f}s", flush=True)
    archive_end = max(info[c]["i1"] for c in coins)
    for c in coins:
        x = info[c]
        x["ends_before_grid_end"] = x["i1"] < n
        x["delisted_or_migrated"] = x["i1"] < archive_end - 288          # more than a day before the archive's end
        x["universe"] = ustats.get(c, {})
    allc = list(main_meta["coins"]) + coins
    n_main = len(main_meta["coins"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "READY").unlink(missing_ok=True)
    shutil.copyfile(MAIN / "ts.npy", OUT / "ts.npy")
    for k in FIELDS:
        a = np.full((n, len(allc)), np.nan if k in ("open", "high", "low", "close") else 0.0)
        a[:, :n_main] = np.load(MAIN / f"{k}.npy", mmap_mode="r")
        for j, c in enumerate(coins):
            with np.load(CACHE / f"{c}.npz") as z:
                a[info[c]["i0"]:info[c]["i1"], n_main + j] = z[k]
        np.save(OUT / f"{k}.npy", a)
        del a
        print(f"  wrote {k}.npy", flush=True)
    meta = {
        "T": main_meta["T"], "H": main_meta["H"], "grid_start": main_meta["grid_start"], "n_bars": int(n),
        "coins": allc, "main_coins": main_meta["coins"],
        "new_coins": {c: info[c] for c in coins},
        "listing": {**main_meta["listing"], **{c: info[c]["first_bar"] for c in coins}},
        "funding": {**main_meta["funding"], **{c: info[c]["funding"] for c in coins}},
        "archive_last_bar": iso(grid_ms[archive_end - 1]),
        "aggtrades_repair": repair_summary(info),
        "funding_unknown": {c: info[c]["funding"]["unknown_spans"] for c in coins if info[c]["funding"]["unknown_spans"]},
        "funding_unknown_note": ("inside these spans (grid rows i0 <= i < i1) the archive has no funding file: "
                                 "funding = 0 and fundset = 0 there mean UNKNOWN, not a zero rate"),
        "universe_rule": ("every USDT-margined Binance USD-M perpetual on one crypto asset whose median daily quote "
                          "volume over some trailing 30 days (window ending 2020-01-01 or later) was >= $100M; "
                          "delisted and migrated included; main-store symbols, dated contracts, baskets/indices, "
                          "stablecoin/fiat and non-crypto underlyings left out"),
        "n_symbols_considered": len(load_listing()["symbols"]),
        "left_out": excluded,
        "sources": [FILE_URL + "{monthly,daily}/klines/<SYMBOL>/{5m,1d}/",
                    FILE_URL + "monthly/fundingRate/<SYMBOL>/",
                    FILE_URL + "daily/aggTrades/<SYMBOL>/ (repair of faulty kline bars only)",
                    "main-store columns copied from data/panels/"],
        "built_at": datetime.now(timezone.utc).isoformat()}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"store: {n:,} bars x {len(allc)} coins ({len(coins)} new)", flush=True)
    return meta


# ------------------------------------------------------------------------------------------------ verify
def verify() -> dict:
    meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
    ts = np.load(OUT / "ts.npy")
    grid_ms = ts // 1_000_000
    coins = meta["coins"]
    n_main = len(meta["main_coins"])
    A = {k: np.load(OUT / f"{k}.npy", mmap_mode="r") for k in FIELDS}
    res: dict = {"shape": list(A["open"].shape),
                 "dtype_ok": all(a.dtype == np.float64 and a.flags.c_contiguous and a.shape == (len(ts), len(coins))
                                 for a in A.values()),
                 "ts_byte_identical": (OUT / "ts.npy").read_bytes() == (MAIN / "ts.npy").read_bytes()}
    # (d) main columns bit for bit
    res["main_columns_identical"] = {
        k: bool(np.array_equal(np.load(MAIN / f"{k}.npy").view(np.int64),
                               np.ascontiguousarray(A[k][:, :n_main]).view(np.int64))) for k in FIELDS}
    # (b) life, and outside life; (c) daily base volume of the store against the 1d klines
    lst = load_listing()["files"]
    bad_life, bad_out, volrows = [], [], []
    for j in range(n_main, len(coins)):
        c = coins[j]
        x = meta["new_coins"][c]
        i0, i1 = x["i0"], x["i1"]
        col = {k: np.array(A[k][:, j]) for k in FIELDS}
        inside = slice(i0, i1)
        if any(np.isnan(col[k][inside]).any() for k in FIELDS) or (col["valid"][inside] != 1).any():
            bad_life.append(c)
        out = np.ones(len(ts), dtype=bool)
        out[inside] = False
        if (any(not np.isnan(col[k][out]).all() for k in ("open", "high", "low", "close"))
                or any(np.abs(col[k][out]).sum() != 0 for k in ("volume", "valid", "funding", "fundset"))):
            bad_out.append(c)
        ref = read_klines(lst[x["symbol"]]["1d"])          # days are limited to the coin's life below
        d5 = pd.Series(col["volume"][inside]).groupby(grid_ms[inside] // DAY_MS).sum()
        rv = pd.Series(ref[:, 5], index=(ref[:, 0] // DAY_MS).astype(np.int64))
        rv = rv[(rv.index >= grid_ms[i0] // DAY_MS) & (rv.index <= grid_ms[i1 - 1] // DAY_MS) & (rv > 0)]
        diff = (d5.reindex(rv.index).fillna(0.0) / rv - 1).abs()
        rel = d5.reindex(rv.index).fillna(0.0) / rv - 1
        volrows.append((c, len(diff), int((diff > 0.005).sum()), float(diff.max()) if len(diff) else 0.0,
                        int((rel < -0.001).sum()), int((rel > 0.005).sum()),
                        [day_str(d * DAY_MS) for d in rel.index[rel.abs() > 0.005]]))
    res["coins_with_nan_or_invalid_in_life"] = bad_life
    res.update(verify_repair(meta, A, grid_ms))
    res["coins_with_values_outside_life"] = bad_out
    off_days = pd.Series([d for r in volrows for d in r[6]], dtype=object).value_counts()
    res["daily_volume_store_vs_1d"] = {
        "coin_days": int(sum(r[1] for r in volrows)), "coin_days_off_0p5pct": int(sum(r[2] for r in volrows)),
        "coin_days_store_short_of_1d_over_0p1pct": int(sum(r[4] for r in volrows)),
        "coin_days_store_above_1d_over_0p5pct": int(sum(r[5] for r in volrows)),
        "days_with_most_differences": {d: int(n) for d, n in off_days.head(8).items()},
        "worst": [r[:4] for r in sorted([r for r in volrows if r[2]], key=lambda r: -r[2])[:15]]}
    # (e) every zip against its checksum, again
    zips = list(RAW.rglob("*.zip"))
    with ThreadPoolExecutor(8) as ex:
        ok = list(ex.map(_sha_ok, zips))
    res["zips"] = len(zips)
    res["zips_checksum_ok"] = int(sum(ok))
    res["zips_failed"] = [str(p.relative_to(RAW)) for p, o in zip(zips, ok) if not o][:20]
    res["download_checksum_failures"] = CHECKSUM_FAILS
    res["raw_bytes"] = int(sum(p.stat().st_size for p in RAW.rglob("*") if p.is_file()))
    res["store_bytes"] = int(sum(p.stat().st_size for p in OUT.iterdir() if p.is_file()))
    # (a) the same pipeline on ETHUSDT against the main store's ETH column
    res["eth"] = eth_check(grid_ms)
    # (f)
    pd.DataFrame([{"coin": c, **{k: x[k] for k in (
        "symbol", "first_bar", "last_bar", "patched_bars", "zero_volume_archive_bars", "moves_over_30pct_5m",
        "ends_before_grid_end", "delisted_or_migrated", "days_checked_with_daily_file", "bars_changed_by_daily",
        "bars_added_by_daily", "dollar_days_compared", "dollar_days_off_0p5pct", "dollar_worst_rel_diff")},
        "bars_rebuilt_from_trades": sum(x["aggtrades_repair"]["bars_by_day"].values()),
        "settlements": x["funding"]["settlements"],
        "funding_intervals_h": " ".join(str(int(v)) for v in x["funding"]["interval_hours_seen"]),
        "funding_months_missing": " ".join(x["funding"]["months_without_file"]),
        "funding_gaps_over_8h": len(x["funding"]["gaps"]),
        "halts_1d_plus": len(x["halted_spans_1d_plus"])} for c, x in meta["new_coins"].items()]
    ).to_csv(REPORT / "per_coin.csv", index=False, encoding="utf-8")
    (REPORT / "verify.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return res


def verify_repair(meta: dict, A: dict, grid_ms: np.ndarray) -> dict:
    """Read every trade file of the repair again and hold the STORE against it; check the unknown-funding spans."""
    coins, short, left, checked, unknown_bad = meta["coins"], [], [], 0, []
    for j in range(len(meta["main_coins"]), len(coins)):
        c = coins[j]
        x = meta["new_coins"][c]
        vol = np.array(A["volume"][:, j])
        for day in x["aggtrades_repair"]["days_checked"]:
            path = RAW / agg_path(x["symbol"], day)
            if not path.exists():
                continue
            t = agg_bars(path)
            i = (t[:, 0].astype(np.int64) - int(grid_ms[0])) // BAR_MS
            ok = (i >= x["i0"]) & (i < x["i1"])
            t, i = t[ok], i[ok]
            bad = rebuild_mask(t[:, 0], t[:, 5], vol[i], day, False)
            more = ~bad & (t[:, 5] > vol[i] * (1 + AGG_TOL_OUT))
            checked += len(t)
            short += [(c, iso(v)) for v in t[bad, 0]]
            left += [(c, iso(v)) for v in t[more, 0]]
        for s in x["funding"]["unknown_spans"]:
            if A["funding"][s["i0"]:s["i1"], j].any() or A["fundset"][s["i0"]:s["i1"], j].any():
                unknown_bad.append(c)
    last = pd.Series([x["last_bar"] for x in meta["new_coins"].values() if not x["delisted_or_migrated"]])
    pd.DataFrame(left, columns=["coin", "bar_open_utc"]).to_csv(REPORT / "trades_above_kline_left.csv", index=False,
                                                                encoding="utf-8")
    return {"bars_held_against_trades": int(checked), "bars_still_short_of_trades": len(short),
            "bars_still_short_list": short[:10], "bars_with_more_trades_left_as_kline": len(left),
            "unknown_funding_spans_not_empty": unknown_bad,
            "last_bar_of_live_coins": {str(k): int(v) for k, v in last.value_counts().items()}}


def eth_check(grid_ms: np.ndarray) -> dict:
    sym = "ETHUSDT"
    _LISTING.clear()
    _LISTING.update(load_listing()["files"])
    st = build_coin(sym, grid_ms)
    mc = json.loads((MAIN / "meta.json").read_text(encoding="utf-8"))["coins"].index("eth")
    M = {k: np.array(np.load(MAIN / f"{k}.npy", mmap_mode="r")[:, mc]) for k in FIELDS}
    with np.load(CACHE / "eth.npz") as z:
        mine = {k: z[k] for k in FIELDS}
    i0, i1 = st["i0"], st["i1"]
    main_first = int(np.argmax(M["valid"] > 0))
    a, b = max(i0, main_first), i1
    out = {"mine_first": st["first_bar"], "mine_last": st["last_bar"], "main_first": iso(grid_ms[main_first]),
           "bars_compared": int(b - a), "main_bars_after_archive_end": int(len(grid_ms) - i1)}
    days = grid_ms[a:b] // DAY_MS
    for k in ("open", "high", "low", "close", "volume"):
        x, y = mine[k][a - i0:b - i0], M[k][a:b]
        same = x == y
        out[f"share_identical_{k}"] = round(float(same.mean()), 7)
        out[f"share_within_1e-9_{k}"] = round(float(np.isclose(x, y, rtol=1e-9, atol=0).mean()), 7)
        if k in ("close", "volume"):
            u, c = np.unique(days[~same], return_counts=True)
            top = np.argsort(-c)[:8]
            out[f"{k}_days_with_differences"] = int(len(u))
            out[f"{k}_top_days"] = [[day_str(u[i] * DAY_MS), int(c[i])] for i in top]
    fs_m, fs_x = M["fundset"][a:b] > 0, mine["fundset"][a - i0:b - i0] > 0
    fr_m, fr_x = M["funding"][a:b], mine["funding"][a - i0:b - i0]
    both = fs_m & fs_x
    out["settlements_main"] = int(fs_m.sum())
    out["settlements_mine"] = int(fs_x.sum())
    out["settlements_both"] = int(both.sum())
    out["settlements_both_same_rate"] = int(np.isclose(fr_m[both], fr_x[both], rtol=0, atol=1e-12).sum())
    only = np.flatnonzero(fs_m != fs_x)
    out["settlement_mismatch_first_last"] = [iso(grid_ms[a + only[0]]), iso(grid_ms[a + only[-1]])] if len(only) else []
    return out


# ------------------------------------------------------------------------------------------------ main
def main() -> None:
    global OFFLINE
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="no network: rebuild from data/wide_raw")
    ap.add_argument("--overwrite", action="store_true", help="replace an existing store")
    ap.add_argument("--stage", choices=["all", "screen", "fetch", "verify"], default="all")
    args = ap.parse_args()
    OFFLINE = args.offline
    if args.stage == "all" and (OUT / "close.npy").exists() and not args.overwrite:
        sys.exit("data/panels_wide already holds a store: give --overwrite to replace it")
    if args.stage == "verify":
        r = verify()
        print(json.dumps(r, ensure_ascii=False)[:3500])
        return
    grid_end_ms = int(np.load(MAIN / "ts.npy")[-1] // 1_000_000)
    included, excluded, ustats = screen(grid_end_ms)
    if args.stage == "screen":
        return
    if not OFFLINE:
        download(sorted({e[1] for e in included} | {"ETHUSDT"}))
    if args.stage == "fetch" and not OFFLINE:    # daily and trade files that only the data themselves show to be needed
        _LISTING.update(load_listing()["files"])
        grid_ms = np.load(MAIN / "ts.npy") // 1_000_000
        jobs = [(s, n, d0, d1) for n, s, d0, d1, _ in included] + [("ETHUSDT", "eth", None, None)]
        t0 = time.time()
        for k, (s, n, d0, d1) in enumerate(jobs):
            build_coin(s, grid_ms, n, d0, d1)
            if (k + 1) % 25 == 0:
                print(f"  files fetched for {k + 1}/{len(jobs)} coins  {time.time() - t0:.0f}s", flush=True)
    if args.stage == "fetch":
        return
    build(included, excluded, ustats)
    r = verify()
    print(json.dumps(r, ensure_ascii=False)[:3500])


if __name__ == "__main__":
    main()
