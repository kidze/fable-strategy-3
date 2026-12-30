"""Score one strategy file on the research years and write it into the ledger.

    python -m lab.run strategies/<family>/<name>.py [--start 2020-10-01] [--scale 1.0] [--no-check] [--no-ledger]

The file must define
    META = {"family": "...", "name": "...", "desc": "one line", "params": {...}}
    def make_weights(ctx) -> pandas.DataFrame      # index = decision time (UTC), columns = instruments
and may define  START = "2021-01-01"  (first day of its evaluation window) and
GRID = callable(ctx) -> grid  for long daily histories (see lab.longhist).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import pandas as pd

from . import config as cfg
from .checks import guarded_weights, lookahead
from .data import Ctx
from .metrics import scorecard
from .score import DEV_START, evaluate, record


def load_strategy(path: str | Path):
    """Load a strategy file as a fresh module (its helper modules too); a Ctx built at import is refused."""
    from .checks import load_fresh
    return load_fresh(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--start", default=None)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--no-check", action="store_true", help="skip the look-ahead test (the ledger says so)")
    ap.add_argument("--no-ledger", action="store_true")
    ap.add_argument("--scope", default="dev")
    a = ap.parse_args()

    mod = load_strategy(a.file)
    meta = mod.META
    t0 = time.time()
    la = None
    if not a.no_check:
        la = lookahead(a.file, scope=a.scope)
        print(f"look-ahead test: {'PASS' if la['passed'] else 'FAIL'}  ({time.time() - t0:.0f}s, "
              f"{la.get('n_cuts', 0)} cuts)")
        for p in la["problems"][:6]:
            print("   !!", p)
        if not la["passed"]:
            print("NOT SCORED: fix the look-ahead first.")
            sys.exit(2)
    mod = load_strategy(a.file)
    W = guarded_weights(mod.make_weights, Ctx(a.scope))
    ctx = Ctx(a.scope)                                   # scoring uses its own context, never the strategy's
    start = pd.Timestamp(a.start or getattr(mod, "START", None) or DEV_START)
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    grid = mod.GRID(ctx) if hasattr(mod, "GRID") else None
    ev = evaluate(W, ctx, start=start, grid=grid, scale=a.scale)
    print(f"{meta['family']}/{meta['name']}   window {str(start)[:10]} -> {str(ctx.end)[:10]}   scale {a.scale}")
    for k in ("base", "cost2", "late"):
        print(f"  {k:5s} {scorecard(ev[k])}")
    b = ev["base"]
    print(f"  BTC held over the same window: CAGR {100 * (b.get('btc_cagr') or 0):+.1f}%  DD {100 * (b.get('btc_mdd') or 0):+.1f}%")
    if not a.no_ledger:
        line = record(meta["family"], meta["name"], ev, file=a.file, lookahead=la, params=meta.get("params"),
                      note=meta.get("desc", ""), scope=a.scope)
        print(f"  ledger: {cfg.RESULTS / 'ledger.jsonl'}   halves: {json.dumps(line['halves'])[:240]}")


if __name__ == "__main__":
    main()
