"""Check the spot panels against the perpetual panels. Writes verify.txt next to this file.

    python -X utf8 research\\_spot_panels\\verify.py [DIR_WITH_SPOT_PANELS]      (default data/panels)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "panels"
S = Path(sys.argv[1]) if len(sys.argv) > 1 else P
COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb", "hype", "fartcoin"]
OUT = Path(__file__).with_name("verify.txt")


def corr(a, b):
    m = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[m], b[m])[0, 1]) if m.sum() > 100 else np.nan


ts = np.load(P / "ts.npy")
idx = pd.DatetimeIndex(ts.view("datetime64[ns]"))
perp = {k: np.load(P / f"{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close", "volume", "valid")}
spot = {k: np.load(S / f"spot_{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close", "volume", "valid")}
lines = []
for k, a in spot.items():
    assert a.shape == perp[k].shape and a.dtype == np.float64, (k, a.shape, a.dtype)

lines.append("GAP |spot close / perp close - 1| in bps, bars where both are valid; corr of 5-minute returns "
             "spot[t] vs perp[t+lag]")
head = f"{'coin':9s}{'both':>9s}{'median':>9s}{'p99':>9s}{'p99.9':>9s}{'max':>10s}{'lag-1':>9s}{'lag0':>9s}{'lag+1':>9s}"
lines.append(head)
yearly, bad_months, worst, structure = [], [], [], []
for j, c in enumerate(COINS):
    so, sh, sl, sc, sv, sva = (np.array(spot[k][:, j]) for k in ("open", "high", "low", "close", "volume", "valid"))
    pc, pva = np.array(perp["close"][:, j]), np.array(perp["valid"][:, j])
    fin = np.isfinite(sc)
    if not fin.any():
        assert np.isnan(so).all() and np.isnan(sv).all() and (sva == 0).all()
        lines.append(f"{c:9s}  no spot market: all NaN, valid 0")
        continue
    first = int(np.argmax(fin))
    assert np.isfinite(sc[first:]).all() and np.isnan(sc[:first]).all() and (sva[:first] == 0).all()
    hole = (sva == 0) & (np.arange(len(ts)) >= first)
    prevc = np.concatenate([[np.nan], sc[:-1]])
    hole_ok = bool(np.all((so[hole] == sc[hole]) & (sh[hole] == sc[hole]) & (sl[hole] == sc[hole]) & (sv[hole] == 0))
                   and np.all((sc[hole] == prevc[hole]) | ~np.isfinite(prevc[hole])))
    v = sva == 1
    ohlc_bad = int(((sh[v] < np.maximum(so[v], sc[v])) | (sl[v] > np.minimum(so[v], sc[v])) | (sl[v] <= 0)).sum())
    structure.append(f"{c:9s} holes follow the convention: {hole_ok}   bars with high/low inconsistent: {ohlc_bad}")

    both = v & (pva == 1)
    gap = np.abs(sc / pc - 1) * 1e4
    g = gap[both]
    with np.errstate(invalid="ignore", divide="ignore"):
        rs = np.full(len(ts), np.nan)
        rp = np.full(len(ts), np.nan)
        rs[1:] = np.where(v[1:] & v[:-1], sc[1:] / sc[:-1] - 1, np.nan)
        rp[1:] = np.where((pva[1:] == 1) & (pva[:-1] == 1), pc[1:] / pc[:-1] - 1, np.nan)
    lm, l0, lp = corr(rs[1:], rp[:-1]), corr(rs, rp), corr(rs[:-1], rp[1:])
    lines.append(f"{c:9s}{int(both.sum()):9d}{np.median(g):9.2f}{np.percentile(g, 99):9.2f}{np.percentile(g, 99.9):9.2f}"
                 f"{g.max():10.1f}{lm:9.3f}{l0:9.3f}{lp:9.3f}")

    ser = pd.Series(np.where(both, gap, np.nan), index=idx)
    signed = pd.Series(np.where(both, (pc / sc - 1) * 1e4, np.nan), index=idx)
    for y, s in ser.groupby(ser.index.year):
        if s.notna().any():
            q = signed[signed.index.year == y]
            yearly.append(f"{c:9s}{y:6d}{int(s.notna().sum()):9d}{s.median():9.2f}{s.quantile(0.99):9.2f}"
                          f"{q.median():11.2f}{q.min():10.1f}{q.max():10.1f}")
    df = pd.DataFrame({"s": rs, "p": rp, "pm": np.concatenate([[np.nan], rp[:-1]]),
                       "pp": np.concatenate([rp[1:], [np.nan]])}, index=idx)
    for m, d in df.groupby([df.index.year, df.index.month]):
        a, b, e = (corr(d["s"].to_numpy(), d[x].to_numpy()) for x in ("pm", "p", "pp"))
        if np.isfinite(b) and not (b > a and b > e and b > 0.5):
            bad_months.append(f"{c} {m[0]}-{m[1]:02d}: lag-1 {a:.3f} lag0 {b:.3f} lag+1 {e:.3f}")
    top = ser.dropna().sort_values(ascending=False)
    seen: list = []
    for when, val in top.items():
        if when.date() not in seen:
            seen.append(when.date())
            i = idx.get_loc(when)
            worst.append(f"{c:9s} {when}  gap {val:8.1f} bps   spot close {sc[i]:.6g}  perp close {pc[i]:.6g}")
        if len(seen) == 5:
            break
    perp_only = int(((pva == 1) & ~v).sum())
    spot_only = int((v & (pva == 0)).sum())
    structure.append(f"{c:9s} perp bar without spot bar: {perp_only:7d}   spot bar without perp bar: {spot_only:7d}")

lines += ["", "STRUCTURE"] + structure
lines += ["", "BY YEAR: gap bps (abs median, abs p99), then perp/spot - 1 bps (median, min, max)",
          f"{'coin':9s}{'year':>6s}{'bars':>9s}{'median':>9s}{'p99':>9s}{'med basis':>11s}{'min':>10s}{'max':>10s}"]
lines += yearly
lines += ["", "MONTHS where lag 0 is not clearly the best (or below 0.5):"] + (bad_months or ["none"])
lines += ["", "FIVE WIDEST DAYS per coin (widest bar of the day)"] + worst
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[:2 + len(COINS)]))
print("months flagged:", len(bad_months), "| report:", OUT)
