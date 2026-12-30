"""Sweeps of the cash-and-carry rule. Every variant goes to the ledger with its curve."""
import itertools
import sys

import numpy as np
import pandas as pd

from lab.config import MAJORS, ROOT
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, log_sweep

sys.path.insert(0, str(ROOT / "research" / "carry_funding"))
from carry_lib import carry_weights, pair_frame  # noqa: E402

ctx = Ctx()


def one(label, **kw):
    W = pair_frame(carry_weights(ctx, **{"band": 0.2, **kw}))
    r = simulate(W, ctx, start=DEV_START)
    s = r.stats
    d = r.daily()
    last = d[d.index >= d.index[-1] - pd.Timedelta(days=730)]
    yrs = (last.index[-1] - last.index[0]).days / 365.25
    row = {"label": label, **{k: (str(v) if k == "coins" else v) for k, v in kw.items()},
           "cagr": s["cagr"], "mdd": s["mdd"], "mdd_intrabar": s["mdd_intrabar"], "calmar": s["calmar"],
           "sharpe": s["sharpe"], "cagr_last2y": float((last.iloc[-1] / last.iloc[0]) ** (1 / yrs) - 1),
           "funding_x": s["pnl_funding_x"], "price_x": s["pnl_price_x"], "cost_x": s["pnl_cost_x"],
           "orders_per_week": s["orders_per_week"], "turnover": s["turnover_per_year"], "gross": s["avg_gross"]}
    for y, v in s["by_year"].items():
        row[f"y{y}"] = v
    return row, d


def run(name, what, variants):
    rows, curves = [], {}
    for label, kw in variants:
        row, d = one(label, **kw)
        rows.append(row)
        curves[label] = d
    t = pd.DataFrame(rows)
    line = log_sweep("carry_funding", name, t, what=what, curves=curves)
    wf = line.get("wf", {})
    print(f"== {name}: {len(t)} variants | median cagr {t.cagr.median():+.2%} calmar {t.calmar.median():.2f} "
          f"| share>0 {(t.cagr > 0).mean():.0%} | wf {({k: round(v, 3) for k, v in wf.get('stats', {}).items() if k != 'by_year' and v is not None})}")
    cols = ["label", "cagr", "cagr_last2y", "mdd", "sharpe", "funding_x", "cost_x", "orders_per_week"]
    print(t.sort_values("cagr", ascending=False)[cols].head(6).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    return t


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "base":
        run("carry_base_v4", "always on: all majors / btc+eth / each coin alone, 0.66 notional", [
            ("all7", dict(days=1, enter=-9.0, exit_=-99.0)),
            ("btc_eth", dict(coins=["btc", "eth"], days=1, enter=-9.0, exit_=-99.0))]
            + [(c, dict(coins=[c], days=1, enter=-9.0, exit_=-99.0)) for c in MAJORS])
    elif which == "filter":
        v = []
        for k, en, gap in itertools.product([1, 3, 7, 14, 30], [0.0, 0.05, 0.10, 0.15], [0.0, 0.05, 0.10]):
            v.append((f"k{k}_in{int(en * 100)}_gap{int(gap * 100)}", dict(days=k, enter=en, exit_=en - gap)))
        run("carry_filter_v4", "7 majors fixed slices; hold when k-day funding > enter, leave when < enter-gap", v)
    elif which == "slots":
        v = []
        for k, en, gap, slots in itertools.product([7, 14, 30], [0.0, 0.05, 0.10], [0.05, 0.10], [2, 3, 4, 7]):
            v.append((f"k{k}_in{int(en * 100)}_gap{int(gap * 100)}_slots{slots}",
                      dict(days=k, enter=en, exit_=en - gap, slots=slots)))
        run("carry_slots_v4", "held coins share the notional, at most 1/slots each", v)
    elif which == "btceth":
        v = []
        for k, en, gap in itertools.product([1, 3, 7, 14, 30], [0.0, 0.05, 0.10], [0.0, 0.05, 0.10]):
            v.append((f"k{k}_in{int(en * 100)}_gap{int(gap * 100)}",
                      dict(coins=["btc", "eth"], days=k, enter=en, exit_=en - gap)))
        run("carry_btceth_v4", "BTC+ETH fixed halves with the funding filter", v)
    elif which == "top":
        v = []
        for k, en, gap, top in itertools.product([3, 7, 14, 30], [0.0, 0.05, 0.10], [0.05, 0.10], [1, 2, 3, 4]):
            v.append((f"k{k}_in{int(en * 100)}_gap{int(gap * 100)}_top{top}",
                      dict(days=k, enter=en, exit_=en - gap, top=top)))
        run("carry_top_v4", "the n held coins with most funding share the whole notional", v)



