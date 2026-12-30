"""Shared helpers of the volatility family research (research scope only)."""
import numpy as np
import pandas as pd

from lab.config import MAJORS
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START, halves, log_sweep
from lab.tools import size_for_drop

ctx = Ctx()
ANN = np.sqrt(365.0)


def daily(offset="0h"):
    return {k: v[MAJORS] for k, v in ctx.bars("1d", offset=offset).items()}


def run(W, start=DEV_START, **kw):
    return simulate(W, ctx, start=start, **kw)


def row(res):
    st = res.stats
    h = halves(res)
    d = {"cagr": st["cagr"], "mdd": st["mdd"], "mddib": st["mdd_intrabar"], "calmar": st.get("calmar") or 0.0,
         "sharpe": st.get("sharpe") or 0.0, "h1": h["first"]["calmar"] or 0.0, "h2": h["second"]["calmar"] or 0.0,
         "h1s": h["first"]["sharpe"] or 0.0, "h2s": h["second"]["sharpe"] or 0.0,
         "ordw": st.get("orders_per_week", 0.0), "gross": st.get("avg_gross", 0.0)}
    for y, v in st.get("by_year", {}).items():
        d[f"y{y}"] = v
    return d


def sweep(name, what, variants: dict, start=DEV_START, log=True, show=True, sized=False):
    """variants: {label: weights DataFrame}. Runs all, logs the sweep with curves, prints a compact table."""
    rows, curves = [], {}
    for lab, W in variants.items():
        res = run(W, start=start)
        r = row(res)
        r = {"variant": lab, **r}
        if sized:
            s, st = size_for_drop(lambda x: run(W, start=start, scale=x).stats, 0.25, tol=0.02)
            r["cagr25"] = st["cagr"]
        rows.append(r)
        curves[lab] = res.daily()
    t = pd.DataFrame(rows)
    line = None
    if log:
        line = log_sweep("volatility", name, t, what=what, curves=curves)
    if show:
        cols = [c for c in ("variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s", "ordw", "cagr25") if c in t]
        with pd.option_context("display.width", 200):
            print(f"== {name} (n={len(t)})")
            print(t[cols].to_string(index=False, float_format=lambda x: f"{x:6.2f}"))
        if line is not None:
            print(" median calmar", round(line["median"].get("calmar", float('nan')), 2), "share+",
                  round(line["share_positive"], 2), "| wf:",
                  {k: round(v, 2) for k, v in (line.get("wf", {}).get("stats") or {}).items()
                   if k in ("cagr", "mdd", "calmar", "sharpe")})
    return t, line


# ---------------------------------------------------------------- books
def trend_plain_w(offset="0h"):
    """The plain trend book (strategies/_baselines/trend_plain.py) on daily bars closing at `offset`."""
    c = daily(offset)["close"]
    sig = sum(np.sign(c / c.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
    vol = np.log(c).diff().rolling(30).std() * ANN
    w = sig * (0.5 / vol) / len(MAJORS)
    return w.clip(-0.5, 0.5).where(c.notna()).fillna(0.0).iloc[100:]


def market_return(c):
    """Equal-weight daily return of the majors listed that day."""
    return c.pct_change(fill_method=None).mean(axis=1)


def rv_daily_from_bars(freq="1h"):
    """Realised variance per day (sum of squared intraday log returns), per coin; index = day close."""
    b = ctx.bars(freq)["close"][MAJORS]
    r2 = np.log(b).diff() ** 2
    day = (r2.index - pd.Timedelta(freq)).floor("1D") + pd.Timedelta("1D")
    out = r2.groupby(day).sum(min_count=1)
    out = out[out.index <= ctx.end]
    return out


def dvol(coin, idx):
    """Deribit implied vol (decimal) known at each time of idx."""
    s = ctx.ext_on("onchain", f"dvol_{coin}_1h", idx, col="close", max_age="3D")
    return s / 100.0
