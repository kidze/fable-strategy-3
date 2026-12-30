"""Pack `onchain`: cycle and sentiment inputs (Coin Metrics community, Fear & Greed, Deribit DVOL).

    .venv\\Scripts\\python.exe -X utf8 scripts\\ext\\onchain.py

Re-runnable: each run refreshes the pack to "now". Public endpoints only, no keys.
Contract: docs/EXT_CONTRACT.md. Log: scratch/onchain/download.log
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "onchain"
SCRATCH = ROOT / "scratch" / "onchain"
LOG = SCRATCH / "download.log"

DAY = pd.Timedelta("1D")
HOUR = pd.Timedelta("1h")
MIN_GAP_S = 0.5  # at most 2 requests a second per host

# ---- Coin Metrics availability rule (bump RULE when the rule changes) ----------------------------
RULE = "cm-v1"
CM_BASE_LAG = pd.Timedelta("36h")                  # day D 00:00 -> D+1 12:00
CM_LIVE_FROM = pd.Timestamp("2021-02-26", tz="UTC")  # earlier days carry a bulk back-compute stamp
CM_MAX_DELAY = pd.Timedelta("60D")                 # a later completion stamp = recompute, not delay
CM_COMPLETION_MARGIN = HOUR

CM_API = "https://community-api.coinmetrics.io/v4"
CM_METRICS = {  # Coin Metrics name -> (column, unit)
    "CapMVRVCur": ("cap_mvrv_cur", "ratio"),
    "CapMrktCurUSD": ("cap_mrkt_cur_usd", "USD"),
    "CapMrktEstUSD": ("cap_mrkt_est_usd", "USD"),
    "PriceUSD": ("price_usd", "USD"),
    "PriceBTC": ("price_btc", "BTC"),
    "ROI30d": ("roi_30d", "percent"),
    "ROI1yr": ("roi_1yr", "percent"),
    "SplyCur": ("sply_cur", "coins"),
    "SplyExpFut10yr": ("sply_exp_fut_10yr", "coins"),
    "IssTotNtv": ("iss_tot_ntv", "coins/day"),
    "IssTotUSD": ("iss_tot_usd", "USD/day"),
    "FeeTotNtv": ("fee_tot_ntv", "coins/day"),
    "HashRate": ("hash_rate", "TH/s"),
    "BlkCnt": ("blk_cnt", "count/day"),
    "AdrActCnt": ("adr_act_cnt", "count/day"),
    "AdrBalCnt": ("adr_bal_cnt", "count"),
    "TxCnt": ("tx_cnt", "count/day"),
    "TxTfrCnt": ("tx_tfr_cnt", "count/day"),
    "FlowInExNtv": ("flow_in_ex_ntv", "coins/day"),
    "FlowInExUSD": ("flow_in_ex_usd", "USD/day"),
    "FlowOutExNtv": ("flow_out_ex_ntv", "coins/day"),
    "FlowOutExUSD": ("flow_out_ex_usd", "USD/day"),
    "SplyExNtv": ("sply_ex_ntv", "coins"),
    "SplyExUSD": ("sply_ex_usd", "USD"),
    "volume_reported_spot_usd_1d": ("volume_reported_spot_usd_1d", "USD/day"),
}
CM_SKIP = {"btc": {"PriceBTC"}}  # constant 1

# Revision facts measured 2026-12-26: today's values against Coin Metrics' own published CSV of
# 2026-03-26 (github.com/coinmetrics/data, commit 606d84a244c5), all days in both.
_FLOWS = ["flow_in_ex_ntv", "flow_in_ex_usd", "flow_out_ex_ntv", "flow_out_ex_usd",
          "sply_ex_ntv", "sply_ex_usd"]
CM_REVISABLE = {
    "btc": _FLOWS + ["adr_bal_cnt", "cap_mrkt_cur_usd", "sply_cur"],
    "eth": _FLOWS,
}
CM_REVISION_NOTE = {
    "btc": (
        "Revisable: " + ", ".join(CM_REVISABLE["btc"]) + ". The file holds TODAY's values, not first "
        "prints. EXCHANGE FLOWS AND SUPPLY ON EXCHANGE are rewritten in bulk (values are flagged 'flash'; "
        "a rewrite is stamped April 2026). Today against the 2026-03-26 copy, days since 2021: flow in/out "
        "median change 4%, 95th percentile 31-36%; supply on exchange median 9%; daily net flow correlates "
        "only 0.55 with the old one and changes sign on 21% of days. Over all history about 85% of days "
        "moved more than 1% (median 47-86%). The 2026-05-24 copy equals today's flows. adr_bal_cnt: about "
        "1% lower today (p95 3%). cap_mrkt_cur_usd and sply_cur: about 0.0005% (negligible). Identical to "
        "the 2026-03-26 copy (no revision seen): cap_mvrv_cur, hash_rate, fees, issuance, tx and active "
        "address counts, ROI, volume; price_usd differs on one day by 0.0008%."),
    "eth": (
        "Revisable: " + ", ".join(CM_REVISABLE["eth"]) + ". The file holds TODAY's values, not first "
        "prints. EXCHANGE FLOWS AND SUPPLY ON EXCHANGE were rewritten in bulk (status stamps in September "
        "2026). Today against the 2026-03-26 copy, days since 2021: flow in/out median change 24-27%, 95th "
        "percentile 59-66%; supply on exchange median 96%, 95th percentile 129%; daily net flow correlates "
        "only 0.48 with the old one and changes sign on 34% of days. Do not treat a backtest on these six "
        "columns as something a trader could have traded. All other columns, cap_mvrv_cur included, are "
        "identical to the 2026-03-26 copy."),
}


def log(msg: str) -> None:
    line = f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M:%S} {msg}"
    print(msg, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


class Http:
    def __init__(self) -> None:
        self.s = requests.Session()
        self.s.headers["User-Agent"] = "generic-data-client/1.0"
        self.last: dict[str, float] = {}

    def get_json(self, url: str, params: dict | None = None) -> dict:
        host = urlparse(url).netloc
        err = ""
        for attempt in range(6):
            wait = self.last.get(host, 0.0) + MIN_GAP_S - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.last[host] = time.monotonic()
            try:
                r = self.s.get(url, params=params, timeout=90)
                if r.status_code == 418:
                    raise SystemExit(f"HTTP 418 from {host}: stopping")
                if r.status_code == 200:
                    return r.json()
                err = f"HTTP {r.status_code}: {r.text[:200]}"
                if r.status_code < 500 and r.status_code != 429:
                    break
            except (requests.RequestException, ValueError) as e:
                err = repr(e)
            log(f"retry {attempt + 1} {host}: {err[:120]}")
            time.sleep(min(60, 2 ** attempt * 2))
        raise RuntimeError(f"{url}: {err}")


def utc_ns(s: pd.Series) -> pd.Series:
    return s.astype("datetime64[ns, UTC]")


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    df = df.sort_values("ts").drop_duplicates("ts", keep="last").reset_index(drop=True)
    df["ts"] = utc_ns(df["ts"])
    df["available_at"] = utc_ns(df["available_at"])
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def read_old(name: str) -> pd.DataFrame | None:
    p = OUT / f"{name}.parquet"
    return pd.read_parquet(p) if p.exists() else None


def manifest_put(name: str, entry: dict) -> None:
    path = OUT / "MANIFEST.json"
    man = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    df = pd.read_parquet(OUT / f"{name}.parquet")
    entry = {
        "file": f"{name}.parquet", **entry,
        "first_ts": df["ts"].iloc[0].isoformat(),
        "last_ts": df["ts"].iloc[-1].isoformat(),
        "rows": int(len(df)),
        "fetched_at": pd.Timestamp.now(tz="UTC").floor("s").isoformat(),
    }
    man[name] = entry
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(man, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    log(f"{name}: {entry['rows']} rows {entry['first_ts'][:16]} -> {entry['last_ts'][:16]}")


# ---- Coin Metrics ---------------------------------------------------------------------------------
def cm_served(http: Http, asset: str) -> set[str]:
    j = http.get_json(f"{CM_API}/catalog-v2/asset-metrics", {"assets": asset, "page_size": 100})
    out = set()
    for a in j["data"]:
        for m in a["metrics"]:
            if any(f["frequency"] == "1d" and f.get("community") for f in m["frequencies"]):
                out.add(m["metric"])
    return out


def coinmetrics(http: Http, asset: str) -> None:
    name = f"cm_{asset}_daily"
    served = cm_served(http, asset)
    want = [m for m in CM_METRICS if m in served and m not in CM_SKIP.get(asset, set())]
    url = f"{CM_API}/timeseries/asset-metrics"
    params = {"assets": asset, "metrics": ",".join(want + ["AssetCompletionTime"]),
              "frequency": "1d", "page_size": 10000, "paging_from": "start"}
    rows: list[dict] = []
    for _ in range(100):
        j = http.get_json(url, params)
        rows += j["data"]
        url, params = j.get("next_page_url"), None
        if not url:
            break
    raw = pd.DataFrame(rows)
    df = pd.DataFrame({"ts": pd.to_datetime(raw["time"], utc=True)})
    for m in want:
        col = CM_METRICS[m][0]
        df[col] = pd.to_numeric(raw.get(m), errors="coerce").astype("float64")
    done = pd.to_datetime(pd.to_numeric(raw["AssetCompletionTime"], errors="coerce"), unit="s", utc=True)

    avail = df["ts"] + CM_BASE_LAG
    delay = done - (df["ts"] + DAY)
    late = done + CM_COMPLETION_MARGIN
    use_late = (df["ts"] >= CM_LIVE_FROM) & (delay <= CM_MAX_DELAY) & (late > avail)
    df["available_at"] = avail.where(~use_late, late.dt.ceil("min"))

    cols = [CM_METRICS[m][0] for m in want]
    # a day without a completion stamp is still being computed: leave it for the next run
    df = df[done.notna() & df[cols].notna().any(axis=1)].copy()

    # keep the EARLIEST availability ever derived for a day, so a later recompute cannot move it
    old = read_old(name)
    man_path = OUT / "MANIFEST.json"
    man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    if old is not None and man.get(name, {}).get("rule_version") == RULE:
        prev = df["ts"].map(old.set_index("ts")["available_at"])
        df["available_at"] = utc_ns(df["available_at"]).where(
            prev.isna() | (utc_ns(df["available_at"]) <= prev), prev)
        common = df.set_index("ts").index.intersection(old.set_index("ts").index)
        a, b = df.set_index("ts").loc[common], old.set_index("ts").loc[common]
        for c in [c for c in cols if c in b.columns]:
            n = int((~np.isclose(a[c], b[c], rtol=1e-6, atol=0, equal_nan=True)).sum())
            if n:
                log(f"{name}: {n} past values of {c} changed since the previous run")
        lost = set(old["ts"]) - set(df["ts"])
        if lost:
            log(f"{name}: WARNING {len(lost)} days of the previous file are no longer served")

    write_parquet(df[["ts", "available_at"] + cols], OUT / f"{name}.parquet")

    d = df["ts"] >= CM_LIVE_FROM
    n_late = int((df.loc[d, "available_at"] - df.loc[d, "ts"] > CM_BASE_LAG).sum())
    starts = {c: f"{df.loc[df[c].notna(), 'ts'].min():%Y-%m-%d}" for c in cols}
    ends = {c: f"{df.loc[df[c].notna(), 'ts'].max():%Y-%m-%d}" for c in cols}
    stopped = {c: e for c, e in ends.items() if pd.Timestamp(e, tz="UTC") < df["ts"].max() - 7 * DAY}
    manifest_put(name, {
        "description": (
            f"Coin Metrics community daily on-chain, market and exchange-flow metrics for {asset.upper()}; "
            "ts = the UTC day D (00:00-24:00) the row describes, price_usd and caps are at the close of D. "
            "Realised cap is not served free: cap_mrkt_cur_usd / cap_mvrv_cur gives it. NaN where a metric "
            "has not started yet or has stopped."),
        "source_url": f"{CM_API}/timeseries/asset-metrics?assets={asset}&frequency=1d&metrics=...",
        "unit": "; ".join(f"{CM_METRICS[m][0]}={CM_METRICS[m][1]}" for m in want),
        "freq": "1d",
        "availability_rule": (
            "D+1 12:00 UTC. From 2021-02-26 on, where Coin Metrics' AssetCompletionTime stamp (+1h) is "
            f"later than that, the stamp is used instead ({n_late} days in this file; delays up to about "
            "45 days). Normal completion is D+1 01:30-05:00 UTC. A stamp more than 60 days after the day "
            "is read as a recompute and ignored. Days before 2021-02-26 were back-computed in one batch "
            "(stamped 2021-02-26): D+1 12:00 is assumed for them, nobody saw exactly these values then. "
            "The earliest available_at derived for a day is kept across re-runs."),
        "rule_version": RULE,
        "revisable": True,
        "revisable_columns": [c for c in CM_REVISABLE[asset] if c in cols],
        "revision_note": CM_REVISION_NOTE[asset],
        "column_start": starts,
        "column_stopped": stopped,
    })


# ---- Fear and Greed -------------------------------------------------------------------------------
def fear_greed(http: Http) -> None:
    url = "https://api.alternative.me/fng/?limit=0&format=json"
    j = http.get_json(url)
    stamp = pd.to_datetime([int(x["timestamp"]) for x in j["data"]], unit="s", utc=True)
    df = pd.DataFrame({"stamp": stamp, "value": [float(x["value"]) for x in j["data"]]})
    if (df["stamp"] != df["stamp"].dt.floor("D")).any():
        raise RuntimeError("fear_greed: a stamp is not at 00:00 UTC, the timing rule needs review")
    now = pd.Timestamp.now(tz="UTC")
    df = df[(df["stamp"] <= now) & df["value"].between(0, 100)].copy()
    df["ts"] = df["stamp"] - DAY
    df["available_at"] = df["stamp"] + HOUR
    write_parquet(df[["ts", "available_at", "value"]], OUT / "fear_greed.parquet")
    manifest_put("fear_greed", {
        "description": (
            "alternative.me Crypto Fear and Greed Index (0 = extreme fear, 100 = extreme greed). ts is ONE "
            "DAY BEFORE the API stamp: the value stamped D is published just after D 00:00 UTC from data "
            "of day D-1. Source has no value for a few days (API stamps 2018-04-14..16 and 2024-10-26)."),
        "source_url": url,
        "unit": "index 0-100",
        "freq": "1d",
        "availability_rule": (
            "available_at = API stamp D 00:00 UTC + 1 h (= ts + 25 h). Evidence: the API's time_until_update "
            "counts down to 00:00 UTC, archived copies show the new value by 00:14 UTC, and its daily change "
            "correlates 0.57 with BTC's move on D-1 and 0.03 with the move on D."),
        "revisable": False,
        "revision_note": (
            "No value changed between 6 archived full-history copies (web.archive.org, 2021-06 to 2026-11) "
            "and the 2026-12-26 download."),
    })


# ---- Deribit DVOL ---------------------------------------------------------------------------------
def dvol(http: Http, cur: str) -> None:
    name = f"dvol_{cur.lower()}_1h"
    url = "https://www.deribit.com/api/v2/public/get_volatility_index_data"
    old = read_old(name)
    start = pd.Timestamp("2021-01-01", tz="UTC") if old is None else old["ts"].max() - 7 * DAY
    start_ms = int(start.timestamp() * 1000)
    end_ms = int(time.time() * 1000)
    bars: list[list] = []
    for _ in range(500):
        res = http.get_json(url, {"currency": cur, "resolution": 3600,
                                  "start_timestamp": start_ms, "end_timestamp": end_ms})["result"]
        bars += res["data"]
        cont = res.get("continuation")
        if not cont:
            break
        end_ms = int(cont)
    else:
        raise RuntimeError(f"{name}: paging did not finish")
    df = pd.DataFrame(bars, columns=["ms", "open", "high", "low", "close"])
    df["ts"] = pd.to_datetime(df["ms"], unit="ms", utc=True)
    df = df.drop(columns="ms").astype({c: "float64" for c in ("open", "high", "low", "close")})
    df["available_at"] = df["ts"] + HOUR + pd.Timedelta("1min")
    df = df[df["available_at"] <= pd.Timestamp.now(tz="UTC")]  # drop the bar still forming
    df = df[["ts", "available_at", "open", "high", "low", "close"]]
    if old is not None:
        df = pd.concat([old, df], ignore_index=True)
    write_parquet(df, OUT / f"{name}.parquet")
    full = pd.read_parquet(OUT / f"{name}.parquet")
    holes = int(((full["ts"].iloc[-1] - full["ts"].iloc[0]) / HOUR) + 1 - len(full))
    manifest_put(name, {
        "description": (
            f"Deribit DVOL {cur} 30-day implied volatility index, hourly OHLC; ts = bar start. "
            f"{holes} hourly bars missing at the source."),
        "source_url": f"{url}?currency={cur}&resolution=3600",
        "unit": "annualised volatility, percentage points",
        "freq": "1h",
        "availability_rule": "bar start + 1 h + 1 min (the bar is complete at bar start + 1 h); the bar still "
                             "forming at download time is dropped",
        "revisable": False,
        "revision_note": "Exchange index computed in real time; no revision seen or announced, not tested "
                         "against an older copy.",
    })


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    http = Http()
    failed = []
    jobs = [("cm_btc", lambda: coinmetrics(http, "btc")), ("cm_eth", lambda: coinmetrics(http, "eth")),
            ("fear_greed", lambda: fear_greed(http)),
            ("dvol_btc", lambda: dvol(http, "BTC")), ("dvol_eth", lambda: dvol(http, "ETH"))]
    for job, fn in jobs:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            log(f"FAILED {job}: {e!r}")
            failed.append(job)
    if failed:
        raise SystemExit(f"failed: {failed}")


if __name__ == "__main__":
    main()
