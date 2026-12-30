"""One account, marked every bar. Target weights in, equity curve out.

Money rules (PROTOCOL.md section 3):
  * A decision known at time t fills at the OPEN of the first bar that starts >= t + delay bars.
  * Every fill pays cost = traded notional x (fee + slippage) of that instrument.
  * Perpetuals pay / receive funding: at a settlement the position held BEFORE any fill of that bar
    pays  units x open price x rate  (a long pays a positive rate, a short receives it).
  * Equity = cash + sum(units x price), marked at every bar close. A second, pessimistic mark uses the
    bar's low for longs and its high for shorts at the same moment (worst case inside the bar).
  * Orders smaller than min_trade x equity are not sent, except a full close.
  * Sum of |weights| is capped at max_gross when a decision fills.
  * If the pessimistic mark reaches zero the account is dead from that bar on.

Instruments: a weight column "btc" is the BTC perpetual; "btc:spot" is spot BTC (no funding,
spot fee, never short).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from numba import njit

from . import config as cfg
from .data import Ctx, from_ns, to_ns
from .metrics import stats as _stats


@njit(cache=True)
def _sim(open_, high, low, close, funding, valid, fill_idx, targets, col_price, col_perp, col_cost,
         min_trade, max_gross, eq0, i0, i1, log_n, last_ok):
    n_all = close.shape[0]
    nI = targets.shape[1]
    m = fill_idx.shape[0]
    units = np.zeros(nI)
    prev = np.zeros(nI)                      # last mark price per instrument
    cash = eq0
    equity = np.full(n_all, np.nan)
    eq_low = np.full(n_all, np.nan)
    gross = np.zeros(n_all)
    net = np.zeros(n_all)
    pnl_price = np.zeros(nI)
    pnl_fund = np.zeros(nI)
    pnl_cost = np.zeros(nI)
    traded = np.zeros(nI)
    n_ord = np.zeros(nI)
    want = np.zeros(nI)
    flag = np.zeros(nI, dtype=np.bool_)
    n_capped = 0
    bust = -1
    o_i = np.empty(log_n, dtype=np.int64)       # order log (only when asked for): bar, instrument,
    o_j = np.empty(log_n, dtype=np.int64)       # size as a share of the account at that moment
    o_s = np.empty(log_n, dtype=np.float64)
    n_log = 0
    k = 0
    while k < m and fill_idx[k] < i0:
        k += 1
    for i in range(i0, i1):
        # 0. a coin whose data has ended (delisted): the position is settled at its last close
        for j in range(nI):
            if units[j] != 0.0 and i > last_ok[j]:
                p = prev[j]
                c = abs(units[j]) * p * col_cost[j]
                cash += units[j] * p - c
                pnl_cost[j] -= c
                traded[j] += abs(units[j]) * p
                n_ord[j] += 1.0
                units[j] = 0.0
        # 1. funding on positions carried into this bar
        for j in range(nI):
            if units[j] != 0.0:
                cj = col_price[j]
                p = open_[i, cj]
                pnl_price[j] += units[j] * (p - prev[j])
                prev[j] = p
                if col_perp[j]:
                    r = funding[i, cj]
                    if r != 0.0:
                        pay = units[j] * p * r
                        cash -= pay
                        pnl_fund[j] -= pay
        # 2. fills at the open
        if k < m and fill_idx[k] == i:
            eq = cash
            for j in range(nI):
                if units[j] != 0.0:
                    eq += units[j] * open_[i, col_price[j]]
            if eq > 0.0:
                tot = 0.0
                fixed = 0.0
                for j in range(nI):
                    cj = col_price[j]
                    p = open_[i, cj]
                    cur = units[j] * p / eq if units[j] != 0.0 else 0.0
                    tw = targets[k, j]
                    ok = (not np.isnan(tw)) and (not np.isnan(p)) and valid[i, cj] > 0.0 and p > 0.0
                    flag[j] = ok
                    if ok:
                        want[j] = tw
                    else:
                        want[j] = cur
                        fixed += abs(cur)
                    tot += abs(want[j])
                scale = 1.0
                if tot > max_gross + 1e-12:
                    var = tot - fixed
                    if var > 0.0:
                        scale = (max_gross - fixed) / var
                        if scale < 0.0:
                            scale = 0.0
                    n_capped += 1
                for j in range(nI):
                    if not flag[j]:
                        continue
                    cj = col_price[j]
                    p = open_[i, cj]
                    w = want[j] * scale
                    tgt = w * eq / p
                    d = tgt - units[j]
                    notional = abs(d) * p
                    if notional <= 0.0:
                        continue
                    if w != 0.0 and notional < min_trade * eq:
                        continue
                    c = notional * col_cost[j]
                    cash -= d * p + c
                    units[j] = tgt
                    prev[j] = p
                    pnl_cost[j] -= c
                    traded[j] += notional
                    n_ord[j] += 1.0
                    if n_log < log_n:
                        o_i[n_log] = i
                        o_j[n_log] = j
                        o_s[n_log] = notional / eq
                        n_log += 1
            k += 1
        # 3. marks
        eq = cash
        lo = cash
        g = 0.0
        nt = 0.0
        for j in range(nI):
            if units[j] != 0.0:
                cj = col_price[j]
                pc = close[i, cj]
                pnl_price[j] += units[j] * (pc - prev[j])
                prev[j] = pc
                v = units[j] * pc
                eq += v
                if units[j] > 0.0:
                    lo += units[j] * low[i, cj]
                else:
                    lo += units[j] * high[i, cj]
                g += abs(v)
                nt += v
        equity[i] = eq
        eq_low[i] = lo
        if eq > 0.0:
            gross[i] = g / eq
            net[i] = nt / eq
        if lo <= 0.0 or eq <= 0.0:
            bust = i
            for ii in range(i, i1):
                equity[ii] = 0.0
                eq_low[ii] = 0.0
            break
    return (equity, eq_low, gross, net, pnl_price, pnl_fund, pnl_cost, traded, n_ord, n_capped, bust,
            o_i[:n_log], o_j[:n_log], o_s[:n_log])


@dataclass
class Result:
    equity: pd.Series                 # marked at every bar close
    eq_low: pd.Series                 # pessimistic mark inside each bar
    gross: pd.Series
    net: pd.Series
    stats: dict
    by_instrument: pd.DataFrame = field(repr=False, default=None)
    orders: pd.DataFrame = field(repr=False, default=None)   # only with simulate(..., orders=True)

    def daily(self) -> pd.Series:
        return self.equity.resample("1D", label="right", closed="right").last().dropna()


def _instruments(columns) -> tuple[list[str], list[bool], list[str]]:
    coins, perp = [], []
    for c in columns:
        name = str(c)
        if name.endswith(":spot"):
            coins.append(name[:-5]); perp.append(False)
        else:
            coins.append(name); perp.append(True)
    return coins, perp, [str(c) for c in columns]


def daily_grid(close: pd.DataFrame, open_: pd.DataFrame | None = None, high: pd.DataFrame | None = None,
               low: pd.DataFrame | None = None) -> dict:
    """A grid for long daily histories (outside price data). `close` is indexed by bar CLOSE time.

    Without an open, each bar opens at the previous close (crypto trades around the clock).
    Without high / low, the pessimistic mark equals the close.
    """
    idx = close.index
    step = int(np.median(np.diff(to_ns(idx))))
    o = open_ if open_ is not None else close.shift(1)
    g = {"ts": to_ns(idx) - step, "bar_ns": step, "coins": list(close.columns),
         "open": np.ascontiguousarray(o.to_numpy(float)), "close": np.ascontiguousarray(close.to_numpy(float)),
         "high": np.ascontiguousarray((high if high is not None else close).to_numpy(float)),
         "low": np.ascontiguousarray((low if low is not None else close).to_numpy(float))}
    g["valid"] = (~np.isnan(g["open"]) & ~np.isnan(g["close"])).astype(float)
    g["funding"] = np.zeros_like(g["close"])
    return g


def simulate(W: pd.DataFrame, ctx: Ctx | None = None, *, grid: dict | None = None, start=None, end=None,
             delay: int = cfg.DELAY_BARS, cost_mult: float = 1.0, cost_bps: dict | float | None = None,
             min_trade: float = cfg.MIN_TRADE, max_gross: float = cfg.MAX_GROSS, scale: float = 1.0,
             eq0: float = cfg.START_EQUITY, funding_on: bool = True, with_stats: bool = True,
             orders: bool = False) -> Result:
    """Run target weights through the account.

    W        index = the moment each decision is KNOWN (tz-aware UTC), columns = instruments
             ("btc" perp, "btc:spot" spot), values = target weight as a fraction of equity, signed.
             NaN = leave that instrument alone at this decision.
    ctx      the data context the weights were made from (default: research scope).
    grid     alternative price grid (see daily_grid) for long daily histories.
    start/end  evaluation window (default: first fill .. end of data).
    delay    extra bars between decision and fill (1 = five minutes on the 5-minute grid).
    cost_mult  multiplies fee + slippage (2.0 = the double-cost stress).
    cost_bps   override cost per fill: one number or {instrument: bps}.
    scale    multiplies every weight.
    orders   also return every order the account sent (time of the fill, instrument, size as a share of the
             account, and whether it only carried a standing position into the window).
    """
    if not isinstance(W.index, pd.DatetimeIndex) or W.index.tz is None:
        raise ValueError("weights need a tz-aware UTC DatetimeIndex (the moment each decision is known)")
    if not W.index.is_monotonic_increasing or W.index.has_duplicates:
        raise ValueError("weights index must be sorted and unique")
    if grid is None:
        ctx = ctx or Ctx()
        if cfg.wide_ready() and any(c not in ctx.coins for c in _instruments(W.columns)[0]):
            ctx = ctx.widen()                   # a book that holds coins of the wide universe
        g = ctx.grid()
        names, bar_ns = ctx.coins, cfg.BAR_NS
        data_end = ctx.end
    else:
        g, names, bar_ns = grid, grid["coins"], int(grid["bar_ns"])
        data_end = from_ns([g["ts"][-1] + bar_ns])[0]
    if (W.index > data_end).any():
        raise ValueError("a decision is stamped after the end of the data it may see")

    coins, perp, labels = _instruments(W.columns)
    for c in coins:
        if c not in names:
            raise KeyError(f"unknown coin {c!r}")
    if grid is not None and grid.get("spot_only") and any(perp):
        raise ValueError("this price grid has no funding: only spot instruments ('btc:spot') may be used on it; "
                         "a perpetual here would silently pay no funding")
    col_price = np.array([names.index(c) for c in coins], dtype=np.int64)
    col_perp = np.array(perp, dtype=np.bool_)
    cost = []
    for lab, c, p in zip(labels, coins, perp):
        if isinstance(cost_bps, dict):
            b = float(cost_bps.get(lab, cost_bps.get(c, np.nan)))
        elif cost_bps is not None:
            b = float(cost_bps)
        else:
            b = np.nan
        if np.isnan(b):
            b = (cfg.PERP_FEE_BPS if p else cfg.SPOT_FEE_BPS) + cfg.SLIP_BPS.get(c, cfg.SLIP_OTHER_BPS)
        cost.append(b * cost_mult / 1e4)
    col_cost = np.array(cost)

    Wv = W.to_numpy(dtype=float) * scale
    for j, p in enumerate(perp):
        if not p and np.nanmin(Wv[:, j]) < -1e-12:
            raise ValueError(f"{labels[j]}: a spot instrument cannot be short")

    ts = g["ts"]
    n = len(ts)
    t_ns = to_ns(W.index)
    fill = np.searchsorted(ts, t_ns + delay * bar_ns, side="left")
    keep = fill < n
    fill, Wv = fill[keep], Wv[keep]

    i0 = 0 if start is None else int(np.searchsorted(ts, to_ns([pd.Timestamp(start)])[0], side="left"))
    i1 = n if end is None else int(np.searchsorted(ts + bar_ns, to_ns([pd.Timestamp(end)])[0], side="right"))
    if start is None and len(fill):
        i0 = int(fill[0])
    # decisions that filled before the window: carry their standing targets in at the first bar
    before = fill < i0
    carried_in = bool(before.any())
    if before.any():
        carry = pd.DataFrame(Wv[before]).ffill().iloc[-1].to_numpy()
        fill = np.concatenate([[i0], fill[~before]])
        Wv = np.vstack([carry[None, :], Wv[~before]])
    # several decisions landing on one bar: the last non-NaN target of each instrument wins
    if len(fill) and (np.diff(fill) == 0).any():
        df = pd.DataFrame(Wv)
        df["_f"] = fill
        df = df.groupby("_f", sort=True).last()
        fill, Wv = df.index.to_numpy(dtype=np.int64), df.to_numpy(dtype=float)
    fill = np.ascontiguousarray(fill, dtype=np.int64)
    Wv = np.ascontiguousarray(Wv, dtype=np.float64)

    fund = g["funding"] if funding_on else np.zeros_like(g["funding"])
    log_n = int(min(len(fill) * len(labels), 6_000_000)) if orders else 0
    if "last_ok" not in g:                     # last bar with real data, per coin of the grid (kept with the grid)
        v = np.asarray(g["valid"]) > 0
        has = v.any(axis=0)
        g["last_ok"] = np.where(has, v.shape[0] - 1 - np.argmax(v[::-1], axis=0), -1).astype(np.int64)
    last_ok = np.ascontiguousarray(g["last_ok"][col_price], dtype=np.int64)
    eq, lo, gr, nt, p_price, p_fund, p_cost, traded, n_ord, n_capped, bust, o_i, o_j, o_s = _sim(
        np.ascontiguousarray(g["open"]), np.ascontiguousarray(g["high"]), np.ascontiguousarray(g["low"]),
        np.ascontiguousarray(g["close"]), np.ascontiguousarray(fund), np.ascontiguousarray(g["valid"]),
        fill, Wv, col_price, col_perp, col_cost, float(min_trade), float(max_gross), float(eq0), i0, i1, log_n, last_ok)

    idx = from_ns(ts[i0:i1] + bar_ns)
    equity = pd.Series(eq[i0:i1], index=idx, name="equity")
    eq_low = pd.Series(lo[i0:i1], index=idx, name="eq_low")
    gross = pd.Series(gr[i0:i1], index=idx, name="gross")
    net = pd.Series(nt[i0:i1], index=idx, name="net")
    by = pd.DataFrame({"pnl_price": p_price, "pnl_funding": p_fund, "pnl_cost": p_cost,
                       "traded": traded, "orders": n_ord}, index=labels)
    st: dict = {}
    if with_stats:
        if len(idx):                                       # start from the money put in, so the first bar counts
            first = pd.DatetimeIndex([idx[0] - pd.Timedelta(bar_ns, unit="ns")])
            st = _stats(pd.concat([pd.Series([float(eq0)], index=first), equity]),
                        pd.concat([pd.Series([float(eq0)], index=first), eq_low]))
        else:
            st = _stats(equity, eq_low)
        years = max(st["years"], 1e-9)
        avg_eq = float(equity.mean()) if len(equity) else eq0
        st.update({
            "orders": int(n_ord.sum()),
            "orders_per_week": float(n_ord.sum() / (years * 52.1775)),
            "turnover_per_year": float(traded.sum() / max(avg_eq, 1e-9) / years),
            "avg_gross": float(gross.mean()), "max_gross": float(gross.max()), "avg_net": float(net.mean()),
            "time_in_market": float((gross > 0.01).mean()),
            "time_at_cap": float((gross >= max_gross * 0.98).mean()),
            "capped_decisions": int(n_capped),
            "pnl_price_x": float(p_price.sum() / eq0), "pnl_funding_x": float(p_fund.sum() / eq0),
            "pnl_cost_x": float(p_cost.sum() / eq0),
            "bust": bool(bust >= 0),
        })
        j = names.index("btc") if "btc" in names else 0
        b = pd.Series(g["close"][i0:i1, j], index=idx).dropna()
        if len(b) > 2:
            bs = _stats(b / b.iloc[0], None)
            st["btc_cagr"], st["btc_mdd"] = bs["cagr"], bs["mdd"]
    od = None
    if orders:
        od = pd.DataFrame({"t": from_ns(ts[o_i]), "instrument": np.array(labels, dtype=object)[o_j], "share": o_s,
                           "carried_in": carried_in & (o_i == i0)})
    return Result(equity, eq_low, gross, net, st, by, od)
