"""Read the ledger: per family, everything that was tried (the unpicked average) beside what was entered.

    python -m lab.review                 # one block per family
    python -m lab.review --family xsection --sweeps
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

from . import config as cfg
from .score import LEDGER


def ledger() -> list[dict]:
    if not LEDGER.exists():
        return []
    out = []
    for x in LEDGER.read_text(encoding="utf-8").splitlines():
        if x.strip():
            try:
                out.append(json.loads(x))
            except Exception:
                pass
    return out


def families(rows: list[dict]) -> dict:
    fam: dict = {}
    for r in rows:
        f = fam.setdefault(r.get("family", "?"), {"sweeps": [], "entries": {}})
        if r.get("kind") == "sweep":
            f["sweeps"].append(r)
        elif r.get("kind") == "strategy":
            f["entries"][r["name"]] = r                      # the latest record of each name wins
    return fam


def summary(rows: list[dict] | None = None) -> pd.DataFrame:
    rows = rows if rows is not None else ledger()
    out = []
    for name, f in sorted(families(rows).items()):
        sw = f["sweeps"]
        n = sum(s.get("n_variants", 0) for s in sw)
        wmean = lambda k: (float(np.average([s["mean"][k] for s in sw if k in s.get("mean", {})],
                                            weights=[s["n_variants"] for s in sw if k in s.get("mean", {})]))
                           if any(k in s.get("mean", {}) for s in sw) else np.nan)
        pos = [s["share_positive"] for s in sw if s.get("share_positive") is not None]
        wpos = [s["n_variants"] for s in sw if s.get("share_positive") is not None]
        wf = [s["wf"]["stats"] for s in sw if isinstance(s.get("wf"), dict) and s["wf"].get("stats")]
        out.append({"family": name, "sweeps": len(sw), "variants": n,
                    "mean_cagr": wmean("cagr"), "mean_calmar": wmean("calmar"), "mean_sharpe": wmean("sharpe"),
                    "share_growing": float(np.average(pos, weights=wpos)) if pos else np.nan,
                    "best_calmar": max([s["best"].get("calmar", np.nan) for s in sw], default=np.nan),
                    "wf_sweeps": len(wf),
                    "wf_median_sharpe": float(np.median([w.get("sharpe") or np.nan for w in wf])) if wf else np.nan,
                    "entries": len(f["entries"])})
    return pd.DataFrame(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", default=None)
    ap.add_argument("--sweeps", action="store_true")
    a = ap.parse_args()
    rows = ledger()
    pd.set_option("display.width", 220, "display.max_columns", 30)
    s = summary(rows)
    if a.family:
        s = s[s["family"] == a.family]
    print(s.round(3).to_string(index=False))
    fam = families(rows)
    for name, f in sorted(fam.items()):
        if a.family and name != a.family:
            continue
        for en, r in sorted(f["entries"].items()):
            b = r.get("base") or {}
            c2, lt = r.get("cost2") or {}, r.get("late") or {}
            print(f"  {name}/{en:10s} CAGR {100 * (b.get('cagr') or 0):+6.1f}%  DD {100 * (b.get('mdd') or 0):+6.1f}%  "
                  f"Calmar {b.get('calmar') or float('nan'):5.2f}  Sharpe {b.get('sharpe') or 0:5.2f}  "
                  f"x2cost {100 * (c2.get('cagr') or 0):+6.1f}%  1h-late {100 * (lt.get('cagr') or 0):+6.1f}%  "
                  f"ord/wk {b.get('orders_per_week') or 0:6.1f}  look-ahead {r.get('lookahead')}  costs {r.get('costs', 'v1')}")
        if a.sweeps:
            for sw in f["sweeps"]:
                wf = (sw.get("wf") or {}).get("stats") or {}
                print(f"    sweep {sw['name']:28s} n={sw['n_variants']:4d}  mean Calmar {sw['mean'].get('calmar', float('nan')):6.2f}  "
                      f"growing {100 * (sw.get('share_positive') or 0):3.0f}%  best Calmar {sw['best'].get('calmar', float('nan')):6.2f}"
                      + (f"  walk-forward: CAGR {100 * (wf.get('cagr') or 0):+.1f}% Sharpe {wf.get('sharpe') or 0:.2f}" if wf else ""))


if __name__ == "__main__":
    main()
