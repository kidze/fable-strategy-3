"""Scoring a strategy the same way every time, and the ledger of everything that was ever scored.

    from lab.score import evaluate, record, log_sweep

evaluate()  -> three account runs: base costs, double costs, orders one hour late.
record()    -> one line in results/ledger.jsonl + the daily equity curve in results/curves/.
log_sweep() -> one ledger line for a whole parameter sweep (all variants, not only the best),
               so the average of everything tried can be put beside any pick.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as cfg
from .data import Ctx
from .engine import simulate

LEDGER = cfg.RESULTS / "ledger.jsonl"
DEV_START = pd.Timestamp("2020-10-01", tz="UTC")     # all seven majors listed, warm-up done

KEEP = ["cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "sortino", "vol", "total_return", "years",
        "orders_per_week", "turnover_per_year", "avg_gross", "avg_net", "time_in_market", "time_at_cap",
        "pnl_price_x", "pnl_funding_x", "pnl_cost_x", "worst_month", "up_months", "longest_underwater_days",
        "psr0", "bust", "by_year", "btc_cagr", "btc_mdd", "start", "end", "mdd_trough"]


def _slim(st: dict) -> dict:
    out = {}
    for k in KEEP:
        if k in st:
            v = st[k]
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                v = None
            out[k] = v
    return out


def evaluate(W: pd.DataFrame, ctx: Ctx | None = None, *, start=DEV_START, end=None, grid=None, scale: float = 1.0,
             stress: bool = True, **kw) -> dict:
    """Run the account at base costs and, if stress, at double costs and with orders one hour late."""
    ctx = ctx or Ctx()
    # 5-minute grid: fill five minutes after the decision; "late" = one hour later.
    # long daily grid: fill at the next day's open (the same moment as the close); "late" = one day later.
    delay = kw.pop("delay", cfg.DELAY_BARS if grid is None else 0)
    late = 12 if grid is None else 1
    common = dict(grid=grid, start=start, end=end, scale=scale, **kw)
    base = simulate(W, ctx, delay=delay, **common)
    out = {"base": _slim(base.stats), "_result": base}
    if stress:
        out["cost2"] = _slim(simulate(W, ctx, delay=delay, cost_mult=2.0, **common).stats)
        out["late"] = _slim(simulate(W, ctx, delay=delay + late, **common).stats)
    return out


def halves(result) -> dict:
    """Growth, drop and Calmar of the first and second half of the window (consistency)."""
    from .metrics import stats
    eq = result.equity
    if len(eq) < 4 or float(eq.min()) <= 0:              # an account that died has no halves to compare
        nan = {"cagr": -1.0, "mdd": -1.0, "calmar": -1.0, "sharpe": float("nan")}
        return {"first": dict(nan), "second": dict(nan)}
    mid = eq.index[len(eq) // 2]
    a, b = stats(eq.loc[:mid]), stats(eq.loc[mid:])
    return {"first": {k: a.get(k) for k in ("cagr", "mdd", "calmar", "sharpe")},
            "second": {k: b.get(k) for k in ("cagr", "mdd", "calmar", "sharpe")}}


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def record(family: str, name: str, ev: dict, *, file: str | Path | None = None, lookahead: dict | None = None,
           params: dict | None = None, note: str = "", scope: str = "dev", save_curve: bool = True) -> dict:
    cfg.RESULTS.mkdir(parents=True, exist_ok=True)
    res = ev.get("_result")
    line = {"when": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": "strategy",
            "family": family, "name": name, "scope": scope, "costs": cfg.COST_VERSION,
            "file": str(file) if file else None, "sha": _sha(file) if file else None,
            "lookahead": None if lookahead is None else bool(lookahead.get("passed")),
            "params": params or {}, "note": note,
            "base": ev.get("base"), "cost2": ev.get("cost2"), "late": ev.get("late")}
    if res is not None:
        line["halves"] = halves(res)
        if save_curve:
            d = cfg.RESULTS / "curves" / family
            d.mkdir(parents=True, exist_ok=True)
            res.daily().to_frame("equity").to_parquet(d / f"{name}.{scope}.parquet")
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, default=str) + "\n")
    return line


def log_sweep(family: str, name: str, table: pd.DataFrame, *, what: str, note: str = "",
              curves: dict | None = None) -> dict:
    """Record a whole sweep. `table`: one row per variant with at least columns cagr, mdd, calmar, sharpe.

    curves (recommended): {variant label: daily equity Series} of ALL variants (result.daily()). They are
    saved beside the table and the walk-forward pick (each year's variant chosen from the years before
    it) is computed and stored in the ledger line, with the average of all variants beside it.
    """
    d = cfg.ROOT / "research" / family / "sweeps"
    d.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    path = d / f"{name}_{stamp}.csv"
    table.to_csv(path, index=False)
    num = table.select_dtypes("number")
    line = {"when": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": "sweep", "family": family,
            "costs": cfg.COST_VERSION,
            "name": name, "what": what, "note": note, "n_variants": int(len(table)), "csv": str(path),
            "median": {k: float(num[k].median()) for k in ("cagr", "mdd", "calmar", "sharpe") if k in num},
            "mean": {k: float(num[k].mean()) for k in ("cagr", "mdd", "calmar", "sharpe") if k in num},
            "best": {k: float(num[k].max()) for k in ("cagr", "calmar", "sharpe") if k in num},
            "share_positive": float((num["cagr"] > 0).mean()) if "cagr" in num else None}
    if curves:
        from .tools import wf_pick
        cv = pd.DataFrame({str(k): v for k, v in curves.items()})
        cv.to_parquet(d / f"{name}_{stamp}.curves.parquet")
        line["curves"] = str(d / f"{name}_{stamp}.curves.parquet")
        try:
            wf = wf_pick({str(k): v for k, v in curves.items()}, metric="sharpe", first_year=0)
            line["wf"] = {"picks": {int(y): str(v) for y, v in wf["picks"].items()}, "stats": wf["stats"],
                          "average_of_all": wf.get("average_of_all")}
        except Exception as e:                                   # the sweep is still recorded
            line["wf"] = {"error": repr(e)[:200]}
    cfg.RESULTS.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(line, default=str) + "\n")
    return line


def read_ledger() -> pd.DataFrame:
    if not LEDGER.exists():
        return pd.DataFrame()
    rows = [json.loads(x) for x in LEDGER.read_text(encoding="utf-8").splitlines() if x.strip()]
    return pd.DataFrame(rows)
