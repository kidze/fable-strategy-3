"""The seven marks of PROTOCOL section 7, computed the same way for every entry.

    python -m lab.marks strategies/<family>/<name>.py [more files ...]
    python -m lab.marks --all                 # every entry under strategies/ except _baselines

 a  look-ahead test passes
 b  at double costs growth stays above zero and Calmar stays above half of its base value
 c  with orders 15 minutes late it keeps at least 70% of its growth (daily grid: one day late)
 d  both halves of the window grow, and the weaker half has Calmar of at least 0.3
 e  it grows in at least 60% of the calendar years and still grows without its best year
 f  at least two thirds of the neighbouring settings grow, and the middle one has at least half the
    pick's Calmar  (needs NEIGHBOURS in the file; otherwise "not computed")
 g  orders small against the market (99% of orders under 1% of the coin's traded dollars in that hour
    for a $100,000 account) and the result survives a $2,000 account with Binance's minimum orders

Results go to results/marks/<family>.<name>.json; nothing is written to the ledger.
"""
from __future__ import annotations

import argparse
import inspect
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as cfg
from .checks import guarded_weights, lookahead
from .data import Ctx, to_ns
from .engine import simulate
from .metrics import stats
from .run import load_strategy
from .score import DEV_START

OUT = cfg.RESULTS / "marks"
SPOT_VOLUME_SHARE = 0.10        # spot dollars as a share of perp dollars (venues pack: BTC 1.25bn vs 12.6bn a day)


def _start(mod) -> pd.Timestamp:
    s = pd.Timestamp(getattr(mod, "START", None) or DEV_START)
    return s.tz_localize("UTC") if s.tzinfo is None else s


def venue_minimums(venue: str | None = None) -> dict:
    """{instrument label: minimum order in USD} from the venues pack (empty if the pack is missing).

    venue=None: the smallest minimum among the four venues measured (a small account can choose its venue;
    Binance alone asks about $98 for a BTC perpetual order, OKX and Hyperliquid $5 to $10).
    """
    p = cfg.EXT / "venues" / "venues.json"
    if not p.exists():
        return {}
    allv = json.loads(p.read_text(encoding="utf-8"))["venues"]
    out: dict = {}
    for name, rec_v in allv.items():
        if venue is not None and name != venue:
            continue
        for coin, rec in rec_v.get("coins", {}).items():
            c = coin.lower()
            for label, kind in ((c, "perp"), (c + ":spot", "spot")):
                r = rec.get(kind) or {}
                m = r.get("min_order_usd")
                if r.get("listed") and m is not None and not math.isnan(float(m)) and float(m) > 0:
                    out[label] = min(out.get(label, float("inf")), float(m))
    return out


def official_scale(W: pd.DataFrame, ctx: Ctx, *, grid=None, start=None, delay: int = cfg.DELAY_BARS,
                   target: float = 0.25) -> float:
    """The size at which the worst drop on the harsh in-bar mark equals `target` (PROTOCOL: official size)."""
    lo, hi = 0.02, 30.0
    for _ in range(40):
        mid = math.sqrt(lo * hi)
        st = simulate(W, ctx, grid=grid, start=start, scale=mid, delay=delay).stats
        dd = abs(st.get("mdd_intrabar") or st["mdd"])
        if st.get("bust") or dd > target:
            hi = mid
        else:
            lo = mid
        if hi / lo < 1.01:
            break
    return lo


def since(eq: pd.Series, day: str) -> dict:
    e = eq.loc[eq.index >= pd.Timestamp(day, tz="UTC")]
    if len(e) < 30:
        return {}
    st = stats(e)
    return {k: _f(st.get(k)) for k in ("cagr", "mdd", "calmar", "sharpe")}


def _f(x):
    if x is None:
        return None
    x = float(x)
    return None if (math.isnan(x) or math.isinf(x)) else x


def _key(st: dict) -> dict:
    keep = ("cagr", "mdd", "mdd_intrabar", "calmar", "sharpe", "sortino", "vol", "orders_per_week",
            "turnover_per_year", "avg_gross", "max_gross", "avg_net", "time_in_market", "time_at_cap",
            "pnl_price_x", "pnl_funding_x", "pnl_cost_x", "longest_underwater_days", "worst_month", "bust",
            "years", "total_return")
    out = {k: (_f(st[k]) if isinstance(st.get(k), (int, float)) and not isinstance(st.get(k), bool) else st.get(k))
           for k in keep if k in st}
    out["by_year"] = {int(y): float(v) for y, v in st.get("by_year", {}).items()}
    return out


def halves_of(eq: pd.Series) -> dict:
    if len(eq) < 4 or float(eq.min()) <= 0:               # an account that died has no halves to compare
        dead = {"cagr": -1.0, "mdd": -1.0, "calmar": -1.0, "sharpe": None}
        return {"first": dict(dead), "second": dict(dead), "split": None}
    mid = eq.index[len(eq) // 2]
    a, b = stats(eq.loc[:mid]), stats(eq.loc[mid:])
    return {"first": {k: _f(a.get(k)) for k in ("cagr", "mdd", "calmar", "sharpe")},
            "second": {k: _f(b.get(k)) for k in ("cagr", "mdd", "calmar", "sharpe")},
            "split": str(mid)}


def years_of(eq: pd.Series, min_days: int = 60) -> dict:
    d = eq.resample("1D", label="right", closed="right").last().dropna()
    r = d.pct_change().dropna()
    r.index = r.index - pd.Timedelta(seconds=1)           # a day that ends at midnight belongs to the date it covered
    by, n = {}, {}
    for y, g in r.groupby(r.index.year):
        n[int(y)] = int(len(g))
        by[int(y)] = float((1.0 + g).prod() - 1.0)
    counted = {y: v for y, v in by.items() if n[y] >= min_days}
    if not counted:
        return {"by_year": by, "share_positive": None, "without_best_year": None, "best_year": None}
    best = max(counted, key=counted.get)
    rest = r[r.index.year != best]
    span = max(len(rest) / 365.25, 1e-9)
    grow = float((1.0 + rest).prod())
    return {"by_year": by, "days": n, "years_counted": len(counted),
            "share_positive": float(np.mean([v > 0 for v in counted.values()])),
            "best_year": int(best), "without_best_year_total": grow - 1.0,
            "without_best_year_cagr": float(grow ** (1.0 / span) - 1.0) if grow > 0 else -1.0}


def capacity(W: pd.DataFrame, ctx: Ctx, *, delay: int, start, scale: float = 1.0,
             account: float = 100_000.0) -> dict:
    """Every order the account really sent, as a share of the coin's traded dollars in the hour of the fill.

    The orders are the engine's own fills (after its minimum-order rule), each sized as its share of the
    account at that moment times a fixed account of `account` dollars. Until 2026-12-26 06:35 UTC this
    check rebuilt orders from weight changes, which missed small daily steps that the account batches up
    and counted the opening of a carried-in position as one order (found by two auditors).
    Perpetuals: the perpetual's own traded dollars (ctx.traded_dollars; SOL from the real perpetual, not the
    spot volume its panel carries before 2026-05). Spot: Binance spot hourly dollars from the prices pack
    (a coin without them: SPOT_VOLUME_SHARE of the perpetual's dollars).
    """
    res = simulate(W, ctx, start=start, scale=scale, delay=delay, orders=True, with_stats=False)
    od = res.orders
    od = od[~od["carried_in"].to_numpy(bool)]
    if od.empty:
        return {"n_orders": 0}
    dv = ctx.traded_dollars("1h")                          # the perpetual's real dollars; index = hour close
    if cfg.wide_ready() and any(str(x).split(":")[0] not in dv.columns for x in pd.unique(od["instrument"])):
        dv = ctx.widen().traded_dollars("1h")             # the book holds coins of the wide universe
    t_ns = to_ns(pd.DatetimeIndex(od["t"]))
    late = t_ns >= to_ns([pd.Timestamp("2022-01-01", tz="UTC")])[0]
    size = od["share"].to_numpy(float) * account
    inst = od["instrument"].to_numpy(object)
    share = np.full(len(od), np.nan)
    worst = {}
    for lab in pd.unique(inst):
        m = inst == lab
        coin = str(lab).split(":")[0]
        spot = str(lab).endswith(":spot")
        hour = _spot_hour_dollars(ctx, coin) if spot else None
        if hour is None:
            if coin not in dv.columns:
                continue
            hour = dv[coin] * (SPOT_VOLUME_SHARE if spot else 1.0)
        h_ns, hv = to_ns(hour.index), hour.to_numpy(float)
        pos = np.searchsorted(h_ns, t_ns[m], side="right")          # the hour that contains the fill
        v = np.where(pos < len(hv), hv[np.minimum(pos, len(hv) - 1)], np.nan)
        s = np.where(np.isfinite(v) & (v > 0), size[m] / np.where(v > 0, v, 1.0), np.nan)
        share[m] = s
        if np.isfinite(s).any():
            worst[str(lab)] = float(np.nanmax(s))
    known = np.isfinite(share)
    if not known.any():
        return {"n_orders": 0}
    s = share[known]
    recent = share[known & late]
    return {"n_orders": int(len(s)), "n_without_volume": int((~known).sum()),
            "p50": float(np.median(s)), "p99": float(np.quantile(s, 0.99)),
            "max": float(s.max()), "share_under_1pct": float((s < 0.01).mean()), "worst_by_instrument": worst,
            "max_since_2022": float(recent.max()) if len(recent) else 0.0}


def _spot_hour_dollars(ctx: Ctx, coin: str):
    """Binance spot traded dollars per hour (index = close time of the hour), or None if the pack has none."""
    key = ("spot_hour_dollars", coin)
    if key not in ctx._cache:
        out = None
        try:
            from .longhist import _candles
            h = _candles(ctx, f"spot_{coin}_1h")
            h = h[h["ts"] + pd.Timedelta(hours=1) <= ctx.end]
            if "quote_volume" in h.columns and len(h):
                out = pd.Series(h["quote_volume"].to_numpy(float),
                                index=pd.DatetimeIndex(h["ts"] + pd.Timedelta(hours=1)))
                out = out[~out.index.duplicated(keep="last")].sort_index()
        except (FileNotFoundError, OSError, KeyError):
            out = None
        ctx._cache[key] = out
    return ctx._cache[key]


def judge(path: str | Path, *, scope: str = "dev", scale: float = 1.0, verbose: bool = True) -> dict:
    path = Path(path)
    t0 = time.time()
    from .book import judge_sha                           # which lab code makes these marks (the freeze asks for it)
    code_at_start = judge_sha()                           # read BEFORE the work: the code this process runs
    la = lookahead(path, scope=scope)
    mod = load_strategy(path)                             # fresh code after the test
    meta = mod.META
    wctx = Ctx(scope)                                     # the context the strategy sees
    W = guarded_weights(mod.make_weights, wctx)
    cols = [str(c) for c in W.columns]
    for c in cols:                                        # PROTOCOL Additions, round 2 (6)
        if c.endswith(":spot") and c[:-5] in cols:
            long_spot = W[c].ffill().fillna(0.0) > 0
            short_perp = W[c[:-5]].ffill().fillna(0.0) < 0
            if bool((long_spot & short_perp).any()):
                raise ValueError(f"not scored: the book holds {c} against a short {c[:-5]} perpetual; spot follows "
                                 "the perpetual's price path here, so the gap between the two is not modelled")
    ctx = Ctx(scope)                                      # scoring uses its own context
    grid = mod.GRID(ctx) if hasattr(mod, "GRID") else None
    start = _start(mod)
    d0 = cfg.DELAY_BARS if grid is None else 0
    late15 = 3 if grid is None else 1                      # extra bars
    late60 = 12 if grid is None else 2

    def run(**kw):
        return simulate(W, ctx, grid=grid, start=start, scale=scale, **{"delay": d0, **kw})

    base = run()
    b = base.stats
    out = {"family": meta["family"], "name": meta["name"], "file": str(path).replace("\\", "/"),
           "desc": meta.get("desc", ""), "params": meta.get("params", {}), "scope": scope, "scale": scale,
           "costs": cfg.COST_VERSION, "grid": "5min" if grid is None else "long_daily",
           "window": [str(base.equity.index[0]), str(base.equity.index[-1])],
           "instruments": [str(c) for c in W.columns], "decisions": int(len(W)),
           "lookahead": {"passed": bool(la["passed"]), "problems": la["problems"][:5]},
           "base": _key(b)}
    cost2 = run(cost_mult=2.0).stats
    l15 = run(delay=d0 + late15).stats
    l60 = run(delay=d0 + late60).stats
    out["cost2"], out["late15"], out["late60"] = _key(cost2), _key(l15), _key(l60)
    out["halves"] = halves_of(base.equity)
    out["years"] = years_of(base.equity)
    curve_dir = cfg.RESULTS / "curves" / meta["family"]
    curve_dir.mkdir(parents=True, exist_ok=True)
    if grid is None:
        out["common_window"] = None                           # its own window IS the common one (or later)
    else:
        # a long-history entry is also run on the 5-minute grid from 2020-10-01: the window all books share
        try:
            cm = simulate(W, ctx, start=DEV_START, scale=scale)
            out["common_window"] = _key(cm.stats)
            out["common_window"]["halves"] = halves_of(cm.equity)
            cm.daily().to_frame("equity").to_parquet(curve_dir / f"{meta['name']}.common.parquet")
        except Exception as e:
            out["common_window"] = {"error": repr(e)[:300]}
    by = base.by_instrument
    out["by_instrument"] = {k: {c: float(by.loc[k, c]) / cfg.START_EQUITY for c in ("pnl_price", "pnl_funding", "pnl_cost")}
                            for k in by.index}

    cagr, calmar = b["cagr"], b.get("calmar") or float("nan")
    m: dict = {}
    m["a_lookahead"] = bool(la["passed"])
    m["b_double_cost"] = bool(cost2["cagr"] > 0 and (cost2.get("calmar") or -1) >= 0.5 * calmar) if cagr > 0 else False
    out["late15_share_of_growth"] = _f(l15["cagr"] / cagr) if cagr > 0 else None
    out["late60_share_of_growth"] = _f(l60["cagr"] / cagr) if cagr > 0 else None
    m["c_late_15min"] = bool(cagr > 0 and l15["cagr"] >= 0.7 * cagr)
    h = out["halves"]
    weak = min((h["first"]["calmar"] if h["first"]["calmar"] is not None else -1),
               (h["second"]["calmar"] if h["second"]["calmar"] is not None else -1))
    out["weaker_half_calmar"] = weak
    m["d_both_halves"] = bool((h["first"]["cagr"] or -1) > 0 and (h["second"]["cagr"] or -1) > 0 and weak >= 0.3)
    y = out["years"]
    m["e_years"] = bool(y["share_positive"] is not None and y["share_positive"] >= 0.6
                        and y["without_best_year_total"] > 0)

    # f: neighbouring settings
    nb = getattr(mod, "NEIGHBOURS", None)
    takes_kw = any(p.kind == p.VAR_KEYWORD or (p.name != "ctx" and p.default is not p.empty)
                   for p in inspect.signature(mod.make_weights).parameters.values())
    if nb and takes_kw:
        rows = []
        for key, values in nb.items():
            for v in values:
                try:
                    Wn = guarded_weights(mod.make_weights, wctx, **{key: v})
                    sn = simulate(Wn, ctx, grid=grid, start=start, scale=scale, delay=d0).stats
                    rows.append({"setting": key, "value": v, "cagr": _f(sn["cagr"]), "calmar": _f(sn.get("calmar")),
                                 "mdd": _f(sn["mdd"]), "sharpe": _f(sn.get("sharpe"))})
                except Exception as e:                                # a neighbour that cannot run is a failed neighbour
                    rows.append({"setting": key, "value": v, "cagr": None, "calmar": None, "error": repr(e)[:200]})
        grow = [r for r in rows if (r["cagr"] or -1) > 0]
        cal = sorted([(r["calmar"] if r["calmar"] is not None else -1) for r in rows])
        mid = cal[len(cal) // 2] if len(cal) % 2 else 0.5 * (cal[len(cal) // 2 - 1] + cal[len(cal) // 2])
        out["neighbours"] = {"n": len(rows), "share_growing": len(grow) / max(len(rows), 1), "middle_calmar": mid,
                             "rows": rows}
        m["f_neighbours"] = bool(rows and len(grow) / len(rows) >= 2 / 3 and mid >= 0.5 * calmar)
    else:
        out["neighbours"] = None
        m["f_neighbours"] = None

    # g: capacity and the small account
    # The official size: worst drop on the harsh in-bar mark = 25% (a long-history file: on its own window AND
    # on the common 5-minute window from 2020-10; the smaller size counts). Mark g is judged at that size.
    s_off = official_scale(W, ctx, grid=grid, start=start, delay=d0) * scale
    if grid is not None:
        s_off = min(s_off, official_scale(W, ctx, start=DEV_START) * scale)
    off = simulate(W, ctx, grid=grid, start=start, scale=s_off, delay=d0)
    ocagr = off.stats["cagr"]
    out["official"] = {"scale": s_off, **_key(off.stats), "since_2021": since(off.equity, "2021-01-01"),
                       "since_2022": since(off.equity, "2022-01-01"), "since_2023": since(off.equity, "2023-01-01")}
    # order sizes are always checked on the 5-minute grid (it has the traded dollars), also for long-history files
    cap = capacity(W, ctx, delay=cfg.DELAY_BARS, start=max(start, DEV_START), scale=s_off)
    used = [str(c) for c in W.columns if float(np.nanmax(np.abs(W[c].to_numpy(float)))) > 0]

    def small_run(venue):
        mins = venue_minimums(venue)
        known = {k.split(":")[0] for k in mins}
        # a perpetual outside the venues pack (wide universe): the exchange's usual small minimum
        mins = {**{c: cfg.WIDE_MIN_ORDER_USD for c in used if ":" not in c and c not in known}, **mins}
        need = [mins.get(c) for c in used if mins.get(c) is not None and not math.isnan(mins.get(c))]
        if not need:
            return None
        mt = max(cfg.MIN_TRADE, max(need) / 2000.0)
        ss = simulate(W, ctx, grid=grid, start=start, scale=s_off, delay=d0, eq0=2000.0, min_trade=mt).stats
        return {"account": 2000.0, "venue": venue or "smallest minimum of the venues measured",
                "largest_minimum_usd": max(need), "min_trade_share": mt,
                "cagr": _f(ss["cagr"]), "calmar": _f(ss.get("calmar")), "mdd": _f(ss["mdd"]),
                "share_of_official_growth": _f(ss["cagr"] / ocagr) if ocagr > 0 else None}

    small = small_run(None)                     # mark g: a small account may choose the venue with the smallest minimum
    out["capacity"], out["small_account"] = cap, small
    out["small_account_binance"] = small_run("binance_usdm")      # shown beside it, not part of the mark
    cap_ok = (cap.get("n_orders", 0) == 0
              or (cap["share_under_1pct"] >= 0.99 and cap.get("max_since_2022", 0.0) < 0.01))
    small_ok = None if small is None else bool(ocagr > 0 and (small["cagr"] or -1) >= 0.8 * ocagr)
    m["g_capacity"] = None if small_ok is None else bool(cap_ok and small_ok)

    out["marks"] = m
    vals = [v for v in m.values()]
    out["is_candidate"] = bool(all(v is True for v in vals))
    out["failed"] = [k for k, v in m.items() if v is False]
    out["not_computed"] = [k for k, v in m.items() if v is None]
    out["seconds"] = round(time.time() - t0, 1)
    # a judge file edited while this run was going: the marks belong to neither version, so they carry no stamp
    out["judge_sha"] = code_at_start if judge_sha() == code_at_start else None

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{meta['family']}.{meta['name']}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    base.daily().to_frame("equity").to_parquet(curve_dir / f"{meta['name']}.marks.parquet")
    if verbose:
        print(line(out))
    return out


def line(o: dict) -> str:
    b, m = o["base"], o["marks"]
    tag = "".join((k[0] if v else ("?" if v is None else "-")) for k, v in m.items())
    l15 = o.get("late15_share_of_growth")
    cw = o.get("common_window") or {}
    extra = ""
    if cw.get("cagr") is not None:
        extra = (f"\n{'':34s} same targets on the 5-minute grid from 2020-10: CAGR {100 * cw['cagr']:+6.1f}%  "
                 f"DD {100 * cw['mdd']:+6.1f}% (in-bar {100 * (cw.get('mdd_intrabar') or 0):+6.1f}%)  "
                 f"Calmar {cw.get('calmar') or float('nan'):5.2f}  Sharpe {cw.get('sharpe') or 0:5.2f}")
    of = o.get("official") or {}
    if of.get("cagr") is not None:
        s22 = (of.get("since_2022") or {}).get("cagr")
        cp = o.get("capacity") or {}
        extra += (f"\n{'':34s} at the official size x{of['scale']:.2f} (25% worst drop): {100 * of['cagr']:+6.1f}%/yr  "
                  f"Sharpe {of.get('sharpe') or 0:4.2f}  since 2022: {'n/a' if s22 is None else f'{100 * s22:+.1f}%/yr'}  "
                  f"orders under 1% of the hour: {100 * cp.get('share_under_1pct', 1):.1f}%  "
                  f"largest since 2022: {100 * cp.get('max_since_2022', 0):.2f}%")
    return _line(o, b, m, tag, l15) + extra


def _line(o, b, m, tag, l15) -> str:
    return (f"{o['family'] + '/' + o['name']:34s} CAGR {100 * b['cagr']:+6.1f}%  DD {100 * b['mdd']:+6.1f}% "
            f"(in-bar {100 * (b.get('mdd_intrabar') or 0):+6.1f}%)  Calmar {b.get('calmar') or float('nan'):5.2f}  "
            f"Sharpe {b.get('sharpe') or 0:5.2f}  weak-half {o['weaker_half_calmar']:5.2f}  "
            f"x2cost {100 * o['cost2']['cagr']:+6.1f}%  late15 {'n/a' if l15 is None else f'{100 * l15:4.0f}%'}  "
            f"ord/wk {b.get('orders_per_week') or 0:6.1f}  marks {tag}  "
            f"{'CANDIDATE' if o['is_candidate'] else ('pending ' + ','.join(o['not_computed']) if not o['failed'] else 'fails ' + ','.join(x[0] for x in o['failed']))}")


def all_entries() -> list[Path]:
    root = cfg.ROOT / "strategies"
    return sorted(p for p in root.glob("*/*.py") if not p.parent.name.startswith("_") and not p.name.startswith("_"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    files = [Path(f) for f in a.files] or (all_entries() if a.all else [])
    if not files:
        ap.error("give strategy files or --all")
    bad = 0
    for f in files:
        try:
            judge(f, scale=a.scale)
        except Exception as e:
            bad += 1
            print(f"{str(f):34s} ERROR {type(e).__name__}: {str(e)[:200]}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
