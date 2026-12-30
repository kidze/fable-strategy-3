"""The sealed year (PROTOCOL section 8): every frozen book is run ONCE on H..T at its frozen size.

    python -m lab.sealed --preflight [--books <folder>]     # checks only, opens nothing: file hashes, lab code
                                                            # hash, each book rebuilt on the research years
                                                            # equals what was frozen, outside series reach T
    python -m lab.sealed --rehearse [--books <folder>]      # the same code on the LAST RESEARCH YEAR (plumbing
                                                            # test only: opens nothing, proves nothing)
    $env:FS3_UNSEAL = "1";  python -m lab.sealed            # THE run (in its own fresh shell); refuses twice
    $env:FS3_UNSEAL = "1";  python -m lab.sealed --resume   # after a crash: only the books of that same run
                                                            # that have no finished result

Needs books/*.json written by lab.freeze and a clean git state for books/, strategies/ and lab/ (the freeze
commit). Writes results/sealed/<book>.json and results/sealed/DONE.json. Marks, fixed before the run:
  CONFIRMED      growth above zero, worst drop (harsh in-bar mark) inside -35%, growth / drop at least 0.5
  FAILED         drop beyond -35% or a loss beyond -15%
  NOT CONFIRMED  anything between
  NOT VALID      the book's research-year decisions changed when the sealed data were added (a look-ahead)
Growth is taken after the loan charge on spot held above the account's own money (PROTOCOL Additions).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import config as cfg
from .book import build, describe, lab_sha, load_spec, weights_sha
from .checks import _compare
from .data import Ctx
from .engine import simulate
from .marks import _key
from .score import DEV_START

OUT = cfg.RESULTS / "sealed"


def verdict(growth: float, drop_inbar: float) -> str:
    if drop_inbar < -0.35 or growth < -0.15:
        return "FAILED"
    if growth > 0 and (growth / abs(drop_inbar) if drop_inbar < 0 else np.inf) >= 0.5:
        return "CONFIRMED"
    return "NOT CONFIRMED"


def _git_clean() -> tuple[bool, str]:
    """Clean only if git itself answered: both calls return 0 and HEAD is a full hash."""
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--", "books", "strategies", "lab"], cwd=cfg.ROOT,
                           capture_output=True, text=True, timeout=30)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cfg.ROOT, capture_output=True, text=True, timeout=30)
    except Exception as e:
        return False, f"git not available: {e}"
    h = head.stdout.strip()
    ok = r.returncode == 0 and head.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", h) is not None
    return bool(ok and r.stdout.strip() == ""), h


def _file_sha(p) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def past_check(Wf: pd.DataFrame, Wd: pd.DataFrame, cut, tol: float = 1e-9) -> tuple[list[str], dict]:
    """The decisions up to `cut` with (Wf) and without (Wd) the later data: rows and values, looked at both
    ways. A column that exists in one run only is allowed if it holds nothing up to `cut` (a coin that first
    becomes tradable later)."""
    a, b = Wf.loc[Wf.index <= cut], Wd.loc[Wd.index <= cut]
    problems = []
    if not len(b):
        problems.append("the book made no decision on the research years")
    for side, x, y in (("the long run", a, b), ("the research run", b, a)):
        for c in [c for c in x.columns if c not in y.columns]:
            v = np.nan_to_num(np.abs(x[c].to_numpy(float)), nan=0.0)
            if v.size and float(v.max()) > tol:
                problems.append(f"column {c} exists only in {side} and holds a target before the seal")
    common = [c for c in a.columns if c in b.columns]
    more, info = _compare(a[common], b[common], cut, tol)
    return problems + more, info


def _start_of(spec: dict) -> pd.Timestamp:
    start = pd.Timestamp(spec.get("start") or DEV_START)
    return start.tz_localize("UTC") if start.tzinfo is None else start


def run_book(path, rehearse: bool = False, Wf: pd.DataFrame | None = None) -> dict:
    spec, parts = load_spec(path)                      # raises if a strategy file changed after the freeze
    if rehearse:                                       # the research data only: "the past" ends one year before the seal
        full = Ctx("dev")
        H = full.end - pd.Timedelta(days=365)
        dev = Ctx("dev", cut=H)
        T = full.end
    else:
        dev, full = Ctx("dev"), Ctx("full")
        H, T = full.H, full.T
    scale = float(spec["scale"])
    Wd = build(parts, dev)
    if Wf is None:
        Wf = build(parts, full)
    # the past must not change when the sealed year is added (the look-ahead property, on the real thing)
    problems, info = past_check(Wf, Wd, dev.end)
    same = not problems

    year = simulate(Wf, full, start=H, scale=scale)
    st = year.stats
    before_loan = float(year.equity.iloc[-1] / cfg.START_EQUITY - 1.0)
    drop_inbar = float(st.get("mdd_intrabar") or st["mdd"])
    from .freeze import borrow_drag
    loan = borrow_drag(Wf, scale, start=H, end=T)
    years = (T - H) / pd.Timedelta(days=365.25)
    growth = before_loan - loan["drag_per_year"] * years          # the loan on spot above 1.0 of the account
    if rehearse:
        mark = "rehearsal: no verdict"
    else:
        mark = verdict(growth, drop_inbar) if same else "NOT VALID"
    out = {"book": spec["name"], "scale": scale, "window": [str(H), str(T)], "rehearsal": rehearse,
           "past_unchanged_by_new_data": same, "past_check": {**info, "problems": problems[:5]},
           "growth": growth, "growth_before_spot_loan": before_loan, "spot_loan": loan,
           "drop": float(st["mdd"]), "drop_inbar": drop_inbar,
           "growth_over_drop": (growth / abs(drop_inbar)) if drop_inbar < 0 else None,
           "verdict": mark, "stats": _key(st),
           "double_cost": _key(simulate(Wf, full, start=H, scale=scale, cost_mult=2.0).stats),
           "late_15min": _key(simulate(Wf, full, start=H, scale=scale, delay=cfg.DELAY_BARS + 3).stats),
           "late_1h": _key(simulate(Wf, full, start=H, scale=scale, delay=cfg.DELAY_BARS + 12).stats)}
    out["btc_over_the_window"] = {"growth": st.get("btc_cagr"), "drop": st.get("btc_mdd")}
    out["other_sizes"] = {}
    for label, s2 in (spec.get("other_scales") or {}).items():
        y2 = simulate(Wf, full, start=H, scale=float(s2))
        out["other_sizes"][label] = {"scale": float(s2), "growth": float(y2.equity.iloc[-1] / cfg.START_EQUITY - 1.0),
                                      "drop_inbar": float(y2.stats.get("mdd_intrabar") or y2.stats["mdd"])}
    whole = simulate(Wf, full, start=_start_of(spec), scale=scale)
    out["continuous"] = describe(whole, boot=False)
    d = cfg.RESULTS / "curves" / ("_books_rehearsal" if rehearse else "_books")
    d.mkdir(parents=True, exist_ok=True)
    whole.daily().to_frame("equity").to_parquet(d / f"{spec['name']}.full.parquet")
    pd.DataFrame({"equity": year.equity, "eq_low": year.eq_low}).resample("1h").last().to_parquet(
        d / f"{spec['name']}.sealed_hourly.parquet")
    return out


def _is_book(p) -> bool:
    try:
        return "parts" in json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return False


def series_read(parts) -> tuple[set, pd.DataFrame]:
    """Every outside series the parts read, found by recording the two readers on a research context;
    and the book's research-year targets built on the way."""
    from . import data as data_mod
    from . import longhist
    seen = {("deriv", "perpkl_sol_1h")}                 # read by the liquidity rule (Ctx.traded_dollars)
    orig_ext, orig_candles = data_mod.Ctx.ext, longhist._candles

    def ext(self, pack, series):
        seen.add((pack, series))
        return orig_ext(self, pack, series)

    def candles(ctx, series):
        seen.add(("prices", series))
        return orig_candles(ctx, series)

    data_mod.Ctx.ext, longhist._candles = ext, candles
    try:
        W = build(parts, Ctx("dev"))
    finally:
        data_mod.Ctx.ext, longhist._candles = orig_ext, orig_candles
    return seen, W


def coverage(seen: set, end: pd.Timestamp) -> list[dict]:
    """Does each series reach `end`? Only the files' time stamps are read, never a value.

    A series is stale when its last period is older, at `end`, than three times its usual spacing before H
    (the 95th percentile of the gaps between periods over its last 300 periods), with a floor of five days
    (a daily series that is published with a lag stops for four days over a holiday weekend).
    Outside series carry their last value forward silently, so a stale one would freeze a signal unseen.
    """
    rows = []
    for pack, series in sorted(seen):
        p = cfg.EXT / pack / f"{series}.parquet"
        if not p.exists():
            rows.append({"pack": pack, "series": series, "stale": True, "why": "file missing"})
            continue
        ts = pd.DatetimeIndex(pd.read_parquet(p, columns=["ts"])["ts"]).tz_convert("UTC").as_unit("ns").sort_values()
        ts = ts[ts <= end]
        past = ts[ts <= cfg.H()].unique()[-300:]
        gaps = pd.Series(past).diff().dropna()
        usual = gaps.quantile(0.95) if len(gaps) else pd.Timedelta(days=1)
        allowed = max(3 * usual, pd.Timedelta(days=5))
        age = end - ts[-1] if len(ts) else pd.Timedelta(days=99999)
        rows.append({"pack": pack, "series": series, "last": str(ts[-1]) if len(ts) else None,
                     "age_days": round(age / pd.Timedelta(days=1), 2), "allowed_days": round(allowed / pd.Timedelta(days=1), 2),
                     "stale": bool(age > allowed)})
    return rows


def preflight(books: list, end: pd.Timestamp, verbose: bool = True) -> list[str]:
    """Checks that need no sealed data. For every book: its strategy files are unchanged (hash), the lab code
    is the code it was frozen with, the book rebuilt on the research years is exactly the book that was frozen
    (hash of its targets, and its past in-bar drop at the frozen size), and every outside series it reads
    reaches `end`."""
    problems = []
    code = lab_sha()
    for b in books:
        try:
            spec, parts = load_spec(b)
            seen, W = series_read(parts)
            rows = coverage(seen, end)
            if spec.get("lab_sha") != code:
                problems.append(f"{b.stem}: the lab code changed after the freeze (freeze again)")
            if spec.get("weights_sha") != weights_sha(W, cfg.H()):
                problems.append(f"{b.stem}: the research-year decisions differ from the frozen ones")
            st = simulate(W, Ctx("dev"), start=_start_of(spec), scale=float(spec["scale"])).stats
            drop = float(st.get("mdd_intrabar") or st["mdd"])
            if spec.get("past_drop_inbar") is None or abs(drop - float(spec["past_drop_inbar"])) > 1e-6:
                problems.append(f"{b.stem}: past in-bar drop {drop:.6f} differs from the frozen {spec.get('past_drop_inbar')}")
        except Exception as e:
            problems.append(f"{b.stem}: {type(e).__name__}: {e}")
            continue
        stale = [r for r in rows if r["stale"]]
        if verbose:
            print(f"{b.stem:28s} reads {len(rows)} outside series; stale: {len(stale)}", flush=True)
            for r in stale:
                print(f"    {r['pack']}/{r['series']:34s} last {str(r.get('last'))[:16]}  age {r.get('age_days')} d  "
                      f"allowed {r.get('allowed_days')} d   STALE", flush=True)
        problems += [f"{b.stem}: {r['pack']}/{r['series']} is stale (last {r.get('last')}, {r.get('why', '')})" for r in stale]
    return problems


def build_all(books: list) -> tuple[dict, list[str]]:
    """Every book's targets on the WHOLE data, built before anything is opened: no result is computed, nothing
    is shown or stored. If a book cannot be built (a plumbing fault that only the longer data reveals), the
    run stops with the year still unopened."""
    built, problems = {}, []
    for b in books:
        try:
            spec, parts = load_spec(b)
            built[b.name] = build(parts, Ctx("full"))
        except Exception as e:
            problems.append(f"{b.stem}: {type(e).__name__}: {e}")
    return built, problems


def _attempt(note: dict) -> None:
    """One line per try to open the year, written BEFORE any sealed data is loaded, and one for how the try
    ended. A try that stops early (a book that cannot be built on the whole data) leaves its trace: it cannot
    be repaired and repeated unseen."""
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "ATTEMPTS.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **note}, default=str) + "\n")


def _line(o: dict, stem: str) -> str:
    if "error" in o:
        return f"{stem:28s} ERROR {o['error'][:160]}"
    return (f"{o['book']:28s} {o['verdict']:14s} growth {100 * o['growth']:+6.1f}%  drop {100 * o['drop']:+6.1f}% "
            f"(in-bar {100 * o['drop_inbar']:+6.1f}%)  x2cost {100 * (o['double_cost'].get('total_return') or 0):+6.1f}%  "
            f"past unchanged: {o['past_unchanged_by_new_data']}")


def _write(path, obj) -> None:
    tmp = path.with_suffix(".tmp")                       # a power cut leaves the old state or the whole file
    tmp.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _finished(path) -> bool:
    try:
        o = json.loads(path.read_text(encoding="utf-8"))
        return "verdict" in o and "error" not in o
    except Exception:
        return False


def rehearse(folder) -> None:
    out = cfg.RESULTS / "sealed_rehearsal"
    out.mkdir(parents=True, exist_ok=True)
    for b in sorted(p for p in folder.glob("*.json") if _is_book(p)):
        try:
            o = run_book(b, rehearse=True)
        except Exception as e:
            o = {"book": b.stem, "error": f"{type(e).__name__}: {e}"}
        _write(out / f"{b.stem}.json", o)
        print(_line(o, b.stem), flush=True)


def main() -> None:
    i = sys.argv.index("--books") if "--books" in sys.argv else -1
    folder = cfg.ROOT / (sys.argv[i + 1] if i >= 0 else "books")
    if "--rehearse" in sys.argv:
        rehearse(folder)
        return
    books = sorted(p for p in folder.glob("*.json") if _is_book(p))
    if "--preflight" in sys.argv:
        bad = preflight(books, cfg.T())
        print("preflight:", "OK" if not bad else f"{len(bad)} PROBLEMS")
        for x in bad:
            print("  ", x)
        sys.exit(1 if bad else 0)
    if i >= 0:
        sys.exit("the real run reads books/ only")
    if os.environ.get("FS3_UNSEAL") != "1":
        sys.exit("the last year is sealed: set FS3_UNSEAL=1 (only after the freeze commit)")
    done = OUT / "DONE.json"
    resume = "--resume" in sys.argv
    built: dict = {}
    clean, head = _git_clean()
    if not clean:
        sys.exit("books/, strategies/ or lab/ have uncommitted changes (or git did not answer): commit the freeze first")
    if not books:
        sys.exit("no books/*.json: nothing is frozen")
    if resume:
        if not done.exists():
            sys.exit("--resume needs results/sealed/DONE.json from the run that was interrupted")
        rec = json.loads(done.read_text(encoding="utf-8"))
        if rec.get("freeze_commit") != head:
            sys.exit("the code or the books changed since the interrupted run: nothing more may be opened")
        if {b.name: _file_sha(b) for b in books} != rec.get("books"):
            sys.exit("books/ is not the set that was opened: nothing more may be opened")
        books = [b for b in books if not _finished(OUT / f"{b.stem}.json")]
        _attempt({"step": "resume of the interrupted run", "freeze_commit": head, "books_left": [b.stem for b in books]})
    else:
        if done.exists():
            sys.exit(f"the sealed year was already opened ({done}); a second look would not be a test")
        bad = preflight(books, cfg.T(), verbose=False)   # nothing is opened if a book cannot run or a series is stale
        if bad:
            sys.exit("preflight failed, nothing was opened:\n  " + "\n  ".join(bad))
        _attempt({"step": "building every book on the whole data (no result is computed)", "freeze_commit": head,
                  "lab_sha": lab_sha(), "books": {b.name: _file_sha(b) for b in books}})
        built, bad = build_all(books)                    # targets only: no result exists yet
        if bad:
            _attempt({"step": "stopped: a book could not be built; no result was computed or shown", "errors": bad})
            sys.exit("a book cannot be built on the whole data, nothing was opened:\n  " + "\n  ".join(bad))
        _attempt({"step": "every book built; opening the year"})
        OUT.mkdir(parents=True, exist_ok=True)
        with open(done, "x", encoding="utf-8") as f:     # 'x': fails if another run got here first
            json.dump({"opened": datetime.now(timezone.utc).isoformat(timespec="seconds"), "freeze_commit": head,
                       "lab_sha": lab_sha(), "books": {b.name: _file_sha(b) for b in books}}, f, indent=1)
    for b in books:
        try:
            o = run_book(b, Wf=built.pop(b.name, None))
        except Exception as e:
            o = {"book": b.stem, "error": f"{type(e).__name__}: {e}"}
        _write(OUT / f"{b.stem}.json", o)
        print(_line(o, b.stem), flush=True)


if __name__ == "__main__":
    main()
