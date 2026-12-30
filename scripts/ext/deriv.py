"""Pack `deriv`: positioning data for nine Binance USDT-M perpetuals (contract: docs/EXT_CONTRACT.md).

    .venv/Scripts/python.exe -I -X utf8 scripts/ext/deriv.py [--max-seconds N]

Series per coin: metrics_<coin>_1h (open interest, long/short ratios), premium_<coin>_1h (premium index),
perpkl_<coin>_1h (perp klines with taker-buy volume). Public endpoints only. Zips are cached under
scratch/deriv/zips, so a second run only fetches what is new or was re-uploaded. With --max-seconds the run
stops cleanly (exit code 3) when the time is used up; run it again to go on. Exit code 2 = Binance said 418/429.
"""
from __future__ import annotations

import io
import json
import sys
import threading
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "deriv"
SCRATCH = ROOT / "scratch" / "deriv"
ZIPS = SCRATCH / "zips"
LOG = SCRATCH / "deriv.log"

COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb", "hype", "fartcoin"]
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
VISION = "https://data.binance.vision/"
FAPI = "https://fapi.binance.com"
H = pd.Timedelta("1h")
M5 = pd.Timedelta("5min")

METRIC_COLS = {  # archive column -> output column
    "sum_open_interest": "oi_contracts",
    "sum_open_interest_value": "oi_usd",
    "count_long_short_ratio": "ls_acct_ratio",
    "count_toptrader_long_short_ratio": "top_acct_ratio",
    "sum_toptrader_long_short_ratio": "top_pos_ratio",
    "sum_taker_long_short_vol_ratio": "taker_ls_vol_ratio",
}
REST_METRICS = [  # (path, {json key: output column}, shift from REST stamp to archive stamp)
    ("openInterestHist", {"sumOpenInterest": "oi_contracts", "sumOpenInterestValue": "oi_usd"}, pd.Timedelta(0)),
    ("globalLongShortAccountRatio", {"longShortRatio": "ls_acct_ratio"}, pd.Timedelta(0)),
    ("topLongShortAccountRatio", {"longShortRatio": "top_acct_ratio"}, pd.Timedelta(0)),
    ("topLongShortPositionRatio", {"longShortRatio": "top_pos_ratio"}, pd.Timedelta(0)),
    ("takerlongshortRatio", {"buySellRatio": "taker_ls_vol_ratio"}, M5),  # REST stamps the START of the 5 minutes
]
SUSPECT_WINDOWS = [("2022-02-18", "2022-05-09"), ("2026-10-27", "2026-11-15")]  # both ends included
KL_COLS = ["open", "high", "low", "close", "volume", "quote_volume", "trades", "taker_buy_base", "taker_buy_quote"]
KL_IDX = [1, 2, 3, 4, 5, 7, 8, 9, 10]
PREM_COLS = ["open", "high", "low", "close"]


# ---------------------------------------------------------------- network

class Banned(RuntimeError):
    pass


class Pace:
    def __init__(self, gap: float):
        self.gap, self.next, self.lock = gap, 0.0, threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            at = max(now, self.next)
            self.next = at + self.gap
        time.sleep(max(0.0, at - now))


PACE = {"s3": Pace(0.27), "vision": Pace(0.27), "fapi": Pace(0.6)}
STOP = threading.Event()
LOCAL = threading.local()


def get(host: str, url: str, params: dict | None = None) -> requests.Response | None:
    last = ""
    for k in range(6):
        if STOP.is_set():
            raise Banned("stopped after HTTP 418/429")
        PACE[host].wait()
        if not hasattr(LOCAL, "s"):
            LOCAL.s = requests.Session()
            LOCAL.s.headers["User-Agent"] = "python-requests"
        try:
            r = LOCAL.s.get(url, params=params, timeout=60)
        except requests.RequestException as e:
            last = type(e).__name__
        else:
            if r.status_code in (418, 429):
                STOP.set()
                raise Banned(f"HTTP {r.status_code} from {url}")
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
            last = f"HTTP {r.status_code} {r.text[:120]}"
        time.sleep(min(30, 2 ** k))
    raise RuntimeError(f"no answer from {url} {params}: {last}")


def log(msg: str):
    line = f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} {msg}"
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def s3_list(prefix: str) -> list[tuple[str, int, str]]:
    """(key, size, last modified) of every zip below prefix."""
    ns = {"a": "http://s3.amazonaws.com/doc/2006-03-01/"}
    out, marker = [], ""
    while True:
        x = ET.fromstring(get("s3", S3, {"prefix": prefix, "marker": marker}).content)
        keys = [(c.find("a:Key", ns).text, int(c.find("a:Size", ns).text), c.find("a:LastModified", ns).text)
                for c in x.findall("a:Contents", ns)]
        out += [k for k in keys if k[0].endswith(".zip")]
        if x.find("a:IsTruncated", ns).text != "true" or not keys:
            return out
        marker = keys[-1][0]


def local_path(kind: str, sym: str, key: str) -> Path:
    return ZIPS / kind / sym / key.rsplit("/", 1)[1]


def fetch_zip(job) -> None:
    path, key, size = job
    for _ in range(3):
        r = get("vision", VISION + key)
        if r is not None and len(r.content) == size:
            tmp = path.with_suffix(".part")
            tmp.write_bytes(r.content)
            tmp.replace(path)
            return
    raise RuntimeError(f"size never matched the listing: {key}")


def download(jobs: list, deadline: float) -> int:
    """Fetches the missing zips with at most 6 threads; returns how many are still missing."""
    todo = [j for j in jobs if not (j[0].exists() and j[0].stat().st_size == j[2])]
    for p in {j[0].parent for j in todo}:
        p.mkdir(parents=True, exist_ok=True)
    log(f"zips listed {len(jobs)}, to download {len(todo)}")
    failed = []

    def one(job):
        if time.monotonic() > deadline or STOP.is_set():
            return False
        try:
            fetch_zip(job)
            return True
        except Banned:
            raise
        except Exception as e:  # noqa: BLE001
            failed.append(f"{job[1]}: {e}")
            return False

    done = 0
    with ThreadPoolExecutor(6) as ex:
        for ok in ex.map(one, todo):
            done += ok
            if ok and done % 500 == 0:
                log(f"downloaded {done}/{len(todo)}")
    if failed:
        log(f"{len(failed)} downloads failed, first: {failed[0]}")
    return len(todo) - done


def read_zip(path: Path) -> bytes:
    with zipfile.ZipFile(io.BytesIO(path.read_bytes())) as z:
        return z.read(z.namelist()[0])


# ---------------------------------------------------------------- klines and premium index

def parse_kline_csv(raw: bytes) -> pd.DataFrame:
    header = 0 if not raw[:1].isdigit() else None
    d = pd.read_csv(io.BytesIO(raw), header=header)
    d.columns = range(d.shape[1])
    return d.iloc[:, :11].astype("float64")


def rest_klines(path: str, sym: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    rows, a, b = [], int(start.timestamp() * 1000), int(end.timestamp() * 1000)
    while a <= b:
        n = min(1500, (b - a) // 3_600_000 + 1)
        limit = 99 if n <= 99 else 1500
        j = get("fapi", FAPI + path, {"symbol": sym, "interval": "1h", "startTime": a, "endTime": b, "limit": limit}).json()
        if not j:
            break
        rows += [x[:11] for x in j]
        if len(j) < limit:
            break
        a = int(j[-1][0]) + 3_600_000
    return pd.DataFrame(rows, columns=range(11)).astype("float64") if rows else pd.DataFrame(columns=range(11), dtype="float64")


def build_bars(files: list[Path], sym: str, rest_path: str, cols: list[str], idx: list[int], now: pd.Timestamp):
    d = pd.concat([parse_kline_csv(read_zip(f)) for f in files], ignore_index=True)
    ms = d[0].where(d[0] < 1e14, d[0] // 1000)
    d[0] = ms
    d = d.drop_duplicates(0, keep="last").sort_values(0)
    ts = pd.to_datetime(d[0].astype("int64"), unit="ms", utc=True)
    last_closed = (now - H).floor("1h")
    want = pd.date_range(ts.iloc[0], last_closed, freq="1h")
    missing = want.difference(pd.DatetimeIndex(ts))
    extra, n_rest = [], 0
    if len(missing):  # runs of consecutive missing hours: holes in the archive and the hours after its last file
        run = np.cumsum(np.r_[True, np.diff(missing.tz_localize(None).to_numpy()) != np.timedelta64(1, "h")])
        for _, g in pd.Series(missing).groupby(run):
            q = rest_klines(rest_path, sym, g.iloc[0], g.iloc[-1])
            if len(q):
                extra.append(q)
    if extra:
        q = pd.concat(extra, ignore_index=True)
        q = q[~q[0].isin(d[0])].drop_duplicates(0)
        n_rest = len(q)
        d = pd.concat([d, q], ignore_index=True).sort_values(0)
    d = d[d[6] < now.timestamp() * 1000]  # closed bars only
    ts = pd.to_datetime(d[0].astype("int64"), unit="ms", utc=True).astype("datetime64[ns, UTC]").reset_index(drop=True)
    out = pd.DataFrame({"ts": ts, "available_at": ts + H + pd.Timedelta("1min")})
    for c, i in zip(cols, idx):
        out[c] = d[i].to_numpy(dtype="float64")
    off = int((out.ts != out.ts.dt.floor("1h")).sum())
    holes = len(pd.date_range(out.ts.iloc[0], out.ts.iloc[-1], freq="1h")) - len(out) + off
    return out, {"rows_from_rest": n_rest, "missing_hours": holes, "off_hour_rows": off}


# ---------------------------------------------------------------- metrics

def parse_metrics(files: list[Path]) -> pd.DataFrame:
    parts = []
    for f in files:
        d = pd.read_csv(io.BytesIO(read_zip(f)), usecols=["create_time", *METRIC_COLS])
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    d["t"] = pd.to_datetime(d.pop("create_time"), utc=True, format="%Y-%m-%d %H:%M:%S")
    d = d.rename(columns=METRIC_COLS)
    for c in METRIC_COLS.values():
        d[c] = pd.to_numeric(d[c], errors="coerce").astype("float64")
    return d.drop_duplicates("t", keep="last").set_index("t").sort_index()[list(METRIC_COLS.values())]


def rest_metrics(sym: str, start: pd.Timestamp, now: pd.Timestamp) -> pd.DataFrame:
    start = max(start, now - pd.Timedelta("29D"))
    frames = []
    for path, cols, shift in REST_METRICS:
        rows, a = [], start - shift
        while a < now:
            b = min(a + 400 * M5, now)
            j = get("fapi", f"{FAPI}/futures/data/{path}", {"symbol": sym, "period": "5m", "limit": 500,
                    "startTime": int(a.timestamp() * 1000), "endTime": int(b.timestamp() * 1000)}).json()
            rows += j
            a = b
        if not rows:
            continue
        t = pd.to_datetime([int(x["timestamp"]) for x in rows], unit="ms", utc=True) + shift
        q = pd.DataFrame({c: [float(x[k]) if x.get(k) not in (None, "") else np.nan for x in rows] for k, c in cols.items()}, index=t)
        frames.append(q[~q.index.duplicated(keep="last")])
    if not frames:
        return pd.DataFrame(columns=list(METRIC_COLS.values()), dtype="float64")
    return pd.concat(frames, axis=1, sort=True).sort_index().reindex(columns=list(METRIC_COLS.values()))


def build_metrics(files: list[Path], sym: str, now: pd.Timestamp):
    a = parse_metrics(files)
    last_arch = a.index[-1]
    r = rest_metrics(sym, last_arch - pd.Timedelta("6h"), now)
    # overlap check: REST against archive at the same (converted) stamp
    both = a.index.intersection(r.index)
    check = {}
    for c in a.columns:
        x, y = a.loc[both, c], r.loc[both, c]
        ok = x.notna() & y.notna() & (x != 0)
        if ok.any():
            check[c] = [int(ok.sum()), round(float((y[ok] / x[ok] - 1).abs().median()), 6)]
    new = r[r.index > last_arch]
    d = pd.concat([a, new]) if len(new) else a
    zeros = int((d[["oi_contracts", "oi_usd"]] == 0).sum().sum())
    d[["oi_contracts", "oi_usd"]] = d[["oi_contracts", "oi_usd"]].mask(d[["oi_contracts", "oi_usd"]] == 0)
    zero_taker = int((d.taker_ls_vol_ratio == 0).sum())  # no bar of these coins has zero taker buys: a data hole
    d["taker_ls_vol_ratio"] = d.taker_ls_vol_ratio.mask(d.taker_ls_vol_ratio == 0)
    hour = d.index.floor("1h")
    last = ~pd.Series(hour).duplicated(keep="last").to_numpy()  # the LAST snapshot stamped inside each hour
    v, ts, stamp = d[last], hour[last], d.index[last]
    keep = np.asarray(ts + H + pd.Timedelta("10min") <= now) & v.notna().any(axis=1).to_numpy()
    v, ts, stamp = v[keep], ts[keep].astype("datetime64[ns, UTC]"), stamp[keep]
    out = pd.DataFrame({"ts": ts, "available_at": ts + H + pd.Timedelta("10min")})
    for c in METRIC_COLS.values():
        out[c] = v[c].to_numpy(dtype="float64")
    sus = np.zeros(len(out))
    for lo, hi in SUSPECT_WINDOWS:
        sus[np.asarray((ts >= pd.Timestamp(lo, tz="UTC")) & (ts < pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D")))] = 1.0
    out["suspect"] = sus
    gaps = pd.date_range(out.ts.iloc[0], out.ts.iloc[-1], freq="1h").difference(pd.DatetimeIndex(out.ts))
    stats = {
        "archive_last_stamp": str(last_arch),
        "rows_from_rest": int((out.ts > last_arch.floor("1h")).sum()),
        "missing_hours": int(len(pd.date_range(out.ts.iloc[0], out.ts.iloc[-1], freq="1h")) - len(out)),
        "hours_last_snapshot_before_55": int((stamp.minute != 55).sum()),
        "missing_hours_by_day": {k: int(v) for k, v in pd.Series(gaps.strftime("%Y-%m-%d")).value_counts().sort_index().items()},
        "zero_oi_values_set_to_nan": zeros,
        "zero_taker_ratios_set_to_nan": zero_taker,
        "nan_share": {c: round(float(out[c].isna().mean()), 4) for c in METRIC_COLS.values()},
        "rest_vs_archive_overlap_n_and_median_rel_diff": check,
    }
    return out, stats


# ---------------------------------------------------------------- output

def save(df: pd.DataFrame, name: str):
    tmp = OUT / f"{name}.tmp"
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(OUT / f"{name}.parquet")


def entry(name: str, df: pd.DataFrame, stats: dict, **kw) -> dict:
    return {"file": f"{name}.parquet", **kw, "freq": "1h", "first_ts": df.ts.iloc[0].isoformat(),
            "last_ts": df.ts.iloc[-1].isoformat(), "rows": int(len(df)),
            "fetched_at": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), "build_stats": stats}


def plan_bars(kind: str, sym: str) -> list:
    """Monthly zips, plus the daily zips of every month that has no monthly file."""
    monthly = s3_list(f"data/futures/um/monthly/{kind}/{sym}/1h/")
    have = {k[0][-11:-4] for k in monthly}
    daily = [k for k in s3_list(f"data/futures/um/daily/{kind}/{sym}/1h/") if k[0][-14:-7] not in have]
    return [(local_path(kind, sym, k), k, s) for k, s, _ in monthly + daily]


def main() -> int:
    budget = float(sys.argv[sys.argv.index("--max-seconds") + 1]) if "--max-seconds" in sys.argv else 1e9
    deadline = time.monotonic() + budget
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    log("run start")

    plans, reuploaded = {}, {}
    for coin in COINS:
        sym = coin.upper() + "USDT"
        m = s3_list(f"data/futures/um/daily/metrics/{sym}/")
        reuploaded[coin] = (sum((pd.Timestamp(lm) - pd.Timestamp(k[-14:-4], tz="UTC")).days > 5 for k, _, lm in m), len(m))
        plans[coin] = {
            "metrics": [(local_path("metrics", sym, k), k, s) for k, s, _ in m],
            "premiumIndexKlines": plan_bars("premiumIndexKlines", sym),
            "klines": plan_bars("klines", sym),
        }
    # the small kline packs first, then the many daily metrics files
    jobs = [j for kind in ("klines", "premiumIndexKlines", "metrics") for c in COINS for j in plans[c][kind]]
    left = download(jobs, deadline)
    if left:
        log(f"{left} zips still missing - run again")
        return 3

    now = pd.Timestamp(get("fapi", FAPI + "/fapi/v1/time").json()["serverTime"], unit="ms", tz="UTC")
    log(f"all zips present; building at server time {now:%Y-%m-%d %H:%M}")
    man_path = OUT / "MANIFEST.json"
    manifest = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    errors = []

    def write_manifest():
        tmp = man_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        tmp.replace(man_path)

    for coin in COINS:
        sym = coin.upper() + "USDT"
        files = {k: [j[0] for j in v] for k, v in plans[coin].items()}
        for series in ("metrics", "premium", "perpkl"):
            name = f"{series}_{coin}_1h"
            try:
                if series == "metrics":
                    df, st = build_metrics(files["metrics"], sym, now)
                    n_re, n_all = reuploaded[coin]
                    e = entry(
                        name, df, st,
                        description=(f"{sym} perp positioning, hourly: the LAST 5-minute snapshot stamped inside the hour [ts, ts+1h). "
                                     "oi_contracts = open interest in base-coin units; oi_usd = its USDT value; ls_acct_ratio = long/short ratio of all "
                                     "accounts; top_acct_ratio = top traders by account count; top_pos_ratio = top traders by position size; "
                                     "taker_ls_vol_ratio = taker buy/sell volume of ONE 5-minute bar (the one ending at that snapshot, normally "
                                     "minute 50-55), NOT of the whole hour; suspect = 1 in the known-bad windows."),
                        source_url=f"{VISION}data/futures/um/daily/metrics/{sym}/ ; newest hours {FAPI}/futures/data/(openInterestHist, *LongShort*Ratio, takerlongshortRatio)",
                        unit="base-coin units; USDT; ratios; suspect 0/1",
                        availability_rule=("available_at = hour end + 10 minutes. Binance publishes each 5-minute snapshot through its public API a few "
                                           "minutes late at most (the archive's daily file comes a day or more later, so a live user reads the API). "
                                           "The historical publication delay of old rows is not recorded anywhere; the margin is an assumption."),
                        revisable=True,
                        revision_note=(f"Binance rewrites archive files: {n_re} of {n_all} daily files of {sym} carry an upload date more than 5 days "
                                       "after their day. Measured once (2026-12-26) on the on-the-hour snapshots of these nine coins against an older hourly "
                                       "copy held on this machine: outside 2026-10-27..11-15 only 0.04% of 1.6 million values differ by more than 0.2% "
                                       "(2022-03: about 6%); inside that window the current files are stamped 5 minutes LATER than the older copy. "
                                       "Stored values are the files as downloaded now, not first prints."),
                        known_problems=[
                            "Crowd figures (long/short ratios) are known to be WRONG from 2022-02-18 to 2022-05-09 (per the lab's task brief, not re-proved here): suspect = 1.0 on all hours of that window.",
                            "Binance re-stamped the rows of 2026-10-27..2026-11-15 by 5 minutes: suspect = 1.0 on all hours of those days. The lab's brief "
                            "says ..11-14; the comparison with the older copy shows 11-15 shifted too, so it is flagged as well. The current stamps are "
                            "consistent with the 5-minute klines (BTC taker ratio checked on 10-28, 11-05, 11-13, as on days outside the window); "
                            "the older copy was 5 minutes EARLY there.",
                            "Stamp convention (checked against 5-minute klines and the REST API): a snapshot stamped X is the state at X, and its taker ratio "
                            "covers the bar [X-5min, X). The value of hour ts is therefore normally the snapshot at ts+55min, not at the hour end.",
                            "Archive cells can be empty and are kept as NaN, never filled: top_acct_ratio and top_pos_ratio are blank for long stretches "
                            "from December 2021 to December 2022 (coins listed by then), taker_ls_vol_ratio from December 2021 to May 2022.",
                            "Exact zeros in open interest or in the taker ratio are treated as missing (NaN). Extreme taker ratios of thin 5-minute bars are kept.",
                            "Hours with no snapshot at all have no row (build_stats.missing_hours_by_day).",
                            "Newest hours come from the REST API (ratios rounded to 4 decimals there) until the daily file appears.",
                        ])
                elif series == "premium":
                    df, st = build_bars(files["premiumIndexKlines"], sym, "/fapi/v1/premiumIndexKlines", PREM_COLS, [1, 2, 3, 4], now)
                    e = entry(
                        name, df, st,
                        description=f"{sym} premium index (perp premium over the index) 1-hour bars. "
                                    "Holes in the archive and the hours after its last file come from the REST API (build_stats.rows_from_rest); "
                                    "hours that neither has are absent (build_stats.missing_hours).",
                        source_url=f"{VISION}data/futures/um/monthly/premiumIndexKlines/{sym}/1h/ (+ daily files, REST /fapi/v1/premiumIndexKlines)",
                        unit="fraction of index price (0.0001 = 1 bp)",
                        availability_rule="available_at = bar start + 1 h + 1 min: a bar is final at its close; 1 minute margin. Closed bars only.",
                        revisable=False, revision_note="")
                else:
                    df, st = build_bars(files["klines"], sym, "/fapi/v1/klines", KL_COLS, KL_IDX, now)
                    e = entry(
                        name, df, st,
                        description=f"{sym} perpetual 1-hour klines with trade count and taker-buy volume. "
                                    "Holes in the archive and the hours after its last file come from the REST API (build_stats.rows_from_rest); "
                                    "hours that neither has are absent (build_stats.missing_hours).",
                        source_url=f"{VISION}data/futures/um/monthly/klines/{sym}/1h/ (+ daily files, REST /fapi/v1/klines)",
                        unit="price in USDT; volume and taker_buy_base in base coin; quote_volume and taker_buy_quote in USDT; trades = count",
                        availability_rule="available_at = bar start + 1 h + 1 min: a bar is final at its close; 1 minute margin. Closed bars only.",
                        revisable=False, revision_note="")
                save(df, name)
                manifest[name] = e
                write_manifest()
                log(f"{name}: {len(df)} rows, last {df.ts.iloc[-1]:%m-%d %H:%M}, missing h {st['missing_hours']}, rest rows {st['rows_from_rest']}")
            except Banned:
                raise
            except Exception as ex:  # noqa: BLE001
                errors.append(f"{name}: {type(ex).__name__}: {ex}")
                log(f"FAILED {errors[-1][:300]}")
    log(f"run end, {len(errors)} series failed")
    return 1 if errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Banned as e:
        log(f"BANNED: {e}")
        sys.exit(2)
