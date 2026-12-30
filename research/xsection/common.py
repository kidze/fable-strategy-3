"""Shared pieces of the xsection research (research scope only).

Everything is computed on the 4-hour close grid (index = bar CLOSE time = moment known).
Raw cross-section weights are rebuilt every 4 hours; a holding period of K bars is made of K
overlapping tranches (the mean of the last K raw weights), so no rebalance hour is special.
"""
from __future__ import annotations

import ctypes
import os

import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.engine import simulate
from lab.metrics import stats
from lab.score import DEV_START, log_sweep
from lab.tools import wf_pick


def low_priority():
    try:
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        k.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)
    except Exception:
        pass


BPD = 6                                   # 4-hour bars per day


class D:
    """Data loaded once."""

    def __init__(self):
        self.ctx = Ctx(coins=MAJORS)
        g = self.ctx.grid()
        for k in ("open", "high", "low", "close", "funding", "valid"):
            g[k] = np.ascontiguousarray(g[k])
        self.c = self.ctx.close("4h")[MAJORS]
        self.lc = np.log(self.c)
        self.dv = self.ctx.dollar_volume("4h")[MAJORS]
        f = self.ctx.funding()[MAJORS].fillna(0.0)
        # funding settled in each 4h bar (close_prev, close]; a settlement stamped at a close is known then
        lab = f.index.ceil("4h")
        self.f4 = f.groupby(lab).sum().reindex(self.c.index).fillna(0.0).where(self.c.notna())


def demean_rank(s: pd.DataFrame, min_n: int = 4) -> pd.DataFrame:
    """Rank weights: demeaned cross-sectional rank, gross 1 (0.5 long, 0.5 short)."""
    r = s.rank(axis=1)
    w = r.sub(r.mean(axis=1), axis=0)
    g = w.abs().sum(axis=1)
    w = w.div(g.where(g > 0), axis=0)
    w[s.count(axis=1) < min_n] = 0.0
    return w.fillna(0.0)


def top_k(s: pd.DataFrame, k: int = 2, min_n: int = 4) -> pd.DataFrame:
    """Long the k highest scores, short the k lowest, 0.5 a side."""
    r = s.rank(axis=1, method="first")
    n = s.count(axis=1)
    lo = r.le(k)
    hi = r.gt(n - k, axis=0)
    w = hi.astype(float) * (0.5 / k) - lo.astype(float) * (0.5 / k)
    w[n < max(min_n, 2 * k)] = 0.0
    return w.where(s.notna(), 0.0)


BUILD = {"rank": demean_rank, "top2": lambda s: top_k(s, 2), "top3": lambda s: top_k(s, 3),
         "top1": lambda s: top_k(s, 1)}


def tranche(w: pd.DataFrame, K: int) -> pd.DataFrame:
    return w if K <= 1 else w.rolling(K, min_periods=1).mean()


def run(d: D, w: pd.DataFrame, *, cost_mult=1.0, delay=1, scale=1.0, start=DEV_START, curve=True):
    res = simulate(w, d.ctx, start=start, cost_mult=cost_mult, delay=delay, scale=scale)
    return res


def row(res) -> dict:
    st = res.stats
    eq = res.equity
    mid = eq.index[len(eq) // 2]
    a, b = stats(eq.loc[:mid]), stats(eq.loc[mid:])
    by = st.get("by_year", {})
    out = {k: st.get(k) for k in ("cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "orders_per_week",
                                  "turnover_per_year", "avg_gross", "avg_net")}
    out.update({"h1_calmar": a.get("calmar"), "h2_calmar": b.get("calmar"), "h1_cagr": a.get("cagr"),
                "h2_cagr": b.get("cagr"), "h1_sharpe": a.get("sharpe"), "h2_sharpe": b.get("sharpe"),
                "funding_x": st.get("pnl_funding_x"), "cost_x": st.get("pnl_cost_x")})
    for y in range(2020, 2026):
        out[f"y{y}"] = by.get(y)
    return out


def sweep(d: D, name: str, variants: list[tuple[dict, pd.DataFrame]], *, what: str, log=True):
    """Run every variant, log the sweep, return (table, walk-forward dict, curves)."""
    rows, curves = [], {}
    for i, (p, w) in enumerate(variants):
        res = run(d, w)
        key = "|".join(f"{k}={v}" for k, v in p.items())
        r = dict(p)
        r.update(row(res))
        rows.append(r)
        curves[key] = res.daily()
    t = pd.DataFrame(rows)
    if os.environ.get("XS_SAVE"):
        pd.DataFrame(curves).to_parquet(f"scratch/xsection/curves_{name}.parquet")
        log = False
    wf = {m: wf_pick(curves, metric=m) for m in ("sharpe", "calmar")}
    if log:
        note = "; ".join(
            f"wf_{m}: cagr {wf[m]['stats'].get('cagr', float('nan')):.3f} calmar {wf[m]['stats'].get('calmar', float('nan')):.2f}"
            for m in wf)
        avg = wf["sharpe"].get("average_of_all", {})
        note += f"; equal mix of all since 2022: cagr {avg.get('cagr', float('nan')):.3f} sharpe {avg.get('sharpe', float('nan')):.2f}"
        log_sweep("xsection", name, t, what=what, note=note)
    return t, wf, curves


def brief(name, t: pd.DataFrame, wf: dict, group: list[str] | None = None) -> str:
    """A few lines about a sweep."""
    s = [f"{name}: n={len(t)} share_pos={np.mean(t.cagr > 0):.2f} med cagr {t.cagr.median():+.3f} "
         f"med calmar {t.calmar.median():.2f} med sharpe {t.sharpe.median():.2f} best sharpe {t.sharpe.max():.2f} "
         f"best calmar {t.calmar.max():.2f} | h1 sh med {t.h1_sharpe.median():.2f} h2 sh med {t.h2_sharpe.median():.2f}"]
    for m in wf:
        x = wf[m]["stats"]
        s.append(f"  wf({m}): cagr {x.get('cagr', float('nan')):+.3f} mdd {x.get('mdd', float('nan')):.2f} "
                 f"calmar {x.get('calmar', float('nan')):.2f} sharpe {x.get('sharpe', float('nan')):.2f}")
    a = wf["sharpe"].get("average_of_all", {})
    s.append(f"  equal mix of all (2022+): cagr {a.get('cagr', float('nan')):+.3f} calmar {a.get('calmar', float('nan')):.2f} "
             f"sharpe {a.get('sharpe', float('nan')):.2f}")
    if group:
        for gcol in group:
            g = t.groupby(gcol)[["sharpe", "h1_sharpe", "h2_sharpe"]].median().round(2)
            s.append("  by " + gcol + ": " + "  ".join(
                f"{i}:{a_.sharpe:+.2f}({a_.h1_sharpe:+.2f}/{a_.h2_sharpe:+.2f})" for i, a_ in g.iterrows()))
    return "\n".join(s)


def line(res) -> str:
    st = res.stats
    by = st.get("by_year", {})
    return (f"cagr {st['cagr']:+.3f} mdd {st['mdd']:.2f} cal {st['calmar']:.2f} sh {st['sharpe']:.2f} "
            f"gross {st['avg_gross']:.2f} net {st['avg_net']:+.2f} ow {st['orders_per_week']:.0f} "
            + " ".join(f"{str(y)[2:]}:{100 * v:+.0f}" for y, v in by.items()))
