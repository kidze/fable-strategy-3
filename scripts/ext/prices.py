"""Pack `prices`: long daily price histories, spot 1h bars and the BTC halving table.

    .venv\\Scripts\\python.exe -X utf8 scripts\\ext\\prices.py

Public endpoints only, no keys. Re-runnable: each run refreshes every series to "now".
Binance archive zips are cached in scratch/prices/cache (re-downloaded if deleted).
Contract: docs/EXT_CONTRACT.md.  Check with:  python -m lab.ext_check prices
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "prices"
SCRATCH = ROOT / "scratch" / "prices"
CACHE = SCRATCH / "cache"
LOG = SCRATCH / "download.log"

CM_URL = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
BS_URL = "https://www.bitstamp.net/api/v2/ohlc/btcusd/"
ARCHIVE = "https://data.binance.vision/data/spot"
REST = "https://api.binance.com/api/v3/klines"

COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb"]
HOUR_MS = 3_600_000
MIN_GAP = 0.26  # seconds between two requests to one host (< 4 per second)

_session = requests.Session()
_session.headers["User-Agent"] = "Mozilla/5.0 (public data fetch)"
_last_call: dict[str, float] = {}
_banned: set[str] = set()


class Banned(RuntimeError):
    pass


def log(msg: str, echo: bool = True) -> None:
    line = f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%S} {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    if echo:
        print(line, flush=True)


def get(url: str, params: dict | None = None, ok404: bool = False) -> requests.Response | None:
    """Throttled GET with retry/back-off. A Binance 418/429 closes that host for the whole run."""
    host = urlsplit(url).netloc
    if host in _banned:
        raise Banned(f"{host} closed after 418/429")
    err = ""
    for attempt in range(6):
        wait = _last_call.get(host, 0.0) + MIN_GAP - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_call[host] = time.monotonic()
        try:
            r = _session.get(url, params=params, timeout=45)
        except requests.RequestException as e:
            err = repr(e)
        else:
            if r.status_code == 200:
                return r
            if r.status_code == 404 and ok404:
                return None
            if r.status_code in (418, 429) and "binance" in host:
                _banned.add(host)
                log(f"HTTP {r.status_code} from {host}: host closed for this run")
                raise Banned(f"HTTP {r.status_code} from {host}")
            err = f"HTTP {r.status_code}: {r.text[:200]}"
            if 400 <= r.status_code < 500 and r.status_code != 429:
                break
        time.sleep(min(2 ** attempt, 30))
    raise RuntimeError(f"GET {url} failed: {err}")


def utc_ns(values, unit: str) -> pd.Series:
    return pd.Series(pd.to_datetime(values, unit=unit, utc=True)).astype("datetime64[ns, UTC]")


def now_utc() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


def iso(t: pd.Timestamp) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- manifest / writing

def load_manifest() -> dict:
    p = OUT / "MANIFEST.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save(name: str, df: pd.DataFrame, meta: dict, manifest: dict) -> None:
    df = df.sort_values("ts").drop_duplicates("ts", keep="last").reset_index(drop=True)
    for c in df.columns:
        if c not in ("ts", "available_at"):
            df[c] = df[c].astype("float64")
    for c in ("ts", "available_at"):
        df[c] = df[c].astype("datetime64[ns, UTC]")
    path = OUT / f"{name}.parquet"
    tmp = OUT / f"{name}.parquet.tmp"
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)
    manifest[name] = {
        "file": path.name,
        **meta,
        "first_ts": iso(df["ts"].iloc[0]),
        "last_ts": iso(df["ts"].iloc[-1]),
        "rows": int(len(df)),
        "fetched_at": iso(now_utc()),
    }
    mtmp = OUT / "MANIFEST.json.tmp"
    mtmp.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    os.replace(mtmp, OUT / "MANIFEST.json")
    log(f"saved {name}: {len(df)} rows {iso(df['ts'].iloc[0])} -> {iso(df['ts'].iloc[-1])}")


# ---------------------------------------------------------------- Binance spot 1h

KLINE_COLS = {1: "open", 2: "high", 3: "low", 4: "close", 5: "volume", 7: "quote_volume",
              9: "taker_buy_base"}


def to_ms(x: int) -> int:
    """Archive timestamps are milliseconds up to 2024 files and microseconds from 2025 files."""
    if x > 10**17:  # nanoseconds, not used today
        return x // 1_000_000
    if x > 10**14:  # microseconds
        return x // 1_000
    return x


def parse_rows(rows) -> pd.DataFrame:
    out = {"open_ms": [], **{v: [] for v in KLINE_COLS.values()}}
    for r in rows:
        out["open_ms"].append(to_ms(int(r[0])))
        for i, name in KLINE_COLS.items():
            out[name].append(float(r[i]))
    return pd.DataFrame(out)


def zip_rows(blob: bytes) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:  # read in memory, nothing extracted to disk
        members = [n for n in z.namelist() if n.endswith(".csv")]
        text = z.read(members[0]).decode("utf-8")
    return [ln.split(",") for ln in text.splitlines() if ln[:1].isdigit()]


def archive_zip(kind: str, sym: str, stamp: str) -> bytes | None:
    """One archive zip (kind = monthly | daily), verified against its .CHECKSUM and cached."""
    name = f"{sym}-1h-{stamp}.zip"
    cached = CACHE / name
    if cached.exists():
        return cached.read_bytes()
    url = f"{ARCHIVE}/{kind}/klines/{sym}/1h/{name}"
    r = get(url, ok404=True)
    if r is None:
        return None
    chk = get(url + ".CHECKSUM", ok404=True)
    if chk is not None:
        want = chk.text.split()[0].lower()
        if hashlib.sha256(r.content).hexdigest() != want:
            raise RuntimeError(f"checksum mismatch for {name}")
    tmp = cached.with_suffix(".part")
    tmp.write_bytes(r.content)
    os.replace(tmp, cached)
    return r.content


def rest_klines(sym: str, start_ms: int, end_ms: int) -> list:
    rows, cur = [], start_ms
    for _ in range(2000):
        if cur > end_ms:
            break
        batch = get(REST, {"symbol": sym, "interval": "1h", "startTime": cur, "endTime": end_ms,
                           "limit": 1000}).json()
        if not batch:
            break
        rows += batch
        cur = batch[-1][0] + HOUR_MS
        if len(batch) < 1000:
            break
    return rows


def gap_list(open_ms: np.ndarray, min_step_hours: float) -> list[tuple[int, int]]:
    d = np.diff(open_ms)
    idx = np.where(d > min_step_hours * HOUR_MS)[0]
    return [(int(open_ms[i]), int(open_ms[i + 1])) for i in idx]


def spot(coin: str, manifest: dict) -> pd.DataFrame:
    sym = f"{coin.upper()}USDT"
    first_ms = get(REST, {"symbol": sym, "interval": "1h", "startTime": 0, "limit": 1}).json()[0][0]
    today = now_utc().date()
    month = pd.Timestamp(first_ms, unit="ms").date().replace(day=1)
    frames, missing_files = [], []
    while month <= today:
        nxt = (month + dt.timedelta(days=32)).replace(day=1)
        blob = archive_zip("monthly", sym, f"{month:%Y-%m}") if nxt <= today else None
        if blob is not None:
            frames.append(parse_rows(zip_rows(blob)))
        else:  # current month, or a month not published yet: daily zips
            if nxt <= today - dt.timedelta(days=7):
                missing_files.append(f"monthly {month:%Y-%m}")
            day = max(month, pd.Timestamp(first_ms, unit="ms").date())
            while day < min(nxt, today):
                blob = archive_zip("daily", sym, f"{day:%Y-%m-%d}")
                if blob is not None:
                    frames.append(parse_rows(zip_rows(blob)))
                elif day < today - dt.timedelta(days=2):
                    missing_files.append(f"daily {day}")
                day += dt.timedelta(days=1)
        month = nxt
    df = pd.concat(frames, ignore_index=True).drop_duplicates("open_ms").sort_values("open_ms")

    # tail from REST, then ask REST for every hole left inside the archive
    now_ms = int(now_utc().timestamp() * 1000)
    extra = rest_klines(sym, int(df["open_ms"].iloc[-1]) + HOUR_MS, now_ms)
    all_ms = np.concatenate([df["open_ms"].to_numpy(), np.array([r[0] for r in extra], dtype="int64")])
    filled = 0
    for a, b in gap_list(all_ms, 1.0):
        got = rest_klines(sym, a + HOUR_MS, b - 1)
        filled += len(got)
        extra += got
    if extra:
        df = pd.concat([df, parse_rows(extra)], ignore_index=True)
    df = df.drop_duplicates("open_ms").sort_values("open_ms").reset_index(drop=True)

    # some archive files (2018-02) hold bars that start off the hour; REST has the same stretch
    # re-cut on the hour, so that stretch is taken from REST
    replaced = 0
    off = df.loc[df["open_ms"] % HOUR_MS != 0, "open_ms"]
    if len(off):
        lo = int(off.min()) // HOUR_MS * HOUR_MS - 24 * HOUR_MS
        hi = int(off.max()) // HOUR_MS * HOUR_MS + 25 * HOUR_MS
        got = rest_klines(sym, lo, hi)
        if got:
            inside = (df["open_ms"] >= lo) & (df["open_ms"] <= hi)
            replaced = int(inside.sum())
            df = pd.concat([df[~inside], parse_rows(got)], ignore_index=True)
            df = df.drop_duplicates("open_ms").sort_values("open_ms").reset_index(drop=True)

    # closed bars only
    df = df[df["open_ms"] + HOUR_MS <= int(now_utc().timestamp() * 1000) - 5_000].reset_index(drop=True)

    ms = df["open_ms"].to_numpy()
    off_grid = int((ms % HOUR_MS != 0).sum())
    gaps = [{"last_bar_before": iso(pd.Timestamp(a, unit="ms", tz="UTC")),
             "first_bar_after": iso(pd.Timestamp(b, unit="ms", tz="UTC")),
             "missing_bars": int(round((b - a) / HOUR_MS)) - 1} for a, b in gap_list(ms, 2.0)]
    short = len(gap_list(ms, 1.0)) - len(gaps)

    ts = utc_ns(df["open_ms"], "ms")
    out = pd.DataFrame({"ts": ts, "available_at": ts + pd.Timedelta(hours=1, minutes=1)})
    for c in KLINE_COLS.values():
        out[c] = df[c].to_numpy()

    save(f"spot_{coin}_1h", out, {
        "description": f"Binance SPOT {sym} 1-hour klines from listing: open, high, low, close, "
                       "volume (base), quote_volume (USDT), taker_buy_base. Closed bars only.",
        "source_url": f"{ARCHIVE}/monthly/klines/{sym}/1h/ (+ daily zips, + {REST})",
        "unit": "price in USDT; volume and taker_buy_base in coins; quote_volume in USDT",
        "freq": "1h",
        "availability_rule": "available_at = bar start + 1 h + 1 min (bar is final at its close; "
                             "1 min margin).",
        "revisable": False,
        "revision_note": "Exchange bars are final. Archive files checked against Binance's SHA-256.",
        "gap_definition": "consecutive bar starts more than 2 h apart (2 or more missing bars)",
        "gaps_over_2h": gaps,
        "gaps_of_one_bar": short,
        "bars_filled_from_rest": filled,
        "bars_off_the_hour_grid": off_grid,
        "archive_bars_replaced_by_rest": replaced,
        "replacement_note": "Where the archive had bars starting off the hour, that stretch (+/- 1 day) "
                            "is REST's on-the-hour version; the first bar after a halt can hold trades "
                            "from just before its start, still inside its own available_at.",
        "archive_files_missing": missing_files,
    }, manifest)
    worst = max((g["missing_bars"] for g in gaps), default=0)
    log(f"{sym}: {len(gaps)} gaps > 2h (longest {worst} bars), {short} one-bar, {filled} filled "
        f"from REST, {off_grid} off-grid, {len(missing_files)} archive files missing")
    return out


# ---------------------------------------------------------------- Bitstamp 1d

def bitstamp(manifest: dict) -> pd.DataFrame:
    start = int(pd.Timestamp("2011-08-01", tz="UTC").timestamp())
    now = int(now_utc().timestamp())
    rows: dict[int, dict] = {}
    for _ in range(100):
        if start >= now:
            break
        ohlc = get(BS_URL, {"step": 86400, "limit": 1000, "start": start}).json()["data"]["ohlc"]
        if not ohlc:
            break
        for r in ohlc:
            rows[int(r["timestamp"])] = r
        last = max(int(r["timestamp"]) for r in ohlc)
        if last + 86400 <= start:
            break
        start = last + 86400
    keys = sorted(k for k in rows if k + 86400 + 300 <= now)  # finished days only
    ts = utc_ns(keys, "s")
    out = pd.DataFrame({"ts": ts, "available_at": ts + pd.Timedelta(days=1, minutes=5)})
    for c in ("open", "high", "low", "close", "volume"):
        out[c] = [float(rows[k][c]) for k in keys]
    steps = np.diff(np.array(keys))
    holes = [{"after": iso(pd.Timestamp(keys[i], unit="s", tz="UTC")), "missing_days": int(steps[i] // 86400) - 1}
             for i in np.where(steps > 86400)[0]]
    zero = out.loc[out["volume"] == 0, "ts"]
    save("bitstamp_btcusd_1d", out, {
        "description": "Bitstamp BTC/USD daily OHLC and volume (UTC days), finished days only.",
        "source_url": BS_URL + "?step=86400&limit=1000&start=<unix>",
        "unit": "USD; volume in BTC",
        "freq": "1d",
        "availability_rule": "ts = day start 00:00 UTC; available_at = day end + 5 minutes.",
        "revisable": False,
        "revision_note": "Exchange bars; history before 2014 comes from today's API, no vintages.",
        "missing_days": holes,
        "zero_volume_days": int(len(zero)),
        "zero_volume_dates": [f"{t:%Y-%m-%d}" for t in zero][:60],
    }, manifest)
    log(f"bitstamp: {len(holes)} holes, {len(zero)} zero-volume days")
    return out


# ---------------------------------------------------------------- Coin Metrics

def cm_fetch(coin: str, metric: str, start: str) -> list[dict]:
    url, params = CM_URL, {"assets": coin, "metrics": metric, "frequency": "1d",
                           "page_size": 10000, "start_time": start}
    data: list[dict] = []
    for _ in range(100):
        j = get(url, params).json()
        data += j.get("data", [])
        url, params = j.get("next_page_url"), None
        if not url:
            break
    return data


def cm_completion_lags(coin: str) -> dict:
    """Hours between the end of day D and Coin Metrics' own end-of-day completion time for D."""
    start = f"{(now_utc() - pd.Timedelta(days=60)):%Y-%m-%d}"
    try:
        data = cm_fetch(coin, "AssetEODCompletionTime", start)
    except RuntimeError as e:
        why = "needs a key" if "403" in str(e) or "forbidden" in str(e) else str(e)[:120]
        return {"note": f"AssetEODCompletionTime not readable for this coin: {why}"}
    lags = [(int(x["AssetEODCompletionTime"]) - (pd.Timestamp(x["time"]).timestamp() + 86400)) / 3600
            for x in data if x.get("AssetEODCompletionTime")]
    if not lags:
        return {"note": "no values returned"}
    return {"days": len(lags), "median_h": round(float(np.median(lags)), 1),
            "days_over_6h": int(sum(v > 6 for v in lags)), "days_over_24h": int(sum(v > 24 for v in lags)),
            "max_h": round(float(max(lags)), 1),
            "note": "read from Coin Metrics AssetEODCompletionTime, last 60 days. It holds the LATEST "
                    "completion of a day, so a recomputed day shows a very large value (DOGE: a whole "
                    "run of old days was recomputed one after another on 2026-12-08)."}


def stamp_evidence(cm: pd.Series, daily: pd.DataFrame, ref_name: str) -> dict:
    """Compare PriceUSD stamped D with a reference exchange's daily bars (index = day)."""
    j = pd.DataFrame({"cm": cm}).join(daily[["open", "close"]], how="inner")
    j["next_close"] = daily["close"].shift(-1).reindex(j.index)
    j = j[(j["cm"] > 0) & (j["close"] > 0) & (j["open"] > 0)]

    def med(a: pd.DataFrame) -> dict:
        return {k: round(float((a["cm"] / a[c] - 1).abs().median() * 100), 4)
                for k, c in (("vs_open_D", "open"), ("vs_close_D", "close"), ("vs_close_D_plus_1", "next_close"))}

    picks = j.iloc[np.linspace(1, len(j) - 2, 8).astype(int)]
    return {
        "reference": ref_name,
        "days_compared": int(len(j)),
        "median_abs_diff_pct": med(j),
        "median_abs_diff_pct_by_year": {str(y): med(g) for y, g in j.groupby(j.index.year)},
        "sample_dates": [{"D": f"{i:%Y-%m-%d}", "coinmetrics": round(float(r.cm), 6),
                          "ref_open_D_00h": float(r.open), "ref_close_D_24h": float(r.close)}
                         for i, r in picks.iterrows()],
    }


def daily_from_hourly(h: pd.DataFrame) -> pd.DataFrame:
    g = h.set_index("ts").resample("1D")
    d = pd.DataFrame({"open": g["open"].first(), "close": g["close"].last(), "n": g["close"].count()})
    return d[d["n"] == 24]


def coinmetrics(coin: str, spot_df: pd.DataFrame | None, bs: pd.DataFrame | None, manifest: dict) -> None:
    name = f"cm_price_{coin}"
    data = cm_fetch(coin, "PriceUSD", "2010-01-01")
    data = [x for x in data if x.get("PriceUSD") not in (None, "")]
    ts = pd.Series(pd.to_datetime([x["time"] for x in data], utc=True)).astype("datetime64[ns, UTC]")
    ts_end = ts + pd.Timedelta(days=1)
    out = pd.DataFrame({"ts": ts, "available_at": ts + pd.Timedelta(days=2),
                        "price_usd": [float(x["PriceUSD"]) for x in data]})
    out = out[ts_end <= now_utc()].sort_values("ts").reset_index(drop=True)

    # revisions since the previous pull
    revisions = list(manifest.get(name, {}).get("revisions_seen", []))
    old_path = OUT / f"{name}.parquet"
    if old_path.exists():
        old = pd.read_parquet(old_path).set_index("ts")["price_usd"]
        both = pd.concat([old.rename("old"), out.set_index("ts")["price_usd"].rename("new")], axis=1).dropna()
        rel = (both["new"] / both["old"] - 1).abs()
        revisions.append({"checked_at": iso(now_utc()), "rows_compared": int(len(both)),
                          "rows_changed_over_1e-9": int((rel > 1e-9).sum()),
                          "max_abs_change_pct": round(float(rel.max() * 100), 6) if len(rel) else 0.0})
        revisions = revisions[-20:]

    series = out.set_index("ts")["price_usd"]
    evidence = []
    if spot_df is not None:
        evidence.append(stamp_evidence(series, daily_from_hourly(spot_df),
                                       f"Binance spot {coin.upper()}USDT (days with all 24 hourly bars)"))
    if coin == "btc" and bs is not None:
        evidence.append(stamp_evidence(series, bs.set_index("ts"), "Bitstamp BTCUSD daily"))
    for e in evidence:
        m = e["median_abs_diff_pct"]
        log(f"{name} stamp vs {e['reference'][:24]}: open_D {m['vs_open_D']}%  close_D {m['vs_close_D']}%  "
            f"close_D+1 {m['vs_close_D_plus_1']}%", echo=False)
        if not m["vs_close_D"] < min(m["vs_open_D"], m["vs_close_D_plus_1"]):
            raise RuntimeError(f"{name}: stamp convention no longer 'D = end of day D': {m}")

    jumps = series[(series.pct_change().abs() > 0.6)]
    save(name, out, {
        "description": f"Coin Metrics community PriceUSD for {coin.upper()}. The value stamped day D is "
                       "the price at the END of day D (00:00 UTC of D+1).",
        "source_url": f"{CM_URL}?assets={coin}&metrics=PriceUSD&frequency=1d",
        "unit": "USD per coin",
        "freq": "1d",
        "availability_rule": "ts = D 00:00 UTC (the day whose closing price it is); available_at = "
                             "D+2 00:00 UTC, i.e. 24 h after the end of D. The price exists at D+1 00:00 but "
                             "Coin Metrics publishes in a daily batch, usually 0.1-5 h later, with single "
                             "days near 24 h (see publication_lag_hours; SOL's times cannot be read without "
                             "a key). The later time is used on purpose.",
        "revisable": True,
        "revision_note": "Coin Metrics computes history with its current method and publishes no vintages, "
                         "so the size of past revisions is unknown. Values before the service existed are "
                         "its back-fill. Changes between pulls of this downloader are in revisions_seen.",
        "licence": "Coin Metrics community data: CC BY-NC 4.0 (non-commercial use).",
        "publication_lag_hours": cm_completion_lags(coin),
        "stamp_evidence": evidence,
        "daily_moves_over_60pct": [f"{i:%Y-%m-%d}" for i in jumps.index][:40],
        "missing_days": int((series.index[-1] - series.index[0]).days + 1 - len(series)),
        "revisions_seen": revisions,
    }, manifest)


# ---------------------------------------------------------------- halvings

def halvings(manifest: dict) -> None:
    bases = ["https://mempool.space/api", "https://blockstream.info/api"]
    tip = int(get(bases[0] + "/blocks/tip/height").text)
    rows = []
    for n, height in enumerate(range(210_000, tip + 1, 210_000), start=1):
        stamps = []
        for base in bases:
            h = get(f"{base}/block-height/{height}").text.strip()
            blk = get(f"{base}/block/{h}").json()
            assert blk["height"] == height
            stamps.append(int(blk["timestamp"]))
        if stamps[0] != stamps[1]:
            raise RuntimeError(f"explorers disagree on block {height}: {stamps}")
        rows.append((stamps[0], float(height), 50.0 / 2 ** n))
    ts = utc_ns([r[0] for r in rows], "s")
    out = pd.DataFrame({"ts": ts, "available_at": ts + pd.Timedelta(minutes=1),
                        "block_height": [r[1] for r in rows], "reward_after": [r[2] for r in rows]})
    save("btc_halvings", out, {
        "description": "Bitcoin halving blocks: block height and block reward from that block on.",
        "source_url": "https://mempool.space/api/block-height/<h> + /block/<hash>; cross-checked on "
                      "https://blockstream.info/api",
        "unit": "reward_after in BTC per block",
        "freq": "event",
        "availability_rule": "ts = block header timestamp (identical on both explorers); available_at = "
                             "ts + 1 minute. The header time is set by the miner and can differ from the "
                             "real arrival by minutes.",
        "revisable": False,
        "revision_note": "",
        "note": "Only halvings that have happened. The future schedule (every 210,000 blocks) is public "
                "but is not a row here.",
    }, manifest)


# ---------------------------------------------------------------- main

def main() -> int:
    for d in (OUT, CACHE):
        d.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    failures: list[str] = []

    def step(label, fn, *a):
        try:
            return fn(*a)
        except Exception as e:  # noqa: BLE001
            failures.append(f"{label}: {e!r}"[:300])
            log(f"FAILED {label}: {e!r}"[:300])
            return None

    log("start")
    step("halvings", halvings, manifest)
    bs = step("bitstamp", bitstamp, manifest)
    spots = {c: step(f"spot_{c}_1h", spot, c, manifest) for c in COINS}
    for c in COINS:
        step(f"cm_price_{c}", coinmetrics, c, spots[c], bs, manifest)
    log(f"done, {len(failures)} failure(s)")
    for f in failures:
        print("FAIL", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
