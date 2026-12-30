"""Buying after market-wide falls, selling strength in falling regimes, compression breakouts."""
import numpy as np, pandas as pd
from research.volatility.common import *

def hold_after(trig: pd.Series, H: int):
    """1 while a trigger happened within the last H bars (incl. the current one)."""
    return (trig.astype(float).rolling(H, min_periods=1).max() > 0).astype(float)

def eq_book(on: pd.Series, c, total=1.0):
    live = c.notna().astype(float); live = live.div(live.sum(axis=1), axis=0).fillna(0)
    return live.mul(on.reindex(c.index).fillna(0.0) * total, axis=0).iloc[100:]

# ---- 1. capitulation on rolling windows of 4h bars (market = equal weight of the majors)
def capit(freq="4h", win="1d", kind="sig", k=2.5, hold=3, only=None, offset="0h"):
    b = {kk: v[MAJORS] for kk, v in ctx.bars(freq, offset=offset).items()}
    c = b["close"]
    ppd = int(pd.Timedelta("1d") / pd.Timedelta(freq))
    w = int(round(pd.Timedelta(win) / pd.Timedelta(freq)))
    ret = c.pct_change(w, fill_method=None).mean(axis=1)
    if kind == "sig":
        one = c.pct_change(fill_method=None).mean(axis=1)
        sd = one.rolling(30 * ppd, min_periods=15 * ppd).std().shift(w) * np.sqrt(w)
        trig = ret < -k * sd
    else:
        trig = ret < -k
    on = hold_after(trig, hold * ppd)
    if only is not None:
        on = on * only.reindex(on.index, method="ffill").fillna(0)
    return eq_book(on, c)

start = DEV_START
for freq in ("4h",):
    V = {}
    for win in ("1d", "3d", "7d"):
        for k in (1.5, 2.0, 2.5, 3.0):
            for hold in (1, 2, 3, 5):
                V[f"{win}_k{k}_h{hold}"] = capit(freq, win, "sig", k, hold)
    t, _ = sweep("capit_sigma", "market fall of k trailing sigmas over win (4h bars) -> hold 7 majors eq-weight for h days",
                 V, show=False)
    t["win"] = t.variant.str.split("_").str[0]; t["k"] = t.variant.str.split("_").str[1]; t["h"] = t.variant.str.split("_").str[2]
    for g in ("win", "k", "h"):
        print(t.groupby(g)[["cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].mean().round(2).to_string())
    print(t.sort_values("calmar", ascending=False).head(8)[["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].round(2).to_string(index=False))
    V = {}
    for win, ks in (("1d", (0.07, 0.10, 0.13)), ("3d", (0.12, 0.16, 0.20)), ("7d", (0.18, 0.22, 0.28))):
        for k in ks:
            for hold in (1, 2, 3, 5):
                V[f"{win}_k{k}_h{hold}"] = capit(freq, win, "abs", k, hold)
    t, _ = sweep("capit_abs", "market fall of k percent over win (4h bars) -> hold 7 majors eq-weight for h days", V, show=False)
    print(t.sort_values("calmar", ascending=False).head(8)[["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].round(2).to_string(index=False))
    print(t[["cagr", "mddib", "calmar", "sharpe"]].mean().round(2).to_dict(), (t.cagr > 0).mean())

# ---- 2. selling strength in a falling regime (daily)
d = daily(); c = d["close"]
m = c.pct_change(fill_method=None).mean(axis=1)
idx_ = (1 + m.fillna(0)).cumprod()
V = {}
for ma in (50, 100, 200):
    down = c["btc"] < c["btc"].rolling(ma).mean()
    for win in (1, 3, 7):
        ret = c.pct_change(win, fill_method=None).mean(axis=1)
        sd = m.rolling(30, min_periods=15).std().shift(win) * np.sqrt(win)
        for k in (0.5, 1.0, 2.0):
            for hold in (1, 3, 5):
                on = hold_after((ret > k * sd) & down, hold) * down
                V[f"ma{ma}_w{win}_k{k}_h{hold}"] = -eq_book(on, c, 0.5)
    V[f"ma{ma}_always_short"] = -eq_book(down.astype(float), c, 0.5)
t, _ = sweep("sell_strength", "falling regime (BTC under N-day mean): market up k sigma over w days -> short 0.5 majors for h days", V, show=False)
print(t[["cagr", "mddib", "calmar", "sharpe"]].mean().round(2).to_dict(), "share+", round((t.cagr > 0).mean(), 2))
print(t.sort_values("sharpe", ascending=False).head(6)[["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].round(2).to_string(index=False))
print(t[t.variant.str.endswith("always_short")][["variant", "cagr", "mddib", "calmar", "sharpe"]].round(2).to_string(index=False))

# ---- 3. breakouts from compression (daily and 4h), per coin
def compress(freq="1d", n=20, q=0.25, brk=20, exit_n=10, side="both", mode="compressed", vt=0.5):
    b = {kk: v[MAJORS] for kk, v in ctx.bars(freq).items()}
    c, h, l = b["close"], b["high"], b["low"]
    ppd = int(pd.Timedelta("1d") / pd.Timedelta(freq))
    width = c.rolling(n).std() / c.rolling(n).mean()
    wp = width.rolling(365 * ppd, min_periods=120 * ppd).rank(pct=True)
    tight = (wp.shift(1).rolling(n // 2, min_periods=1).min() < q) if mode == "compressed" else (wp.shift(1).rolling(n // 2, min_periods=1).min() >= q)
    hh = h.rolling(brk).max().shift(1); ll = l.rolling(brk).min().shift(1)
    xl = l.rolling(exit_n).min().shift(1); xh = h.rolling(exit_n).max().shift(1)
    up = pd.DataFrame(np.where((c > hh) & tight, 1.0, np.where(c < xl, 0.0, np.nan)), index=c.index, columns=c.columns).ffill().fillna(0)
    dn = pd.DataFrame(np.where((c < ll) & tight, 1.0, np.where(c > xh, 0.0, np.nan)), index=c.index, columns=c.columns).ffill().fillna(0)
    pos = up if side == "long" else up - dn
    vol = np.log(c).diff().rolling(30 * ppd, min_periods=15 * ppd).std() * np.sqrt(365 * ppd)
    w = pos * (vt / vol) / len(MAJORS)
    return w.clip(-0.5, 0.5).where(c.notna()).fillna(0.0).loc["2020-09-25":]

V = {}
for freq, n, brks in (("1d", 20, (10, 20, 40)), ("4h", 30, (30, 60, 120))):
    for brk in brks:
        for q in (0.15, 0.3, 0.5):
            for side in ("both", "long"):
                V[f"{freq}_b{brk}_q{q}_{side}"] = compress(freq, n, q, brk, max(2, brk // 2), side)
        for side in ("both", "long"):
            V[f"{freq}_b{brk}_nofilter_{side}"] = compress(freq, n, 1.01, brk, max(2, brk // 2), side)
            V[f"{freq}_b{brk}_wide_{side}"] = compress(freq, n, 0.5, brk, max(2, brk // 2), side, mode="wide")
t, _ = sweep("compression_breakout", "per coin: n-bar high/low breakout only after a tight Bollinger width (trailing pct < q); exit half-channel", V, show=False)
t["f"] = t.variant.str.split("_").str[2].str[0:6]; t["fr"] = t.variant.str.split("_").str[0]; t["s"] = t.variant.str.split("_").str[3]
print(t.groupby(["fr", "f"])[["cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].mean().round(2).to_string())
print(t.sort_values("calmar", ascending=False).head(8)[["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].round(2).to_string(index=False))
