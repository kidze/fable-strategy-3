"""Books: one or several strategies in ONE account, sized to a worst-drop budget (PROTOCOL section 7).

    from lab.book import Part, build, size_to_drop, describe, correlations

A book is a list of parts (strategy file + share of the account). The parts' target weights are added
up, so opposite positions net out and only the difference is traded: this is what one live account does.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as cfg
from .data import Ctx
from .engine import Result, simulate
from .marks import _key, halves_of, years_of
from .metrics import bootstrap_dd, daily_returns
from .run import load_strategy
from .score import DEV_START


@dataclass
class Part:
    file: str
    alloc: float = 1.0
    kwargs: dict | None = None        # setting overrides passed to make_weights (None = the file's own)


def sha(path: str | Path) -> str:
    """Hash of a strategy file together with the helper modules beside it (files named _*.py),
    so a frozen book notices a change in anything its rule is made of."""
    p = Path(path)
    h = hashlib.sha256(p.read_bytes())
    for q in sorted(p.parent.glob("_*.py")):
        h.update(q.name.encode("utf-8"))
        h.update(q.read_bytes())
    return h.hexdigest()


def weights_of(part: Part, ctx: Ctx) -> pd.DataFrame:
    from .checks import guarded_weights
    mod = load_strategy(cfg.ROOT / part.file if not Path(part.file).is_absolute() else part.file)
    return guarded_weights(mod.make_weights, ctx, **(part.kwargs or {}))


def combine(items: list[tuple[pd.DataFrame, float]]) -> pd.DataFrame:
    """Add up standing targets. Each part's last target stands until its next decision."""
    idx = items[0][0].index
    for W, _ in items[1:]:
        idx = idx.union(W.index)
    cols: list[str] = []
    for W, _ in items:
        cols += [str(c) for c in W.columns if str(c) not in cols]
    total = pd.DataFrame(0.0, index=idx, columns=cols)
    for W, a in items:
        S = W.ffill().reindex(idx, method="ffill").fillna(0.0)
        S.columns = [str(c) for c in S.columns]
        total[S.columns] = total[S.columns].to_numpy() + a * S.to_numpy()
    return net_spot_against_short(total)


def net_spot_against_short(W: pd.DataFrame) -> pd.DataFrame:
    """Spot of a coin held while another part is short the same coin's perpetual: the account keeps only the
    difference (both legs are cut by the overlap). The gap between spot and perpetual is not modelled here, so
    a spot long against a short perpetual would collect funding without any risk (PROTOCOL, Additions)."""
    W = W.copy()
    for c in [x for x in W.columns if str(x).endswith(":spot") and str(x)[:-5] in W.columns]:
        spot, perp = W[c].to_numpy(float), W[str(c)[:-5]].to_numpy(float)
        over = np.minimum(np.clip(spot, 0.0, None), np.clip(-perp, 0.0, None))
        W[c] = spot - over
        W[str(c)[:-5]] = perp + over
    return W


def stack(items: list[tuple[pd.DataFrame, float]]) -> pd.DataFrame:
    """A book's targets from its parts' targets. One part: the strategy's own rows, untouched (NaN = leave that
    coin alone), exactly what the judge scores. Several parts: standing targets added up at every decision of
    any part. The freeze and the sealed run both build their books through this one function."""
    if len(items) == 1:
        return items[0][0] * float(items[0][1])
    return combine(items)


def build(parts: list[Part], ctx: Ctx) -> pd.DataFrame:
    return stack([(weights_of(p, ctx), p.alloc) for p in parts])


REPORT_ONLY = ("review.py", "ext_check.py")                                    # tools that only print
NOT_THE_JUDGE = REPORT_ONLY + ("book.py", "freeze.py", "sealed.py", "build_panels.py")


def lab_sha(skip: tuple = REPORT_ONLY) -> str:
    """Hash of the lab's own code (lab/*.py, line ends normalised): a frozen book records it."""
    h = hashlib.sha256()
    for q in sorted((cfg.ROOT / "lab").glob("*.py")):
        if q.name in skip:
            continue
        h.update(q.name.encode("utf-8"))
        h.update(q.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def judge_sha() -> str:
    """Hash of the code the judge's numbers depend on: its marks record it, the freeze asks for it."""
    return lab_sha(NOT_THE_JUDGE)


def weights_sha(W: pd.DataFrame, end=None) -> str:
    """Hash of a book's targets up to `end` (values rounded to 10 decimals; a missing target stays missing)."""
    if end is not None:
        W = W.loc[W.index <= end]
    v = np.round(W.to_numpy(dtype=float), 10) + 0.0                  # + 0.0: minus zero becomes zero
    v = np.where(np.isnan(v), np.nan, v)                             # one bit pattern for "missing"
    h = hashlib.sha256()
    h.update(",".join(str(c) for c in W.columns).encode("utf-8"))
    h.update(np.ascontiguousarray(pd.DatetimeIndex(W.index).as_unit("ns").asi8).tobytes())
    h.update(np.ascontiguousarray(v).tobytes())
    return h.hexdigest()

def run(W: pd.DataFrame, ctx: Ctx, *, start=DEV_START, end=None, scale: float = 1.0, **kw) -> Result:
    return simulate(W, ctx, start=start, end=end, scale=scale, **kw)


def size_to_drop(W: pd.DataFrame, ctx: Ctx, *, target: float = 0.25, start=DEV_START, end=None,
                 lo: float = 0.02, hi: float = 30.0, tol: float = 0.002, **kw) -> tuple[float, Result]:
    """The scale at which the worst drop on the harsh in-bar mark equals `target` (bisection on a log scale).

    The drop is not exactly proportional to the scale (costs, the cap on gross, compounding), hence the search.
    """
    best = None
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        r = simulate(W, ctx, start=start, end=end, scale=mid, **kw)
        dd = abs(r.stats.get("mdd_intrabar") or r.stats["mdd"])
        if r.stats.get("bust") or dd > target:
            hi = mid
        else:
            lo, best = mid, r
        if hi / lo < 1 + tol:
            break
    if best is None:
        best = simulate(W, ctx, start=start, end=end, scale=lo, **kw)
    return lo, best


def describe(r: Result, *, boot: bool = True) -> dict:
    st = r.stats
    out = _key(st)
    out["halves"] = halves_of(r.equity)
    out["years"] = years_of(r.equity)
    if boot:
        dr = daily_returns(r.equity)
        if len(dr) > 200:
            out["bootstrap_full"] = bootstrap_dd(dr, n_paths=2000, block=20)
            out["bootstrap_1y"] = bootstrap_dd(dr, n_paths=4000, block=20, horizon_days=365)
    return out


def daily_curve(r: Result) -> pd.Series:
    return r.equity.resample("1D", label="right", closed="right").last().dropna()


def correlations(curves: dict[str, pd.Series], *, freq: str = "1D") -> pd.DataFrame:
    """Correlation of returns of several equity curves (daily by default; '7D' for weekly)."""
    df = pd.DataFrame({k: v for k, v in curves.items()}).dropna(how="all")
    if freq != "1D":
        df = df.resample(freq, label="right", closed="right").last()
    return df.pct_change().dropna(how="all").corr(min_periods=60)


def equal_risk(curves: dict[str, pd.Series]) -> dict[str, float]:
    """Shares of the account in inverse proportion to each curve's daily volatility (sum = 1)."""
    vol = {k: float(v.pct_change().dropna().std()) for k, v in curves.items()}
    inv = {k: (1.0 / s if s > 0 else 0.0) for k, s in vol.items()}
    tot = sum(inv.values())
    return {k: x / tot for k, x in inv.items()}


def pick_uncorrelated(order: list[str], corr: pd.DataFrame, limit: float = 0.7) -> list[str]:
    """Walk down the ranking and keep an entry if it correlates under `limit` with everything kept so far."""
    kept: list[str] = []
    for k in order:
        if all(abs(float(corr.loc[k, j])) < limit for j in kept):
            kept.append(k)
    return kept


def plan_growth(sharpe: float, vol: float) -> float:
    """Growth per year of a book with this Sharpe ratio at this yearly volatility (log-normal approximation)."""
    return math.exp(sharpe * vol - 0.5 * vol * vol) - 1.0


def save_spec(name: str, parts: list[Part], scale: float, extra: dict | None = None,
              folder: str | Path | None = None) -> Path:
    d = Path(folder) if folder is not None else cfg.ROOT / "books"
    d.mkdir(parents=True, exist_ok=True)
    spec = {"name": name, "scale": scale,
            "parts": [{"file": p.file.replace("\\", "/"), "alloc": p.alloc, "kwargs": p.kwargs,
                       "sha256": sha(cfg.ROOT / p.file)} for p in parts]}
    spec.update(extra or {})
    path = d / f"{name}.json"
    path.write_text(json.dumps(spec, indent=1, default=str), encoding="utf-8")
    return path


def load_spec(name_or_path: str | Path) -> tuple[dict, list[Part]]:
    p = Path(name_or_path)
    if not p.exists():
        p = cfg.ROOT / "books" / f"{name_or_path}.json"
    spec = json.loads(p.read_text(encoding="utf-8"))
    parts = [Part(x["file"], x["alloc"], x.get("kwargs")) for x in spec["parts"]]
    for x in spec["parts"]:
        if sha(cfg.ROOT / x["file"]) != x["sha256"]:
            raise RuntimeError(f"{x['file']} changed after the book '{spec['name']}' was written")
    return spec, parts
