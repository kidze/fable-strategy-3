"""Funding settlements the public archive does not hold, taken from the exchange's public funding history.

The wide store (data/panels_wide) is built from the archive's monthly funding files. The file of the running
month (December 2026) is published only after the month ends, and a few older spans have no file at all, so
the store reads those times as "no funding". This script fills them from GET /fapi/v1/fundingRate:

    python scripts/wide_funding_fill.py --fetch      # network: one small request per coin, slow on purpose, resumable
    python scripts/wide_funding_fill.py --check      # compare with the store where both have data, change nothing
    python scripts/wide_funding_fill.py --apply      # write the missing settlements into the store (before READY only)

Rules: stop at the first sign of a ban (HTTP 403, 418, 429); never more than one request every two seconds;
nothing is written unless, in a stretch that BOTH sources cover, every settlement time and rate is the same.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "panels_wide"
RAW = ROOT / "data" / "wide_raw" / "funding_api"
URL = "https://fapi.binance.com/fapi/v1/fundingRate"
BAR = 300_000_000_000                                    # five minutes in nanoseconds

OVERLAP_FROM = "2026-11-21"                              # ten days the archive also has: the check
FILL_FROM = "2026-12-01"                                 # the month the archive lacks
# spans the audit found without an archive file: (first day without a file, first day with files again,
# end of the extra stretch fetched only to compare with the archive)
OLD_GAPS = {
    "ICPUSDT": ("2021-05-01", "2022-09-01", "2022-11-01"),
    "TLMUSDT": ("2021-07-01", "2023-03-01", "2023-05-01"),
    "QTUMUSDT": ("2020-02-01", "2020-03-01", "2020-05-01"),
}


def ms(day: str) -> int:
    return int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def get(symbol: str, start: int, end: int) -> list[dict]:
    q = urllib.parse.urlencode({"symbol": symbol, "startTime": start, "endTime": end, "limit": 1000})
    req = urllib.request.Request(f"{URL}?{q}", headers={"User-Agent": "research-client/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (403, 418, 429):
            sys.exit(f"STOP: HTTP {e.code} for {symbol}: the exchange is refusing this address; nothing more is sent")
        if e.code == 400:
            return []                                    # symbol unknown to the exchange now (delisted)
        raise


def span(symbol: str, start: int, end: int, pause: float) -> list[dict]:
    out, t = [], start
    while t < end:
        rows = get(symbol, t, end)
        time.sleep(pause)
        if not rows:
            break
        out += rows
        if len(rows) < 1000:
            break
        t = int(rows[-1]["fundingTime"]) + 1
    return out


def meta() -> dict:
    return json.loads((STORE / "meta.json").read_text(encoding="utf-8"))


def december_symbols(m: dict) -> dict:
    """lab name -> exchange symbol for every NEW coin of the store whose data reaches December 2026."""
    return {name: d["symbol"] for name, d in m["new_coins"].items() if str(d.get("last_bar", ""))[:7] >= "2026-12"}


def fetch(pause: float) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    m = meta()
    syms = december_symbols(m)
    if not syms:
        sys.exit("no coin list found in meta.json")
    now = int(time.time() * 1000)
    todo = [(s, ms(OVERLAP_FROM), now, f"{s}.json") for s in sorted(set(syms.values()))]
    todo += [(s, ms(a), ms(c), f"{s}.old.json") for s, (a, b, c) in OLD_GAPS.items()]
    done = 0
    for sym, a, b, fname in todo:
        p = RAW / fname
        if p.exists():
            continue
        rows = span(sym, a, b, pause)
        tmp = p.with_suffix(".part")
        tmp.write_text(json.dumps({"symbol": sym, "from": a, "to": b, "fetched_ms": int(time.time() * 1000), "rows": rows}), encoding="utf-8")
        tmp.replace(p)
        done += 1
        if done % 25 == 0:
            print(f"{done} fetched, last {sym}: {len(rows)} settlements", flush=True)
    print(f"fetch complete: {done} new files, {len(list(RAW.glob('*.json')))} in {RAW}", flush=True)


def settlements(p: Path) -> tuple[np.ndarray, np.ndarray]:
    rows = json.loads(p.read_text(encoding="utf-8"))["rows"]
    t = np.array([int(round(int(r["fundingTime"]) / 60000.0)) * 60_000_000_000 for r in rows], dtype=np.int64)   # to the minute, in ns
    rate = np.array([float(r["fundingRate"]) for r in rows], dtype=float)
    order = np.argsort(t, kind="stable")
    return t[order], rate[order]


def jobs(m: dict) -> list[tuple]:
    """(lab name, file, check from, check to, gap from, gap to or None) in milliseconds."""
    out = [(name, RAW / f"{sym}.json", ms(OVERLAP_FROM), ms(FILL_FROM), ms(FILL_FROM), None, "december")
           for name, sym in sorted(december_symbols(m).items())]
    by_symbol = {d["symbol"]: name for name, d in m["new_coins"].items()}
    for sym, (a, b, c) in OLD_GAPS.items():
        if sym in by_symbol:
            out.append((by_symbol[sym], RAW / f"{sym}.old.json", ms(b), ms(c), ms(a), ms(b), "old"))
    return out


def work(apply: bool) -> None:
    m = meta()
    coins = list(m["coins"])
    ts = np.load(STORE / "ts.npy")
    mode = "r+" if apply else "r"
    funding = np.load(STORE / "funding.npy", mmap_mode=mode)
    fundset = np.load(STORE / "fundset.npy", mmap_mode=mode)
    valid = np.load(STORE / "valid.npy", mmap_mode="r")
    volume = np.load(STORE / "volume.npy", mmap_mode="r")
    at = lambda x: int(np.searchsorted(ts, int(x) * 1_000_000))
    rep = {"december": {"coins": 0, "written": 0}, "old": {"coins": 0, "written": 0, "per_coin": {}},
           "skipped_in_halts": 0, "checked_settlements": 0, "unchecked_coins": [], "max_rate_diff": 0.0, "already_in_store": 0, "no_file": [], "bad": []}
    plan = []
    for name, p, c0, c1, g0, g1, kind in jobs(m):
        if not p.exists():
            rep["no_file"].append(name)
            continue
        j = coins.index(name)
        t, rate = settlements(p)
        if t.size and (t % BAR != 0).any():
            rep["bad"].append(f"{name}: {int((t % BAR != 0).sum())} settlements off the five-minute grid")
            continue
        idx = np.searchsorted(ts, t)
        ok = (idx < len(ts)) & (ts[np.minimum(idx, len(ts) - 1)] == t)
        idx, rate = idx[ok], rate[ok]
        live = np.flatnonzero(np.asarray(valid[:, j]) > 0)
        if not live.size:
            continue
        keep = (idx >= int(live[0])) & (idx <= int(live[-1]))          # only inside the coin's life
        idx, rate = idx[keep], rate[keep]
        if np.unique(idx).size != idx.size:
            rep["bad"].append(f"{name}: two settlements on one bar")
            continue

        def same(lo: int, hi: int, need_all: bool) -> str | None:
            """Compare store and API on bars lo..hi. need_all: every time must be in both (a stretch both cover)."""
            s_set = np.flatnonzero(np.asarray(fundset[lo:hi, j]) > 0) + lo
            a_set = idx[(idx >= lo) & (idx < hi)]
            both = np.intersect1d(s_set, a_set)
            if both.size:
                d = float(np.max(np.abs(np.asarray(funding[both, j]) - rate[np.searchsorted(idx, both)])))
                rep["max_rate_diff"] = max(rep["max_rate_diff"], d)
                if d > 1e-9:
                    return f"rate differs from the archive by {d:.2e}"
            rep["checked_settlements"] += int(both.size)
            if need_all and (np.setdiff1d(s_set, a_set).size or np.setdiff1d(a_set, s_set).size):
                return f"settlement times differ (store only {np.setdiff1d(s_set, a_set).size}, api only {np.setdiff1d(a_set, s_set).size})"
            if not need_all and np.setdiff1d(s_set, a_set).size:
                return f"the store holds {np.setdiff1d(s_set, a_set).size} settlements in the gap that the API does not"
            return None if (both.size or not need_all) else "nothing to compare"

        i_c0, i_c1, i_g0 = at(c0), at(c1), at(g0)
        i_g1 = len(ts) if g1 is None else at(g1)
        why = same(i_c0, i_c1, True)
        if why == "nothing to compare":
            rep["unchecked_coins"].append(name)                        # e.g. a coin listed inside the gap itself
        elif why:
            rep["bad"].append(f"{name} ({kind}): {why}")
            continue
        why = same(i_g0, i_g1, False)
        if why:
            rep["bad"].append(f"{name} ({kind}, in the gap): {why}")
            continue
        have = np.flatnonzero(np.asarray(fundset[i_g0:i_g1, j]) > 0) + i_g0
        g = (idx >= i_g0) & (idx < i_g1)
        new = ~np.isin(idx[g], have)
        rep["already_in_store"] += int((~new).sum())
        # the exchange keeps writing its default rate every 8 hours while a contract is halted (nobody holds
        # anything then): a settlement counts only if the coin traded at all in the 24 hours before it
        traded = np.cumsum(np.asarray(volume[:, j], dtype=float))
        day = traded[idx[g]] - traded[np.maximum(idx[g] - 288, 0)]
        rep["skipped_in_halts"] += int((new & (day <= 0)).sum())
        new &= day > 0
        if not new.any():
            continue
        rep[kind]["coins"] += 1
        rep[kind]["written"] += int(new.sum())
        if kind == "old":
            first, last = idx[g][new][0], idx[g][new][-1]
            rep["old"]["per_coin"][name] = {"settlements": int(new.sum()), "first": str(np.datetime64(int(ts[first]), "ns"))[:16],
                                            "last": str(np.datetime64(int(ts[last]), "ns"))[:16]}
        plan.append((j, idx[g][new], rate[g][new]))
    rep["bad"] = rep["bad"][:40]
    print(json.dumps(rep, indent=1))
    if not apply:
        return
    if rep["bad"]:
        sys.exit("nothing written: the two sources disagree for the coins listed above")
    if (STORE / "READY").exists():
        sys.exit("nothing written: the store is marked READY (it must not change after that)")
    for j, idx, rate in plan:
        funding[idx, j] = rate
        fundset[idx, j] = 1.0
    funding.flush()
    fundset.flush()
    m["funding_from_api"] = {"what": f"settlements from {FILL_FROM} on (the archive's monthly file does not exist yet) and the older spans "
                                     "without an archive file for which the exchange still serves a history",
                             "source": URL, "applied_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                             "december": rep["december"], "old": rep["old"], "skipped_in_halts": rep["skipped_in_halts"],
                             "checked_settlements": rep["checked_settlements"],
                             "max_rate_diff": rep["max_rate_diff"], "unchecked_coins": rep["unchecked_coins"]}
    # the builder's list of spans with unknown funding: a span that holds settlements now is no longer unknown
    unknown, filled = dict(m.get("funding_unknown") or {}), {}
    for name, spans in list(unknown.items()):
        j, keep = coins.index(name), []
        for s in spans:
            n = int((np.asarray(fundset[s["i0"]:s["i1"] + 1, j]) > 0).sum())
            if n:
                filled.setdefault(name, []).append({"from": s.get("from"), "to": s.get("to"), "settlements_now": n})
            else:
                keep.append(s)
        if keep:
            unknown[name] = keep
        else:
            unknown.pop(name)
    m["funding_unknown"] = unknown
    m["funding_from_api"]["spans_no_longer_unknown"] = {"coins": len(filled), "old_spans": {k: v for k, v in filled.items() if k in rep["old"]["per_coin"]}}
    (STORE / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(f"written: december {rep['december']}, old {rep['old']['coins']} coins {rep['old']['written']} settlements; "
          f"still unknown: {', '.join(sorted(unknown)) or 'none'}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--pause", type=float, default=2.0)
    a = ap.parse_args()
    if a.fetch:
        fetch(max(a.pause, 2.0))
    if a.check or a.apply:
        work(apply=a.apply)


if __name__ == "__main__":
    main()
