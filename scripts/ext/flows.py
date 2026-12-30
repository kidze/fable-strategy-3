"""Downloader of the `flows` outside-data pack (docs/EXT_CONTRACT.md).

    python -X utf8 scripts/ext/flows.py                 refresh every series
    python -X utf8 scripts/ext/flows.py cot upbit ...   refresh some groups
    groups: stables stables_cm etf cot coinbase upbit usdkrw

Public endpoints only, plain GETs, at most ~3.5 requests a second per host.
Re-runnable: every run refreshes the pack to "now". Coinbase is resumable
(the parquet is checkpointed and the next run continues from its end).
A group that fails keeps its old files; the script then exits 1.
"""
from __future__ import annotations

import datetime as dt
import html
import io
import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "flows"
SCRATCH = ROOT / "scratch" / "flows"
CFTC_CACHE = SCRATCH / "raw_cftc"
LOG = SCRATCH / "flows.log"

UA_PLAIN = "research-data-client/1.0"
UA_BROWSER = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")

_last_call: dict[str, float] = {}
_session = requests.Session()


def now_utc() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC")


def log(msg: str) -> None:
    line = f"{now_utc():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def get(url: str, params: dict | None = None, ua: str = UA_PLAIN, tries: int = 6,
        min_gap: float = 0.28, timeout: int = 60) -> requests.Response:
    host = urlsplit(url).netloc
    err = ""
    for i in range(tries):
        wait = _last_call.get(host, 0.0) + min_gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_call[host] = time.monotonic()
        try:
            r = _session.get(url, params=params, headers={"User-Agent": ua}, timeout=timeout)
        except requests.RequestException as e:
            err = repr(e)[:200]
        else:
            if r.status_code == 200:
                return r
            err = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404, 418):
                break  # not going to change by asking again
        if i < tries - 1:
            time.sleep(min(2 ** i, 20))
    raise RuntimeError(f"GET {url} failed: {err}")


def utc_ns(s) -> pd.Series:
    return pd.to_datetime(s, utc=True).astype("datetime64[ns, UTC]")


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def save(name: str, df: pd.DataFrame, meta: dict) -> None:
    df = df.copy()
    df["ts"] = utc_ns(df["ts"])
    df["available_at"] = utc_ns(df["available_at"])
    vals = [c for c in df.columns if c not in ("ts", "available_at")]
    df[vals] = df[vals].astype("float64")
    df = (df.dropna(subset=vals, how="all").sort_values("ts")
            .drop_duplicates("ts", keep="last").reset_index(drop=True))
    df = df[["ts", "available_at", *vals]]
    if df.empty:
        raise RuntimeError(f"{name}: no rows")
    path = OUT / f"{name}.parquet"
    if path.exists():
        old = len(pd.read_parquet(path, columns=["ts"]))
        if len(df) < 0.97 * old:
            raise RuntimeError(f"{name}: new pull has {len(df)} rows, file has {old}; kept the old file")
    write_parquet(df, path)
    man_path = OUT / "MANIFEST.json"
    man = json.loads(man_path.read_text(encoding="utf-8")) if man_path.exists() else {}
    man[name] = {
        "file": f"{name}.parquet", **meta,
        "first_ts": df["ts"].iloc[0].isoformat(), "last_ts": df["ts"].iloc[-1].isoformat(),
        "rows": int(len(df)), "fetched_at": now_utc().isoformat(timespec="seconds"),
    }
    tmp = man_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(man, indent=2), encoding="utf-8")
    os.replace(tmp, man_path)
    log(f"saved {name}: {len(df)} rows {df['ts'].iloc[0]:%Y-%m-%d} -> {df['ts'].iloc[-1]:%Y-%m-%d %H:%M}")


# ---------------------------------------------------------------- stablecoins
STABLE_RULE = ("ts = DefiLlama day (00:00 UTC stamp); available_at = day + 2 days 00:00 UTC. "
               "The running day's live snapshot is left out.")
STABLE_REV = ("DefiLlama back-fills and corrects history (new coins and chains are added to past days); "
              "size of revisions not measured. Early history is badly incomplete: 2018 totals are a small "
              "fraction of the real supply with daily jumps up to +27000%, and coverage steps go on until "
              "April 2020 (USDT +34% on 2020-01-03, +47% on 2020-04-03). AFTER APRIL 2020 THE SERIES IS STILL "
              "NOT CLEAN: it has false steps and one- to four-day glitches that look like real mints and burns. "
              "They are the source's values and are left as served (do not repair a glitch with the later "
              "rebound: that looks ahead). Known ones below, found 2026-12-26 by comparing with Coin Metrics and "
              "DefiLlama's own per-chain figures; NOT a complete list, smaller ones may remain. Leave these days "
              "out of any change-in-supply signal, or check it against stables_usdt_cm / stables_usdc_cm. ")
STABLE_KNOWN = {
    "stables_total": (
        "Total: 2020-09-01 (-4.6%, climbs back over the next days); 2020-09-15/16 (-4.9%, +6.8%); "
        "2021-02-03/04 (-3.8%, +7.2%); 2021-05-31/06-01 (-1.9%, +3.3%); 2021-08-24/25 (-2.0%, +1.7%); "
        "2022-01-02 (+3.1%, the USDC coverage step); 2024-04-18 to 04-21 (the USDC Base glitch, up to 1.9%)."),
    "stables_usdt": (
        "USDT: 2020-09-01 (-5.3%, climbs back over the next days); 2020-09-15/16 (-7.3%, +7.8%); "
        "2021-02-03/04 (-6.1%, +9.8%); 2021-05-31/06-01 (-3.2%, +5.0%); 2021-08-24/25 (-3.0%, +3.1%); "
        "2021-12-09/10 (-2.6%, +2.6%). All but the first are round 1 or 2 billion drops of the Tron figure, "
        "with the total back within days."),
    "stables_usdc": (
        "USDC: 2022-01-02 (+11.9%: a coverage step in DefiLlama's total, not a mint; it is absent from the "
        "sum of its chains, and the level just before is about 12% low against Coin Metrics); "
        "2024-04-18 to 04-21 (-6.5%, +8.6%, -4.4%, +7.5%: the Base chain figure alternates between 0 and "
        "2.24 billion)."),
}
CM_URL = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
CM_REV = {
    "stables_usdt_cm": (
        "Known one-day falls: 2022-06-20 -14.0% (68 bn after 79 bn) and 2023-06-21 -3.5%, both while DefiLlama "
        "is flat: consistent with Tether destroying unissued treasury stock. Its mints often arrive as exact "
        "1 bn steps that may sit in treasury and are not money coming in."),
    "stables_usdc_cm": (
        "Known step: 2024-02-15 -10.3% (31.3 to 28.0 bn) with its Ethereum and Tron figures unchanged, so "
        "coverage or accounting, not redemptions. Its chain coverage differs from DefiLlama's and drifts: "
        "about 20% above it in late 2023, about 12% below it in late 2026."),
}


def stables() -> None:
    today = now_utc().normalize()

    def frame(rows: list[dict]) -> pd.DataFrame:
        df = pd.DataFrame(rows)
        df["ts"] = pd.to_datetime(df.pop("date").astype("int64"), unit="s", utc=True).dt.normalize()
        df = df[df["ts"] < today].copy()
        df["available_at"] = df["ts"] + pd.Timedelta(days=2)
        return df

    j = get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=120).json()
    rows = [{"date": x["date"],
             "usd": float(sum(x["totalCirculatingUSD"].values())),
             "usd_pegged_usd": float(x["totalCirculatingUSD"].get("peggedUSD", np.nan))} for x in j]
    save("stables_total", frame(rows), {
        "description": "All stablecoins in circulation, USD value. usd = every peg type; usd_pegged_usd = USD-pegged only.",
        "source_url": "https://stablecoins.llama.fi/stablecoincharts/all",
        "unit": "USD", "freq": "1d", "availability_rule": STABLE_RULE,
        "revisable": True, "revision_note": STABLE_REV + STABLE_KNOWN["stables_total"]})

    for name, num, coin in (("stables_usdt", 1, "USDT"), ("stables_usdc", 2, "USDC")):
        url = f"https://stablecoins.llama.fi/stablecoin/{num}"
        j = get(url, timeout=180).json()
        rows = [{"date": x["date"], "usd": float(x["circulating"]["peggedUSD"])}
                for x in j["tokens"] if "peggedUSD" in (x.get("circulating") or {})]
        save(name, frame(rows), {
            "description": f"{coin} in circulation (all chains), in USD-pegged units.",
            "source_url": url, "unit": "USD (tokens at 1.0)", "freq": "1d",
            "availability_rule": STABLE_RULE, "revisable": True, "revision_note": STABLE_REV + STABLE_KNOWN[name]})


def stables_cm() -> None:
    """Second, independent supply series from the chains themselves (Coin Metrics community, no key)."""
    today = now_utc().normalize()
    for name, asset, coin in (("stables_usdt_cm", "usdt", "USDT"), ("stables_usdc_cm", "usdc", "USDC")):
        j = get(CM_URL, params={"assets": asset, "metrics": "SplyCur", "frequency": "1d",
                                "start_time": "2017-01-01", "page_size": 10000}).json()
        rows = list(j["data"])
        for _ in range(20):
            if not j.get("next_page_url"):
                break
            j = get(j["next_page_url"]).json()
            rows.extend(j["data"])
        df = pd.DataFrame({"ts": pd.to_datetime([r["time"][:10] for r in rows], utc=True),
                           "usd": pd.to_numeric([r["SplyCur"] for r in rows], errors="coerce")})
        df = df[df["ts"] < today].copy()
        df["available_at"] = df["ts"] + pd.Timedelta(days=2)
        save(name, df, {
            "description": (f"{coin} current supply (Coin Metrics SplyCur): tokens existing on the chains Coin "
                            "Metrics covers, INCLUDING stock the issuer holds unissued. A different measure "
                            "from DefiLlama's circulating supply; data licence CC BY-NC 4.0 (non-commercial)."),
            "source_url": f"{CM_URL}?assets={asset}&metrics=SplyCur&frequency=1d",
            "unit": "USD (tokens at 1.0)", "freq": "1d",
            "availability_rule": ("ts = the day (00:00 UTC); the value is the supply at the end of that day; "
                                  "available_at = day + 2 days 00:00 UTC."),
            "revisable": True,
            "revision_note": ("Coin Metrics can recompute history; no vintages kept, size of revisions not "
                              "measured. Free of DefiLlama's dips listed for that series, but it has steps of "
                              "its own. " + CM_REV[name])})


# ------------------------------------------------------------------ ETF flows
def _cell(c: str) -> float:
    c = c.replace(",", "").strip()
    if c in ("", "-"):
        return np.nan
    neg = c.startswith("(") and c.endswith(")")
    v = float(c.strip("()"))
    return -v if neg else v


def farside(name: str, url: str, start: str, asset: str) -> None:
    page = get(url, ua=UA_BROWSER, tries=3).text
    tables = re.findall(r"(?is)<table.*?</table>", page)
    if not tables:
        raise RuntimeError(f"{name}: no table on the page (bot wall or layout change)")
    table = max(tables, key=len)
    rows = [[re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
             for c in re.findall(r"(?is)<t[hd][^>]*>(.*?)</t[hd]>", r)]
            for r in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", table)]
    header = next((r for r in rows if "Total" in r and len(r) > 3), None)
    if header is None or header[-1] != "Total":
        raise RuntimeError(f"{name}: header row not recognised")
    funds = [f"{h.lower()}_musd" for h in header[1:-1]]
    out = []
    for r in rows:
        if len(r) != len(header):
            continue
        try:
            day = dt.datetime.strptime(r[0], "%d %b %Y")
        except ValueError:
            continue  # header, fee, seed, total rows
        rec = {f: _cell(c) for f, c in zip(funds, r[1:-1])}
        if all(np.isnan(v) for v in rec.values()):
            continue  # holiday or not yet reported
        rec["total_musd"] = _cell(r[-1])
        rec["ts"] = pd.Timestamp(day, tz="UTC")
        out.append(rec)
    df = pd.DataFrame(out).sort_values("ts").reset_index(drop=True)
    df = df[df["ts"] >= pd.Timestamp(start, tz="UTC")].reset_index(drop=True)
    # a fresh row where a fund that reported on each of the 5 days before is still blank = partial
    partial = []
    for i in range(max(5, len(df) - 3), len(df)):
        prev = df.loc[i - 5:i - 1, funds]
        missing = [f for f in funds if prev[f].notna().all() and pd.isna(df.at[i, f])]
        if missing:
            partial.append(i)
            log(f"{name}: dropped partial row {df.at[i, 'ts']:%Y-%m-%d} (blank: {missing})")
    df = df.drop(index=partial)
    off = df[(df[funds].sum(axis=1) - df["total_musd"]).abs() > 1.0]
    if len(off):
        log(f"{name}: {len(off)} days where funds do not add up to Total, e.g. "
            f"{[f'{t:%Y-%m-%d}' for t in off['ts'].tail(5)]}")
    df["available_at"] = df["ts"] + pd.Timedelta(days=1, hours=12)
    df = df[["ts", "available_at", "total_musd", *funds]]
    save(name, df, {
        "description": f"US spot {asset} ETF daily net flows (Farside table): total and per fund.",
        "source_url": url, "unit": "USD millions", "freq": "1d",
        "availability_rule": ("ts = US trading day 00:00 UTC; available_at = next calendar day 12:00 UTC "
                              "(issuers report after the US close, some only the next morning). Days with no "
                              "fund figures (holidays) are left out; a fresh row with a fund still blank is held back."),
        "revisable": True,
        "revision_note": ("Farside fills late issuer reports and corrects cells in place, with no vintage "
                          "kept; size not measured. A late report can appear after the 12:00 UTC cut.")})


def etf() -> None:
    farside("etf_btc_flows", "https://farside.co.uk/bitcoin-etf-flow-all-data/", "2024-01-11", "Bitcoin")
    farside("etf_eth_flows", "https://farside.co.uk/ethereum-etf-flow-all-data/", "2024-07-23", "Ether")


# ------------------------------------------------------------------- CFTC COT
def _d(s: str) -> pd.Timestamp:
    return pd.Timestamp(s, tz="UTC")


# Weeks whose release was not the normal one: report date -> release date actually published/announced.
COT_DELAYED = {
    # 2018-19 government shutdown (CFTC press release 7864-19: one report each Tue and Fri from 1 Feb)
    "2018-12-24": "2019-02-01", "2018-12-31": "2019-02-05", "2019-01-08": "2019-02-08",
    "2019-01-15": "2019-02-12", "2019-01-22": "2019-02-15", "2019-01-29": "2019-02-19",
    "2019-02-05": "2019-02-22", "2019-02-12": "2019-02-26", "2019-02-19": "2019-03-01",
    "2019-02-26": "2019-03-05",
    # 2023 ION cyber incident (CFTC special announcements)
    "2023-01-31": "2023-02-24", "2023-02-07": "2023-03-03", "2023-02-14": "2023-03-08",
    "2023-02-21": "2023-03-10", "2023-02-28": "2023-03-14", "2023-03-07": "2023-03-16",
    "2023-03-14": "2023-03-21",
    # 2025 government shutdown (CFTC special announcement of 9 Dec 2025, accelerated schedule)
    "2025-09-30": "2025-11-19", "2025-10-07": "2025-11-21", "2025-10-14": "2025-11-25",
    "2025-10-21": "2025-12-02", "2025-10-28": "2025-12-05", "2025-11-04": "2025-12-09",
    "2025-11-10": "2025-12-10", "2025-11-18": "2025-12-12", "2025-11-25": "2025-12-15",
    "2025-12-02": "2025-12-17", "2025-12-09": "2025-12-19", "2025-12-16": "2025-12-23",
    "2025-12-23": "2025-12-29",
    # Christmas 2026: the release schedule shows no date between 23 and 30 Dec
    "2026-12-23": "2026-12-30",
}

COT_COLS = {
    "open_interest": "Open_Interest_All",
    "dealer_long": "Dealer_Positions_Long_All",
    "dealer_short": "Dealer_Positions_Short_All",
    "dealer_spread": "Dealer_Positions_Spread_All",
    "asset_mgr_long": "Asset_Mgr_Positions_Long_All",
    "asset_mgr_short": "Asset_Mgr_Positions_Short_All",
    "asset_mgr_spread": "Asset_Mgr_Positions_Spread_All",
    "lev_money_long": "Lev_Money_Positions_Long_All",
    "lev_money_short": "Lev_Money_Positions_Short_All",
    "lev_money_spread": "Lev_Money_Positions_Spread_All",
    "other_rept_long": "Other_Rept_Positions_Long_All",
    "other_rept_short": "Other_Rept_Positions_Short_All",
    "other_rept_spread": "Other_Rept_Positions_Spread_All",
    "nonrept_long": "NonRept_Positions_Long_All",
    "nonrept_short": "NonRept_Positions_Short_All",
}


def cot_available(report: pd.Timestamp) -> pd.Timestamp:
    ahead = (4 - report.weekday()) % 7 or 7  # first Friday after the report date
    normal = report + pd.Timedelta(days=ahead + 3, hours=21, minutes=30)
    real = COT_DELAYED.get(f"{report:%Y-%m-%d}")
    if real:
        return max(normal, _d(real) + pd.Timedelta(days=1, hours=21, minutes=30))
    return normal


def cot() -> None:
    # publicreporting.cftc.gov (Socrata) answers 403 from this machine; these are CFTC's own bulk files.
    frames = []
    year_now = now_utc().year
    for year in range(2017, year_now + 1):
        url = f"https://www.cftc.gov/files/dea/history/fut_fin_txt_{year}.zip"
        cache = CFTC_CACHE / f"fut_fin_txt_{year}.zip"
        if year >= year_now - 1 or not cache.exists():
            try:
                cache.write_bytes(get(url, timeout=120).content)
            except RuntimeError:
                if year == year_now and now_utc().month == 1:
                    log(f"cot: {year} file not published yet")
                    continue
                raise
        with zipfile.ZipFile(io.BytesIO(cache.read_bytes())) as z:
            with z.open(z.namelist()[0]) as f:
                df = pd.read_csv(f, dtype=str)
        frames.append(df)
    allx = pd.concat(frames, ignore_index=True)
    allx["code"] = allx["CFTC_Contract_Market_Code"].str.strip()
    allx["ts"] = pd.to_datetime(allx["As_of_Date_In_Form_YYMMDD"].str.strip().str.zfill(6),
                                format="%y%m%d", utc=True)
    for name, code, label in (("cot_btc", "133741", "CME Bitcoin futures (5 BTC)"),
                              ("cot_mbt", "133742", "CME Micro Bitcoin futures (0.1 BTC)"),
                              ("cot_eth", "146021", "CME Ether futures (50 ETH)")):
        d = allx[allx["code"] == code]
        out = pd.DataFrame({"ts": d["ts"]})
        for new, old in COT_COLS.items():
            out[new] = pd.to_numeric(d[old].str.strip().str.replace(",", ""), errors="coerce")
        out["available_at"] = [cot_available(t) for t in out["ts"]]
        save(name, out, {
            "description": f"CFTC Traders in Financial Futures, futures only: {label}, contract code {code}. Contracts held.",
            "source_url": "https://www.cftc.gov/files/dea/history/fut_fin_txt_<year>.zip",
            "unit": "contracts", "freq": "1w",
            "availability_rule": (
                "ts = report (positions) date: a Tuesday; Monday in holiday weeks; Monday and Wednesday "
                "twice a week from 14 Dec 2026. available_at = first Friday after the report date + 3 days, "
                "21:30 UTC. Disrupted releases (2018-19 shutdown, 2023 ION incident, 2025 shutdown, "
                "Christmas 2026) use the CFTC announced release date + 1 day, 21:30 UTC."),
            "revisable": True,
            "revision_note": ("The yearly files hold the CFTC's current figures; it re-issues a report "
                              "now and then after reporting errors. No first-print copy exists here.")})


# ------------------------------------------------------------------- Coinbase
# Bars the hourly API serves that cannot be real. ETH 2017-03-01 00:00: close 50.18 with 9.2 million ETH
# between bars near 15.8 and ~5,000 ETH an hour; Coinbase's own 1-minute history has no trade in that hour
# (none from 20:00 to 00:59). Left out, not repaired.
COINBASE_BAD_BARS = {"ETH-USD": ["2017-03-01 00:00"]}


def coinbase_one(name: str, product: str) -> None:
    url = f"https://api.exchange.coinbase.com/products/{product}/candles"
    path = OUT / f"{name}.parquet"
    hour = pd.Timedelta(hours=1)
    cols = ["open", "high", "low", "close", "volume"]
    have = pd.DataFrame(columns=["ts", *cols])
    cursor = _d("2017-01-01")
    if path.exists():
        have = pd.read_parquet(path)[["ts", *cols]]
        cursor = have["ts"].iloc[-1] - pd.Timedelta(hours=72)
    end_all = (now_utc() - pd.Timedelta(minutes=1)).floor("h") - hour  # last bar already available

    def merged(new: list) -> pd.DataFrame:
        add = pd.DataFrame(new, columns=["t", "low", "high", "open", "close", "volume"])
        add["ts"] = pd.to_datetime(add.pop("t"), unit="s", utc=True)
        parts = [x for x in (have, add[["ts", *cols]]) if len(x)]
        df = pd.concat(parts, ignore_index=True)
        df["ts"] = utc_ns(df["ts"])
        df = df[(df["ts"] >= _d("2017-01-01")) & (df["ts"] <= end_all)]
        df = df[~df["ts"].isin([_d(t) for t in COINBASE_BAD_BARS.get(product, [])])]
        df = df.drop_duplicates("ts", keep="last").sort_values("ts").reset_index(drop=True)
        df["available_at"] = df["ts"] + pd.Timedelta(hours=1, minutes=1)
        return df

    new: list = []
    calls = 0
    while cursor <= end_all:
        stop = min(cursor + 299 * hour, end_all)
        got = get(url, params={"granularity": 3600, "start": cursor.isoformat(),
                               "end": stop.isoformat()}, ua=UA_PLAIN).json()
        if not isinstance(got, list):
            raise RuntimeError(f"{name}: unexpected answer {str(got)[:200]}")
        new.extend(got)
        calls += 1
        cursor = stop + hour
        if calls % 60 == 0 and new:
            have = merged(new)[["ts", *cols]]
            new = []
            partial = have.copy()
            partial["available_at"] = partial["ts"] + pd.Timedelta(hours=1, minutes=1)
            write_parquet(partial[["ts", "available_at", *cols]], path)
            log(f"{name}: {calls} calls, up to {have['ts'].iloc[-1]:%Y-%m-%d}")
    df = merged(new)
    span = int((df["ts"].iloc[-1] - df["ts"].iloc[0]) / hour) + 1
    gap = df["ts"].diff().max()
    log(f"{name}: {span - len(df)} hours absent from {span}; longest gap {gap}")
    bad = COINBASE_BAD_BARS.get(product, [])
    save(name, df, {
        "description": f"Coinbase {product} hourly candles (spot). volume in base coin.",
        "source_url": url + "?granularity=3600", "unit": "USD / coin", "freq": "1h",
        "availability_rule": ("ts = bar start; available_at = bar start + 1 h + 1 min. The unfinished bar "
                              f"is left out. Hours Coinbase does not return are absent ({span - len(df)} of {span})."
                              + (f" Also left out as impossible API bars: {bad} UTC." if bad else "")),
        "revisable": False, "revision_note": ""})


def coinbase() -> None:
    coinbase_one("coinbase_btcusd_1h", "BTC-USD")
    coinbase_one("coinbase_ethusd_1h", "ETH-USD")


# ---------------------------------------------------------------------- Upbit
def upbit() -> None:
    url = "https://api.upbit.com/v1/candles/days"
    day = pd.Timedelta(days=1)
    today = now_utc().normalize()
    to = today  # exclusive: the running day is not asked for
    rows: list[dict] = []
    for _ in range(100):
        got = get(url, params={"market": "KRW-BTC", "count": 200,
                               "to": to.strftime("%Y-%m-%dT%H:%M:%SZ")}).json()
        if not got:
            break
        rows.extend(got)
        oldest = pd.Timestamp(got[-1]["candle_date_time_utc"], tz="UTC")
        if oldest >= to:
            break
        to = oldest
    df = pd.DataFrame({
        "ts": pd.to_datetime([r["candle_date_time_utc"] for r in rows], utc=True),
        "open": [r["opening_price"] for r in rows],
        "high": [r["high_price"] for r in rows],
        "low": [r["low_price"] for r in rows],
        "close": [r["trade_price"] for r in rows],
        "volume": [r["candle_acc_trade_volume"] for r in rows],
    })
    df = df[(df["ts"] >= _d("2017-09-01")) & (df["ts"] + day + pd.Timedelta(minutes=5) <= now_utc())].copy()
    df["available_at"] = df["ts"] + day + pd.Timedelta(minutes=5)
    save("upbit_krwbtc_1d", df, {
        "description": "Upbit KRW-BTC daily candles (day = 00:00 UTC to 24:00 UTC). volume in BTC.",
        "source_url": url + "?market=KRW-BTC", "unit": "KRW / BTC", "freq": "1d",
        "availability_rule": "ts = candle_date_time_utc; available_at = day end + 5 min. Running day left out.",
        "revisable": False, "revision_note": ""})


# -------------------------------------------------------------------- USD/KRW
# Weeks (Monday of the observation week) whose on-time release cannot be shown: -> later release date used.
# 2020-05-11: the Fed page dated 18 May now holds the 26 May release.
H10_LATE = {"2020-05-11": "2020-05-26"}


def h10_release(obs: pd.Timestamp) -> pd.Timestamp:
    """H.10 is weekly, normally Monday 16:15 New York with the week before, but the Fed has been days late.
    Thursday 23:00 UTC of the following week is after every release found (the latest were Wednesdays)."""
    week = obs - pd.Timedelta(days=obs.weekday())
    avail = week + pd.Timedelta(days=10, hours=23)
    late = H10_LATE.get(f"{week:%Y-%m-%d}")
    if late:
        avail = max(avail, _d(late) + pd.Timedelta(hours=23))
    return avail


def usdkrw() -> None:
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv"
    text = get(url, params={"id": "DEXKOUS"}, timeout=90).text
    df = pd.read_csv(io.StringIO(text))
    if list(df.columns) != ["observation_date", "DEXKOUS"]:
        raise RuntimeError(f"usdkrw: unexpected columns {list(df.columns)[:5]}")
    df = pd.DataFrame({"ts": pd.to_datetime(df["observation_date"], utc=True),
                       "value": pd.to_numeric(df["DEXKOUS"], errors="coerce")}).dropna()
    df = df[df["ts"] >= _d("2017-01-01")].copy()
    df["available_at"] = [h10_release(t) for t in df["ts"]]
    save("usdkrw", df, {
        "description": "South Korean won per US dollar, New York noon buying rate (FRED DEXKOUS, Fed H.10).",
        "source_url": url + "?id=DEXKOUS", "unit": "KRW per USD", "freq": "1d",
        "availability_rule": (
            "H.10 is published WEEKLY (normally Monday 16:15 New York) with the week before, and the Fed has "
            "released it late (office closings and other delays), so available_at = THURSDAY 23:00 UTC of the "
            "following week. Checked 2026-12-26 against the Fed release page of all 520 weeks then in the file: "
            "all were out by the Wednesday, except 2020-05-11 (that week's dated page now holds the 26 May "
            "release, so available_at = 2020-05-26 23:00). Three pages of January 2020 are dated 30 January: "
            "re-issues that corrected the dollar indexes only, not treated as late. A future delay past "
            "Thursday would not be caught."),
        "revisable": False,
        "revision_note": "H.10 daily rates are rarely corrected; no vintages kept."})


GROUPS = {"stables": stables, "stables_cm": stables_cm, "etf": etf, "cot": cot, "coinbase": coinbase, "upbit": upbit, "usdkrw": usdkrw}


def main() -> None:
    for d in (OUT, SCRATCH, CFTC_CACHE):
        d.mkdir(parents=True, exist_ok=True)
    wanted = sys.argv[1:] or list(GROUPS)
    failed = []
    for g in wanted:
        try:
            GROUPS[g]()
        except Exception as e:  # noqa: BLE001 - one source must not stop the others
            failed.append(g)
            log(f"FAILED {g}: {e!r}"[:500])
    log(f"done; failed groups: {failed or 'none'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
