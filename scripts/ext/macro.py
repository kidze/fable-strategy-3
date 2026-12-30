"""Downloader for the `macro` outside-data pack (docs/EXT_CONTRACT.md).

US monetary policy, rates, liquidity, dollar, risk and release-calendar series.
Public GETs only, no keys. Re-runnable: each run refreshes every file to "now";
ALFRED vintages already read are cached in data/ext/macro/_cache and not asked again.

    .venv/Scripts/python.exe -X utf8 scripts/ext/macro.py
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import requests
from pandas.tseries.holiday import GoodFriday, USFederalHolidayCalendar

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "ext" / "macro"
CACHE = OUT / "_cache"
LOG = ROOT / "scratch" / "macro" / "download.log"
for d in (OUT, CACHE, LOG.parent):
    d.mkdir(parents=True, exist_ok=True)

NY = "America/New_York"
NOW = pd.Timestamp.now(tz="UTC")
H = pd.Timedelta(hours=1)
DAY = pd.Timedelta(days=1)
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"
ALFRED_CSV = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
ALFRED_PAGE = "https://alfred.stlouisfed.org/series/downloaddata"
MPT_URL = ("https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/"
           "data/market-probability-tracker/mpt_histdata.xlsx")
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/ZQ=F"
FED = "https://www.federalreserve.gov/monetarypolicy/"

MANIFEST: dict[str, dict] = {}
FAILED: list[str] = []


def log(msg: str) -> None:
    line = f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------- HTTP
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Mozilla/5.0 (compatible; data-client/1.0)"})
_last: dict[str, float] = {}


class HostStopped(RuntimeError):
    pass


_stopped: set[str] = set()


def get(url: str, params=None, timeout: int = 90) -> requests.Response:
    host = urlsplit(url).netloc
    if host in _stopped:
        raise HostStopped(host)
    err = None
    for attempt in range(5):
        wait = 0.35 - (time.monotonic() - _last.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        try:
            _last[host] = time.monotonic()
            r = SESSION.get(url, params=params, timeout=timeout)
        except requests.RequestException as e:
            err = repr(e)[:200]
        else:
            if r.status_code == 200:
                return r
            if r.status_code in (418, 429):
                _stopped.add(host)
                raise HostStopped(f"{host} answered {r.status_code}")
            err = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        time.sleep(2 ** attempt)
    raise RuntimeError(f"GET {url} failed: {err}")


# ---------------------------------------------------------------- calendar
_HOL = set(USFederalHolidayCalendar().holidays("1988-01-01", "2031-12-31").date)
# Christmas-adjacent days (often closed by order) and national days of mourning: skipped, to be late.
_HOL |= {pd.Timestamp(y, 12, d).date() for y in range(1990, 2031) for d in (24, 26)}
_HOL |= {pd.Timestamp(s).date() for s in ("2004-06-11", "2007-01-02", "2018-12-05", "2025-01-09")}


def is_bday(d: pd.Timestamp) -> bool:
    return d.weekday() < 5 and d.date() not in _HOL


def on_or_after_bday(d: pd.Timestamp) -> pd.Timestamp:
    while not is_bday(d):
        d += DAY
    return d


def next_bday(d: pd.Timestamp) -> pd.Timestamp:
    return on_or_after_bday(d + DAY)


def utc(x) -> pd.DatetimeIndex:
    i = pd.DatetimeIndex(x)
    return i.tz_localize("UTC") if i.tz is None else i.tz_convert("UTC")


# ---------------------------------------------------------------- publication rules
def av_next_bday(t):   # FRED daily market series
    return next_bday(t) + 23 * H


_GOOD_FRIDAYS = set(GoodFriday.dates("2018-01-01", "2031-12-31").date)


def av_sofr(t):        # SOFR follows the US government securities calendar: nothing is published on Good Friday
    d = next_bday(t)
    while d.date() in _GOOD_FRIDAYS:
        d = next_bday(d)
    return d + 23 * H


def av_dff(t):         # weekend / holiday values of DFF appear one business day later than a weekday's
    return next_bday(on_or_after_bday(t)) + 23 * H


def av_h41(t):         # Wednesday; released Thursday 16:30 New York
    return on_or_after_bday(t + DAY) + DAY


def av_icsa(t):        # week ending Saturday; released following Thursday 08:30 New York
    return t + 5 * DAY + 14 * H


def av_nfci(t):        # week ending Friday; released following Wednesday
    return on_or_after_bday(t + 5 * DAY) + DAY


def av_stlfsi(t):      # week ending Friday; released following Thursday
    return on_or_after_bday(t + 6 * DAY) + DAY


def av_h10(t):         # H.10: released Mondays for the previous week
    monday = t - t.weekday() * DAY
    return on_or_after_bday(monday + 7 * DAY) + 23 * H


def av_eia(t):         # EIA spot prices: weekly, Wednesdays; taken as the Wednesday of the NEXT week
    monday = t - t.weekday() * DAY
    return on_or_after_bday(monday + 9 * DAY) + 23 * H


# ---------------------------------------------------------------- FRED / ALFRED
def fred_current(sid: str) -> pd.Series:
    r = get(FRED_CSV, {"id": sid, "cosd": "1990-01-01"})
    if "observation_date" not in r.text[:200]:
        raise RuntimeError("no CSV")
    d = pd.read_csv(io.StringIO(r.text), na_values=["."])
    s = pd.Series(pd.to_numeric(d[sid], errors="coerce").to_numpy(), index=utc(pd.to_datetime(d["observation_date"])))
    return s.dropna().sort_index()


def vintage_dates(sid: str) -> list[str]:
    t = get(ALFRED_PAGE, {"seid": sid}).text
    m = re.search(r'<select id="form_selected_vintage_dates".*?</select>', t, re.S)
    if not m:
        raise RuntimeError("no vintage list")
    return sorted(re.findall(r'value="(\d{4}-\d{2}-\d{2})"', m.group(0)))


def first_prints(sid: str, monthly: bool, max_lag: int, last_n: int | None = None) -> pd.DataFrame:
    """One row per period: the value in the first ALFRED vintage that held it.

    Columns: ts, vintage, value, prev_value, yago_value (all as known at that vintage),
    genuine (False = the period appeared too long after its end to be a real first release).
    """
    cpath, jpath = CACHE / f"{sid}.parquet", CACHE / f"{sid}.json"
    rows, done = [], []
    if cpath.exists() and jpath.exists():
        rows = pd.read_parquet(cpath).to_dict("records")
        done = json.loads(jpath.read_text())
    vints = [v for v in vintage_dates(sid) if v >= "1990-01-01"]
    if done:
        todo = [v for v in vints if v > done[-1]]
    else:
        todo = vints[-last_n:] if last_n else vints
    seen = {r["ts"] for r in rows}
    opening = todo[0] if todo and not done else None   # the first vintage read holds older periods too
    if todo:
        log(f"{sid}: {len(todo)} vintages to read")
    for i in range(0, len(todo), 12):          # the graph CSV returns at most 12 columns
        chunk = todo[i:i + 12]
        cosd = [max(pd.Timestamp(v) - 900 * DAY, pd.Timestamp("1989-01-01")).strftime("%Y-%m-%d") for v in chunk]
        r = get(ALFRED_CSV, {"id": ",".join([sid] * len(chunk)), "vintage_date": ",".join(chunk),
                             "cosd": ",".join(cosd)})
        d = pd.read_csv(io.StringIO(r.text), na_values=["."])
        d.index = utc(pd.to_datetime(d.pop("observation_date")))
        for v in chunk:
            col = f"{sid}_{v.replace('-', '')}"
            if col not in d.columns:
                raise RuntimeError(f"{sid}: vintage column {col} missing")
            s = pd.to_numeric(d[col], errors="coerce").dropna().sort_index()
            vt = pd.Timestamp(v, tz="UTC")
            lo = vt - 900 * DAY
            for t, val in s.items():
                if t in seen or t < lo:
                    continue
                seen.add(t)
                end = t + pd.offsets.MonthEnd(0) if monthly else t
                k = s.index.get_loc(t)
                yk = t - pd.DateOffset(months=12) if monthly else t - 364 * DAY
                rows.append({"ts": t, "vintage": vt, "value": float(val),
                             "prev_value": float(s.iloc[k - 1]) if k > 0 else np.nan,
                             "yago_value": float(s[yk]) if yk in s.index else np.nan,
                             "genuine": bool((vt - end).days <= max_lag and (v != opening or t == s.index[-1]))})
            done.append(v)
        if (i // 12) % 10 == 9 or i + 12 >= len(todo):
            pd.DataFrame(rows).to_parquet(cpath)
            jpath.write_text(json.dumps(done))
            log(f"{sid}: {min(i + 12, len(todo))}/{len(todo)}")
    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError("no vintage rows")
    return df.sort_values("ts").reset_index(drop=True)


# ---------------------------------------------------------------- writing
def write(name: str, df: pd.DataFrame, keep_old: bool = False, **meta) -> None:
    path = OUT / f"{name}.parquet"
    df = df.copy()
    for c in ("ts", "available_at"):
        df[c] = pd.to_datetime(df[c], utc=True).astype("datetime64[ns, UTC]")
    for c in df.columns.drop(["ts", "available_at"]):
        df[c] = df[c].astype("float64")
    if keep_old and path.exists():             # source serves a rolling window: never lose rows
        old = pd.read_parquet(path)
        df = pd.concat([old[~old["ts"].isin(df["ts"])], df], ignore_index=True)
    df = df.sort_values("ts").drop_duplicates("ts", keep="last").reset_index(drop=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)
    MANIFEST[name] = {"file": path.name, **meta, "first_ts": df["ts"].iloc[0].isoformat(),
                      "last_ts": df["ts"].iloc[-1].isoformat(), "rows": int(len(df)),
                      "fetched_at": NOW.isoformat()}
    log(f"wrote {name}: {len(df)} rows -> {df['ts'].iloc[-1]:%Y-%m-%d}")


def safe(name, fn, *a) -> None:
    try:
        fn(*a)
    except Exception as e:  # noqa: BLE001
        FAILED.append(f"{name}: {e!r}"[:300])
        log(f"FAILED {name}: {e!r}"[:300])


# ---------------------------------------------------------------- market series (current values)
DAILY = {
    "DFF": ("Effective federal funds rate", "percent"),
    "DFEDTARU": ("Fed funds target range, upper limit", "percent"),
    "DFEDTARL": ("Fed funds target range, lower limit", "percent"),
    "SOFR": ("Secured overnight financing rate", "percent"),
    **{f"DGS{m}": (f"Treasury constant maturity yield {m}", "percent")
       for m in ("1MO", "3MO", "6MO", "1", "2", "3", "5", "10", "30")},
    "T10Y2Y": ("10y minus 2y Treasury yield", "percent"),
    "T10Y3M": ("10y minus 3m Treasury yield", "percent"),
    "DFII5": ("5y TIPS real yield", "percent"),
    "DFII10": ("10y TIPS real yield", "percent"),
    "T5YIE": ("5y breakeven inflation", "percent"),
    "T10YIE": ("10y breakeven inflation", "percent"),
    "T5YIFR": ("5y5y forward breakeven inflation", "percent"),
    "RRPONTSYD": ("Overnight reverse repo, Treasury securities sold by the Fed", "USD billions"),
    "VIXCLS": ("CBOE VIX close", "index"),
    "BAMLH0A0HYM2": ("ICE BofA US high yield option-adjusted spread", "percent"),
    "BAMLC0A0CM": ("ICE BofA US corporate option-adjusted spread", "percent"),
    "SP500": ("S&P 500 close", "index"),
    "NASDAQCOM": ("Nasdaq Composite close", "index"),
}
NO_VINTAGE = {"SP500"}
AVAIL: dict[str, pd.Series] = {}
VALUES: dict[str, pd.Series] = {}


def market(sid: str, desc: str, unit: str, rule, rule_text: str, n_vint: int | None,
           revisable: bool = False, note: str = "", max_lag: int = 20, keep_old: bool = False) -> None:
    s = fred_current(sid)
    av = pd.Series(utc([rule(t) for t in s.index]), index=s.index)
    if n_vint and sid not in NO_VINTAGE:
        try:     # push available_at later where ALFRED shows the value appeared later than the rule
            fp = first_prints(sid, False, max_lag, last_n=n_vint)
            fp = fp[fp["genuine"]]
            seen_at = pd.Series(utc(fp["vintage"]) + 23 * H, index=utc(fp["ts"])).reindex(s.index)
            late = seen_at.notna() & (seen_at > av)
            av[late] = seen_at[late]
        except Exception as e:  # noqa: BLE001
            FAILED.append(f"{sid} late-publication check: {e!r}"[:300])
    VALUES[sid], AVAIL[sid] = s, av
    write(sid.lower(), pd.DataFrame({"ts": s.index, "available_at": av.to_numpy(), "value": s.to_numpy()}),
          keep_old=keep_old, description=f"{desc} (FRED {sid})",
          source_url=f"{FRED_CSV}?id={sid}", unit=unit, freq="1d",
          availability_rule=rule_text, revisable=revisable, revision_note=note)


RULE_D = ("next US business day after ts at 23:00 UTC (federal holidays, 24/26 Dec and mourning days skipped); "
          "moved later where an ALFRED vintage (read for the recent window only, then each new one) shows the "
          "value appeared after that")


def run_market() -> None:
    for sid, (desc, unit) in DAILY.items():
        note, keep, rev = "", False, False
        if sid.startswith("BAML"):
            keep, note = True, ("FRED serves only a rolling 3-year window (ICE licence): history starts late 2023; "
                                "earlier rows are kept across re-runs")
        if sid == "SP500":
            keep, note = True, "FRED serves only a rolling 10-year window; earlier rows are kept across re-runs"
        rule, text = av_next_bday, RULE_D
        if sid == "DFF":
            rule, text = av_dff, RULE_D + ("; a non-business day's value counts from the SECOND business day after it "
                                           "(ALFRED shows it arrives with the next business day's value)")
        if sid == "SOFR":
            rule, text = av_sofr, RULE_D + ("; Good Friday is not a SOFR publication day, so the Thursday before it is "
                                            "available the following Monday at 23:00 UTC")
        safe(sid, market, sid, desc, unit, rule, text, 60, rev, note, 20, keep)
    h10 = ("H.10 is a WEEKLY release: available on the Monday after ts's week (next business day if holiday) at "
           "23:00 UTC; later if an ALFRED vintage shows later first appearance")
    for sid, desc, unit in (("DEXUSEU", "US dollars per euro", "USD per EUR"),
                            ("DEXJPUS", "Japanese yen per US dollar", "JPY per USD")):
        safe(sid, market, sid, desc, unit, av_h10, h10, 60, False, "", 40)
    safe("DCOILWTICO", market, "DCOILWTICO", "WTI crude spot, Cushing", "USD per barrel", av_eia,
         "EIA publishes spot prices weekly (Wednesdays): available on the Wednesday of the week AFTER ts's week at "
         "23:00 UTC (holiday: next business day); later if an ALFRED vintage shows later first appearance",
         60, False, "rare EIA corrections", 40)


# ---------------------------------------------------------------- first-print series
# ALFRED vintages dated before this are in USD billions; that vintage, later ones and FRED today are in USD millions.
MILLIONS_FROM = {"WRESBAL": pd.Timestamp("2025-11-13", tz="UTC"), "WTREGEN": pd.Timestamp("2025-11-13", tz="UTC")}


def to_millions(sid: str, g: pd.DataFrame, cur: pd.Series) -> pd.DataFrame:
    """Put every first print of `g` in USD millions, then check the levels against today's FRED values.

    Raises (so the last good file is kept and the run reports a problem) if the source changes units again.
    The limits: within 3% from 2009 on; earlier only within a factor of 3, because WRESBAL's small pre-2009
    balances were really revised by that much. A unit change is a factor of 1000.
    """
    g = g.copy()
    g.loc[utc(g["vintage"]) < MILLIONS_FROM[sid], ["value", "prev_value", "yago_value"]] *= 1000.0
    ts = utc(g["ts"])
    ratio = g["value"].to_numpy() / cur.reindex(ts).to_numpy()
    close = (np.abs(ratio - 1.0) <= 0.03) | (ts < pd.Timestamp("2009-01-01", tz="UTC"))
    ok = close & (ratio > 1 / 3) & (ratio < 3)          # a missing current value (NaN) fails too
    if not ok.all():
        bad = [f"{t:%Y-%m-%d} x{r:.4g}" for t, r in zip(ts[~ok], ratio[~ok])]
        raise RuntimeError(f"{sid}: {len(bad)} first prints do not match today's FRED level (unit change?): {bad[:5]}")
    return g


def release_series(sid: str, desc: str, unit: str, freq: str, monthly: bool, max_lag: int, avail, rule_text: str,
                   history: bool = False, note: str = "") -> None:
    fp = first_prints(sid, monthly, max_lag)
    g = fp[fp["genuine"]].copy()
    cur = fred_current(sid) if history else None
    if sid in MILLIONS_FROM:
        g = to_millions(sid, g, cur)
        note = (f"{note} Vintages before {MILLIONS_FROM[sid]:%Y-%m-%d} were published in USD billions: their value, "
                "prev_value and yago_value are multiplied by 1000 here.")
    ts, vt = utc(g["ts"]), utc(g["vintage"])
    g["available_at"] = utc([avail(t, v) for t, v in zip(ts, vt)])
    cols = ["ts", "available_at", "value", "prev_value", "yago_value"]
    out = g[cols]
    revisable, rnote = False, note
    if history:        # before the first vintage: today's values with the rule-based time, flagged
        old = cur[cur.index < ts.min()]
        out = out.assign(is_first_print=1.0)
        if len(old):
            prev = cur.shift(1).reindex(old.index)
            yago = cur.reindex(old.index - 364 * DAY)
            hist = pd.DataFrame({"ts": old.index, "available_at": utc([avail(t, None) for t in old.index]),
                                 "value": old.to_numpy(), "prev_value": prev.to_numpy(),
                                 "yago_value": yago.to_numpy(), "is_first_print": 0.0})
            out = pd.concat([hist, out], ignore_index=True)
        revisable = True
        rnote = (f"rows with is_first_print=1 are ALFRED first prints (from {ts.min():%Y-%m-%d}); rows with 0 are "
                 f"TODAY's (revised) values for earlier periods. {note}")
    gap = fp[(~fp["genuine"]) & (utc(fp["ts"]) > ts.min())]
    if len(gap):
        rnote += f" {len(gap)} periods with no timely first print are left out."
    write(sid.lower(), out, description=f"{desc} (FRED/ALFRED {sid}); value = first print; prev_value / yago_value = "
          "previous period / same period a year earlier AS KNOWN in that same vintage",
          source_url=f"{ALFRED_CSV}?id={sid}&vintage_date=...", unit=unit, freq=freq,
          availability_rule=rule_text, revisable=revisable, revision_note=rnote.strip())


def after_vintage(rule, hour_of_vintage):
    """Later of the publication-schedule rule and (first vintage date + offset)."""
    def f(t, v):
        base = rule(t)
        return base if v is None else max(base, v + hour_of_vintage)
    return f


def monthly_avail(t, v):
    return v + DAY


def run_releases() -> None:
    monthly_rule = ("true release date (first ALFRED vintage holding the month) + 1 day at 00:00 UTC; "
                    "ts = first day of the reference month")
    for sid, desc, unit, note in (
            ("CPIAUCSL", "CPI, all items, SA", "index 1982-84=100", "Seasonal factors are revised every year."),
            ("CPILFESL", "Core CPI, SA", "index 1982-84=100", "Seasonal factors are revised every year."),
            ("PCEPILFE", "Core PCE price index, SA", "index (base year changes between vintages)",
             "The index is rebased from time to time: take growth rates from value/prev_value/yago_value of ONE row."),
            ("UNRATE", "Unemployment rate, SA", "percent", ""),
            ("PAYEMS", "Nonfarm payrolls, SA", "thousands of persons",
             "Heavily revised later (monthly and benchmark): use value - prev_value of one row for the monthly change."),
            ("M2SL", "M2 money stock, SA", "USD billions",
             "Revised often (seasonal factors, definition changes 2021).")):
        safe(sid, release_series, sid, desc, unit, "1mo", True, 120, monthly_avail, monthly_rule, False, note)
    safe("WM2NS", release_series, "WM2NS", "M2, weekly, NSA", "USD billions", "1w", False, 90, monthly_avail,
         "first ALFRED vintage holding the week + 1 day at 00:00 UTC (H.6 has been a monthly release since 2021); "
         "ts = the Monday the week ends on")
    h41 = after_vintage(av_h41, DAY)
    small = "H.4.1 revisions are very small."
    for sid, desc, note in (
            ("WALCL", "Fed total assets, Wednesday level", small),
            ("WTREGEN", "Treasury General Account, week average", small),
            ("WRESBAL", "Reserve balances at Federal Reserve Banks, week average",
             "From 2009 on, first prints are within about 1% of today's values; for 2004-2008 (balances near USD 10 "
             "billion) later revisions reach USD 4 billion, more than the level itself in one week.")):
        safe(sid, release_series, sid, desc, "USD millions", "1w", False, 30, h41,
             "H.4.1, released Thursday 16:30 New York: Friday 00:00 UTC after the Wednesday ts (a day later on "
             "holidays), or first ALFRED vintage date + 1 day if later", True, note)
    safe("ICSA", release_series, "ICSA", "Initial jobless claims, SA", "persons", "1w", False, 75,
         after_vintage(av_icsa, 14 * H),
         "Thursday after the week-ending Saturday ts at 14:00 UTC (released 08:30 New York), or 14:00 UTC of the "
         "first ALFRED vintage date if later", False, "Revised a week later and with new seasonal factors yearly.")
    safe("NFCI", release_series, "NFCI", "Chicago Fed National Financial Conditions Index", "z-score", "1w", False, 30,
         after_vintage(av_nfci, DAY),
         "released Wednesday for the week ending the prior Friday: Thursday 00:00 UTC (holiday: a day later), or "
         "first vintage date + 1 day if later", False,
         "The whole history is re-estimated every week; only first prints are stored, so it starts in 2011.")
    safe("STLFSI4", release_series, "STLFSI4", "St. Louis Fed Financial Stress Index v4", "z-score", "1w", False, 30,
         after_vintage(av_stlfsi, DAY),
         "released Thursday for the week ending the prior Friday: Friday 00:00 UTC, or first vintage date + 1 day if "
         "later", False, "Re-estimated every week; version 4 only exists from late 2022, so the series starts there.")
    safe("DTWEXBGS", dollar_index)


def dollar_index() -> None:
    sid = "DTWEXBGS"
    fp = first_prints(sid, False, 40)
    g = fp[fp["genuine"]]
    first = pd.Series(g["value"].to_numpy(), index=utc(g["ts"]))
    seen_at = pd.Series(utc(g["vintage"]) + 23 * H, index=utc(g["ts"]))
    cur = fred_current(sid)
    s = cur.copy()
    s.update(first)
    s = s.combine_first(first).sort_index()
    av = pd.Series(utc([av_h10(t) for t in s.index]), index=s.index)
    later = seen_at.reindex(s.index)
    m = later.notna() & (later > av)
    av[m] = later[m]
    write(sid.lower(), pd.DataFrame({"ts": s.index, "available_at": av.to_numpy(), "value": s.to_numpy(),
                                     "is_first_print": s.index.isin(first.index).astype(float)}),
          description="Nominal broad US dollar index (FRED DTWEXBGS)", source_url=f"{FRED_CSV}?id={sid}",
          unit="index Jan 2006=100", freq="1d",
          availability_rule="H.10 weekly release: Monday after ts's week at 23:00 UTC (holiday: next business day); "
          "later if the first ALFRED vintage is later", revisable=True,
          revision_note=f"trade weights are revised yearly (typically well under 1% of the level). is_first_print=1 "
          f"rows are first prints (from {first.index.min():%Y-%m-%d}, when the series began publishing vintages); "
          "0 = today's revised value for earlier days.")


# ---------------------------------------------------------------- policy path
def policy_proxy() -> None:
    need = ["DGS3MO", "DGS6MO", "DGS1", "DGS2", "DFF"]
    v = pd.concat({k: VALUES[k] for k in need}, axis=1)
    a = pd.concat({k: AVAIL[k] for k in need}, axis=1)
    keep = v[["DGS3MO", "DGS6MO", "DGS1", "DFF"]].notna().all(axis=1)
    v, a = v[keep], a[keep]
    out = pd.DataFrame({
        "ts": v.index,
        "available_at": a.max(axis=1).to_numpy(),
        "fwd3m_minus_ff": (2 * v["DGS6MO"] - v["DGS3MO"] - v["DFF"]).to_numpy(),
        "y1_minus_ff": (v["DGS1"] - v["DFF"]).to_numpy(),
        "y2_minus_ff": (v["DGS2"] - v["DFF"]).to_numpy(),
    })
    write("policy_path_proxy", out,
          description="Policy path implied by Treasury yields. fwd3m_minus_ff = (2*DGS6MO - DGS3MO) - DFF; "
          "y1_minus_ff = DGS1 - DFF; y2_minus_ff = DGS2 - DFF. A proxy: includes term premium and the bill/funds basis.",
          source_url=f"{FRED_CSV}?id=DGS3MO,DGS6MO,DGS1,DGS2,DFF", unit="percentage points", freq="1d",
          availability_rule="latest available_at of the inputs", revisable=False, revision_note="")


def zq_front() -> None:
    r = get(YAHOO, {"period1": 0, "period2": int(NOW.timestamp()) + 86400, "interval": "1d"})
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    d = pd.DataFrame({"t": pd.to_datetime(res["timestamp"], unit="s", utc=True), "value": q["close"],
                      "volume": q["volume"]}).dropna(subset=["value"])
    d["ts"] = utc(d["t"].dt.tz_convert(NY).dt.tz_localize(None).dt.normalize())
    d = d[d["ts"] + 23 * H < NOW]                       # no running bar
    d = d.drop_duplicates("ts", keep="last")
    d["available_at"] = utc([av_next_bday(t) for t in d["ts"]])
    d["implied_rate"] = 100.0 - d["value"]
    write("zq_front", d[["ts", "available_at", "value", "implied_rate", "volume"]], keep_old=True,
          description="30-day fed funds futures, CBOT front-month continuous (Yahoo ZQ=F). value = price; "
          "implied_rate = 100 - price = average funds rate of the front contract month (NOT a fixed horizon)",
          source_url=YAHOO, unit="price / percent", freq="1d",
          availability_rule="next US business day after the trade date at 23:00 UTC", revisable=False,
          revision_note="unofficial source; rolls to the next month without adjustment")


def mpt() -> None:
    import openpyxl
    raw = CACHE / "mpt_histdata.xlsx"
    r = get(MPT_URL, timeout=180)
    raw.write_bytes(r.content)
    wb = openpyxl.load_workbook(raw, read_only=True)
    ws = wb["DATA"]
    ws.reset_dimensions()
    it = ws.iter_rows(values_only=True)
    head = list(next(it))
    d = pd.DataFrame(list(it), columns=head)
    fields = {"Rate: mean": "mean_bp", "Rate: mode": "mode_bp", "Rate: 25th percentile": "p25_bp",
              "Rate: 75th percentile": "p75_bp", "Prob: cut": "prob_cut_pct", "Prob: hike": "prob_hike_pct"}
    d = d[d["field"].isin(fields)].copy()
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    d["date"] = utc(pd.to_datetime(d["date"]))
    d["reference_start"] = utc(pd.to_datetime(d["reference_start"]))
    d = d[d["reference_start"] > d["date"]]
    d["q"] = d.groupby("date")["reference_start"].rank(method="dense").astype(int)
    d = d[d["q"] <= 8]
    w = d.pivot_table(index="date", columns=["q", "field"], values="value", aggfunc="first")
    w.columns = [f"q{q}_{fields[f]}" for q, f in w.columns]
    start = d[d["q"] == 1].groupby("date")["reference_start"].first()
    tr = d.groupby("date")["target_range"].first().str.extract(r"(\d+)bps\s*-\s*(\d+)bps").astype(float)
    w.insert(0, "target_mid_bp", tr.mean(axis=1))
    w.insert(1, "q1_days_to_start", (start - start.index).dt.days.astype(float))
    w = w.sort_index()
    out = w.reset_index().rename(columns={"date": "ts"})
    out.insert(1, "available_at", utc([av_next_bday(t) for t in out["ts"]]))
    write("mpt_sofr", out, keep_old=True,
          description="Atlanta Fed Market Probability Tracker: distribution of 3-month average SOFR implied by CME "
          "SOFR options. q1..q8 = the eight next quarterly reference windows whose start is after ts (q1 starts in "
          "q1_days_to_start days, each later one about 91 days further). Rates in basis points, probabilities in "
          "percent; cut/hike = below/above the target range of that day",
          source_url=MPT_URL, unit="bp / percent", freq="1d",
          availability_rule="next US business day after the observation date at 23:00 UTC (the tracker updates daily "
          "with the previous day's data)", revisable=True,
          revision_note="current file, no vintages: the Atlanta Fed may recompute history (model-based); early "
          "2023 rows may have been back-filled at the tracker's launch")


# ---------------------------------------------------------------- events
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                      "nov", "dec"), 1)}


def end_day(year: int, month_text: str, days_text: str) -> pd.Timestamp:
    """Last day of a meeting written like ('April/May', '30-1')."""
    months = [MONTHS[p.strip()[:3].lower()] for p in month_text.split("/")]
    nums = [int(x) for x in re.findall(r"\d+", days_text)]
    return pd.Timestamp(year, months[-1], nums[-1])


def fomc_scheduled() -> list[pd.Timestamp]:
    days = []
    html = get(FED + "fomccalendars.htm").text
    heads = list(re.finditer(r"(\d{4}) FOMC Meetings", html))
    for i, h in enumerate(heads):
        year = int(h.group(1))
        block = html[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(html)]
        pairs = re.findall(r'fomc-meeting__month[^>]*>\s*(?:<strong>)?([^<]+)<.*?'
                           r'fomc-meeting__date[^>]*>\s*([^<]+)<', block, re.S)
        for month, dd in pairs:
            if re.search(r"notation|unscheduled|cancel", dd, re.I):
                continue
            days.append(end_day(year, month, dd))
    first_cal = min(d.year for d in days)
    for year in range(2015, first_cal):
        text = re.sub(r"<[^>]+>", "|", get(f"{FED}fomchistorical{year}.htm").text)
        for month, dd in re.findall(r"\|\s*([A-Z][a-z]+(?:/[A-Z][a-z]+)?)\s+(\d{1,2}(?:-\d{1,2})?)\s+Meeting\s*-\s*"
                                    + str(year), text):
            days.append(end_day(year, month, dd))
    return sorted(set(days))


UNSCHEDULED = {"2020-03-03": "10:00", "2020-03-15": "17:00"}   # the two inter-meeting rate cuts since 2015


def fomc_events() -> None:
    sched = fomc_scheduled()
    per_year = pd.Series([d.year for d in sched]).value_counts().sort_index()
    bad = {int(y): int(n) for y, n in per_year.items() if n != (7 if y == 2020 else 8)}
    if bad:
        FAILED.append(f"fomc_events: unexpected meeting count per year {bad}")
    events = [(d, "14:00", 1.0) for d in sched] + [(pd.Timestamp(d), t, 0.0) for d, t in UNSCHEDULED.items()]
    up = VALUES["DFEDTARU"]
    rows = []
    for day, hhmm, scheduled in sorted(events):
        ts = pd.Timestamp(f"{day:%Y-%m-%d} {hhmm}", tz=NY).tz_convert("UTC")
        d0 = pd.Timestamp(day, tz="UTC")
        before = after = np.nan
        if ts < NOW:
            before = up.asof(d0 - DAY)      # FRED dates the 2015-12 and 2016-12 hikes ON the decision day
            nxt = up[up.index > d0]
            after = nxt.iloc[0] if len(nxt) else np.nan
        rows.append({"ts": ts, "available_at": ts + pd.Timedelta(minutes=1), "upper_before": before,
                     "upper_after": after, "change_bp": round((after - before) * 100, 1), "scheduled": scheduled})
    out = pd.DataFrame(rows)
    changes = up.diff()
    changes = changes[(changes != 0) & changes.notna() & (changes.index >= "2015-01-01")]
    ev_days = out.loc[out["change_bp"].fillna(0) != 0, "ts"].dt.tz_convert(NY)
    matched = {pd.Timestamp(f"{t:%Y-%m-%d}", tz="UTC") + k * DAY for t in ev_days for k in (0, 1)}
    missing = [f"{t:%Y-%m-%d}" for t in changes.index if t not in matched]
    if missing:
        FAILED.append(f"fomc_events: target-range changes with no event: {missing}")
    write("fomc_events", out,
          description="FOMC rate decisions from 2015 to the last published calendar year. scheduled=1: statement of a "
          "scheduled meeting (14:00 New York); scheduled=0: the two inter-meeting cuts of March 2020. upper_before / "
          "upper_after = target-range upper limit (DFEDTARU); empty for meetings still ahead",
          source_url=FED + "fomccalendars.htm", unit="percent / bp", freq="event",
          availability_rule="ts + 1 minute for the outcome columns. The DATES of scheduled meetings are published "
          "about a year or more ahead, so a strategy may use ts itself in advance (future dates are tentative); "
          "the March 2020 rows were NOT known in advance", revisable=False,
          revision_note="future dates may be moved by the Fed; re-run to refresh")


def releases_calendar(name: str, sid: str, what: str, rid: int) -> None:
    fp = first_prints(sid, True, 120)
    g = fp[fp["genuine"] & (utc(fp["vintage"]) >= pd.Timestamp("2015-01-01", tz="UTC"))]
    g = g.groupby("vintage", as_index=False)["ts"].max()
    days = utc(g["vintage"])
    text = get("https://alfred.stlouisfed.org/release/downloaddates", {"rid": rid, "ff": "txt"}).text
    official = set(re.findall(r"^(\d{4}-\d{2}-\d{2})", text, re.M))
    off = [f"{d:%Y-%m-%d}" for d in days if f"{d:%Y-%m-%d}" not in official]
    if off:
        FAILED.append(f"{name}: dates not in ALFRED's release-date list: {off}")
    ts = utc([pd.Timestamp(f"{d:%Y-%m-%d} 08:30", tz=NY).tz_convert("UTC") for d in days])
    ref = utc(g["ts"])
    write(name, pd.DataFrame({"ts": ts, "available_at": ts + pd.Timedelta(minutes=1), "is_release": 1.0,
                              "ref_yyyymm": (ref.year * 100 + ref.month).astype(float)}),
          description=f"{what} release moments (08:30 New York), {sid} first-vintage dates checked against ALFRED's "
          f"release-date list (rid={rid}). ref_yyyymm = latest reference month published. Past releases only",
          source_url=f"https://alfred.stlouisfed.org/release/downloaddates?rid={rid}&ff=txt", unit="flag",
          freq="event",
          availability_rule="ts + 1 minute. BLS publishes the schedule months ahead, so the dates were known in "
          "advance EXCEPT releases moved by government shutdowns (notably autumn 2025)", revisable=False,
          revision_note="BLS schedule pages refuse scripted access, so no future release dates are included")


def main() -> int:
    log("=== run start")
    run_market()
    safe("policy_path_proxy", policy_proxy)
    safe("fomc_events", fomc_events)
    safe("zq_front", zq_front)
    safe("mpt_sofr", mpt)
    run_releases()
    safe("cpi_releases", releases_calendar, "cpi_releases", "CPIAUCSL", "Consumer Price Index", 10)
    safe("nfp_releases", releases_calendar, "nfp_releases", "PAYEMS", "Employment Situation", 50)
    mpath = OUT / "MANIFEST.json"
    old = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}
    old.update(MANIFEST)                       # a series that failed today keeps its last good file and entry
    mpath.write_text(json.dumps(old, indent=1), encoding="utf-8")
    log(f"=== done: {len(MANIFEST)} series written, {len(FAILED)} problem(s)")
    for f in FAILED:
        log("PROBLEM " + f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
