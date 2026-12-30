"""Look-ahead test: replay the past with the future removed.

A strategy is run once on everything research may see, then again with the data cut at many past
moments. Every decision stamped at or before a cut must come out IDENTICAL. A decision that changes
when later data is removed has read the future. No number of a strategy counts before this test
passes (owner's standing order, 2026-12-15).

Strengthened 2026-12-26 after the independent engine review (research/_engine_review/REPORT.md):
  * besides a few spread cuts, about 20 cuts are placed exactly ON rows where the weights change:
    a one-step leak in a slow state shows only there (the old test missed it 97% of the time);
  * every run loads the strategy file and its helper modules afresh, and the full run is repeated at
    the end: a cache that is not keyed by the context makes the two full runs or the cut runs disagree;
  * a strategy may not build its own Ctx (at import or inside make_weights): it must use the one it gets.
"""
from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as cfg
from .data import Ctx, forbid_new_ctx

_HELPER_DIRS = ("strategies", "research", "scratch")


def validate_weights(W: pd.DataFrame, ctx: Ctx) -> list[str]:
    errs = []
    if not isinstance(W, pd.DataFrame):
        return ["make_weights must return a pandas DataFrame"]
    if not isinstance(W.index, pd.DatetimeIndex) or W.index.tz is None:
        return ["index must be a tz-aware UTC DatetimeIndex"]
    if not W.index.is_monotonic_increasing:
        errs.append("index not sorted")
    if W.index.has_duplicates:
        errs.append("duplicate decision times")
    if len(W) and W.index[-1] > ctx.end:
        errs.append(f"decision stamped {W.index[-1]} is after the data end {ctx.end}")
    if np.isinf(W.to_numpy(dtype=float)).any():
        errs.append("infinite weights")
    return errs


def _purge_helpers() -> None:
    """Forget every module that lives in the strategy / research / scratch folders, so the next import is fresh."""
    roots = [str((cfg.ROOT / d).resolve()).lower() for d in _HELPER_DIRS]
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        if name.startswith("strat_") or (f and any(str(Path(f).resolve()).lower().startswith(r) for r in roots)):
            del sys.modules[name]


def load_fresh(path: str | Path):
    """Load a strategy file as a brand-new module (helpers re-imported too). Building a Ctx at import is refused."""
    path = Path(path).resolve()
    _purge_helpers()
    spec = importlib.util.spec_from_file_location(f"strat_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    with forbid_new_ctx():
        spec.loader.exec_module(mod)
    if not hasattr(mod, "make_weights") or not hasattr(mod, "META"):
        raise AttributeError(f"{path} needs META and make_weights(ctx)")
    return mod


def guarded_weights(make_weights, ctx: Ctx, **kw) -> pd.DataFrame:
    """Call make_weights with the given context; a second Ctx built inside is refused."""
    with forbid_new_ctx():
        return make_weights(ctx, **kw)


def _compare(W: pd.DataFrame, Wc: pd.DataFrame, cut, tol: float) -> tuple[list[str], dict]:
    problems = []
    a = W.loc[W.index <= cut]
    b = Wc.loc[Wc.index <= cut]
    if list(a.columns) != list(b.columns):
        # A column that exists in one run only is allowed if it holds nothing up to the cut: a strategy on the
        # wide universe returns only the coins it ever used, so a coin that first gets a target later is
        # missing from the shorter run. A one-sided column that HOLDS a target before the cut is a fault.
        for side, x, y in (("with the later data", a, b), ("without the later data", b, a)):
            for c in [c for c in x.columns if c not in y.columns]:
                v = np.nan_to_num(np.abs(x[c].to_numpy(float)), nan=0.0)
                if v.size and float(v.max()) > tol:
                    problems.append(f"cut {cut}: column {c} exists only {side} and holds a target before the cut")
        common_cols = [c for c in a.columns if c in b.columns]
        a, b = a[common_cols], b[common_cols]
    only_full = a.index.difference(b.index)
    only_cut = b.index.difference(a.index)
    if len(only_full) or len(only_cut):
        problems.append(f"cut {cut}: decision times differ ({len(only_full)} only with future data, "
                        f"{len(only_cut)} only without); first {(only_full.append(only_cut)).min()}")
    common = a.index.intersection(b.index)
    av, bv = a.loc[common].to_numpy(float), b.loc[common].to_numpy(float)
    both_nan = np.isnan(av) & np.isnan(bv)
    diff = np.where(both_nan, 0.0, np.abs(av - bv))
    diff = np.where(np.isnan(diff), np.inf, diff)              # NaN on one side only
    mx = float(diff.max()) if diff.size else 0.0
    if mx > tol:
        r, c = np.unravel_index(int(np.argmax(diff)), diff.shape)
        problems.append(f"cut {cut}: weights change when the future is removed: max diff {mx:.3g} "
                        f"at {common[r]} column {a.columns[c]} ({av[r, c]} vs {bv[r, c]}); "
                        f"{int((diff > tol).any(axis=1).sum())} decisions affected")
    return problems, {"cut": str(cut), "decisions_checked": int(len(common)), "max_abs_diff": mx}


def lookahead(target, *, scope: str = "dev", n_cuts: int = 5, n_change_cuts: int = 20, seed: int = 11,
              tol: float = 1e-9, coins=None, verbose: bool = False, budget_s: float = 900.0) -> dict:
    """target: a strategy FILE (preferred: every run gets freshly loaded code) or a make_weights callable."""
    is_file = isinstance(target, (str, Path))

    def fresh():
        return load_fresh(target).make_weights if is_file else target

    t_start = time.time()
    try:
        full_ctx = Ctx(scope, coins=coins)
        W = guarded_weights(fresh(), full_ctx)
    except PermissionError as e:
        return {"passed": False, "problems": [f"refused: {e}"], "cuts": []}
    one_run = time.time() - t_start
    errs = validate_weights(W, full_ctx)
    if errs:
        return {"passed": False, "problems": errs, "cuts": []}
    if len(W) < 1:
        return {"passed": False, "problems": ["no decisions"], "cuts": []}

    rng = np.random.default_rng(seed)
    t0, t1 = W.index[len(W) // 10], W.index[-1]
    span = (t1 - t0).total_seconds()
    cuts = []
    for f in list(np.linspace(0.15, 0.9, max(n_cuts - 1, 1))) + [0.999]:
        sec = span * f + float(rng.integers(-7 * 86400, 7 * 86400)) * (f < 0.99)
        sec = min(max(sec, 0.0), span)
        c = (t0 + pd.Timedelta(seconds=sec)).floor("5min") + pd.Timedelta(minutes=5 * int(rng.integers(0, 3)))
        cuts.append(min(c, full_ctx.end))
    # cuts ON rows where the weights change (after the first tenth of the history)
    Wn = W.to_numpy(float)
    prev = np.vstack([Wn[:1], Wn[:-1]])
    changed = ~((np.abs(Wn - prev) <= tol) | (np.isnan(Wn) & np.isnan(prev))).all(axis=1)
    changed[: max(len(W) // 10, 1)] = False
    rows = np.flatnonzero(changed)
    affordable = int(max(6, min(n_change_cuts, (budget_s / max(one_run, 0.05)) - n_cuts - 2)))
    if len(rows):
        pick = rows[np.unique(np.linspace(0, len(rows) - 1, min(affordable, len(rows))).round().astype(int))]
        cuts += [W.index[i] for i in pick]
    cuts = sorted(set(cuts))

    problems, table = [], []
    for cut in cuts:
        try:
            cctx = Ctx(scope, cut=cut, coins=coins)
            Wc = guarded_weights(fresh(), cctx)
        except PermissionError as e:
            problems.append(f"refused: {e}")
            break
        except Exception as e:                       # a strategy that cannot run on a shorter history fails the test
            problems.append(f"cut {cut}: {type(e).__name__}: {str(e)[:160]}")
            continue
        e = validate_weights(Wc, cctx)
        if e:
            problems += [f"cut {cut}: {x}" for x in e]
            continue
        p, row = _compare(W, Wc, cut, tol)
        problems += p
        table.append(row)
        if verbose:
            print(row)
    # the full run again, with fresh code: any state carried between runs shows up here
    try:
        W2 = guarded_weights(fresh(), Ctx(scope, coins=coins))
        p, _ = _compare(W, W2, full_ctx.end, tol)
        if p or len(W2) != len(W):
            problems.append("two full runs disagree (state or a cache carried between runs): " + (p[0] if p else "length"))
    except Exception as e:
        problems.append(f"second full run: {type(e).__name__}: {str(e)[:160]}")
    return {"passed": not problems, "problems": problems, "cuts": table, "n_cuts": len(cuts),
            "change_rows": int(len(rows)), "seconds": round(time.time() - t_start, 1)}
