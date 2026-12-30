"""ml_combo helpers: trailing features, strictly walk-forward fits, market-neutral book. No files, no caches."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from lab.config import MAJORS
from lab.tools import tradable

NAMES9 = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb", "hype", "fartcoin"]
GROUPS = {
    "reversal": ["r1", "r3"],
    "trend": ["r7", "r14", "r30", "r90", "r180", "r365"],
    "risk": ["vol30", "volratio", "max30"],
    "highs": ["high90", "high365"],
    "liquidity": ["logdv", "dvratio", "amihud", "age"],
    "funding": ["f3", "f30", "fchg"],
    "market": ["beta", "s_btc", "s_breadth", "s_mkt", "i_r30", "i_r3", "i_vol", "i_f30"],
}
FEATS = [f for g in GROUPS.values() for f in g]
SIGNS = {"r1": -1, "r3": -1, "r7": 1, "r14": 1, "r30": 1, "r90": 1, "r180": 1, "r365": 1, "vol30": -1,
         "max30": -1, "high90": 1, "high365": 1, "logdv": -1, "amihud": 1, "f3": -1, "f30": -1, "fchg": -1,
         "beta": -1}
FIRST = "2021-01-01"


def daily_data(w):
    c = w.close("1d")
    idx = c.index
    dv = w.traded_dollars("1h").resample("1D", label="right", closed="right").sum(min_count=1).reindex(idx)
    fund = w.funding().resample("1D", label="right", closed="right").sum(min_count=1).reindex(idx)
    ok = tradable(w).reindex(idx, method="ffill").fillna(False).astype(bool) & c.notna() & (dv > 0)
    return c, dv, fund, ok


def features(w, vol_days: int = 30):
    """X [days, coins, features] from data known at each day end; every column uses trailing windows only."""
    c, dv, fund, ok = daily_data(w)
    lr = np.log(c).diff()
    vol = lr.rolling(vol_days, min_periods=max(10, vol_days // 2)).std()
    mr = lambda n, mp: lr.rolling(n, min_periods=mp).std()
    raw = {}
    for n in (1, 3, 7, 14, 30, 90, 180, 365):
        raw[f"r{n}"] = (c / c.shift(n) - 1.0) / (vol * np.sqrt(n))
    raw["vol30"] = vol
    raw["volratio"] = mr(7, 5) / mr(90, 30)
    raw["max30"] = lr.rolling(30, min_periods=15).max()
    raw["high90"] = c / c.rolling(90, min_periods=30).max() - 1.0
    raw["high365"] = c / c.rolling(365, min_periods=30).max() - 1.0
    dv30 = dv.rolling(30, min_periods=15).median()
    raw["logdv"] = np.log(dv30.where(dv30 > 0))
    raw["dvratio"] = dv.rolling(7, min_periods=4).mean() / dv.rolling(90, min_periods=30).mean()
    raw["amihud"] = (lr.abs() / dv.where(dv > 0)).rolling(30, min_periods=15).mean()
    raw["age"] = c.notna().cumsum().where(c.notna()).astype(float)
    raw["f3"] = fund.rolling(3, min_periods=2).mean()
    raw["f30"] = fund.rolling(30, min_periods=15).mean()
    raw["fchg"] = raw["f3"] - raw["f30"]
    b = lr["btc"]
    cov = lr.rolling(90, min_periods=30).cov(b)
    raw["beta"] = cov.div(b.rolling(90, min_periods=30).var(), axis=0)

    T, N = c.shape
    X = np.zeros((T, N, len(FEATS)), dtype=np.float32)
    okv = ok.to_numpy()

    def ranked(df):
        r = df.where(ok).replace([np.inf, -np.inf], np.nan).round(10).rank(axis=1, method="average")
        n = r.count(axis=1)
        return ((r.sub(0.5)).div(n.where(n > 0), axis=0) - 0.5).fillna(0.0).to_numpy(np.float32)

    for k, f in enumerate(FEATS):
        if f in raw:
            X[:, :, k] = ranked(raw[f])
    btc = c["btc"]
    s_btc = np.sign(btc / btc.rolling(200, min_periods=60).mean() - 1.0).fillna(0.0).to_numpy()
    above = (c > c.rolling(50, min_periods=30).mean()).where(ok)
    s_breadth = (above.astype(float).mean(axis=1) - 0.5).fillna(0.0).to_numpy()
    mkt = (c / c.shift(30) - 1.0).where(ok).median(axis=1).clip(-1, 1).fillna(0.0).to_numpy()
    for name, s in (("s_btc", s_btc), ("s_breadth", s_breadth), ("s_mkt", mkt)):
        X[:, :, FEATS.index(name)] = (s[:, None] * okv).astype(np.float32)
    for name, base in (("i_r30", "r30"), ("i_r3", "r3"), ("i_vol", "vol30"), ("i_f30", "f30")):
        X[:, :, FEATS.index(name)] = X[:, :, FEATS.index(base)] * s_btc[:, None].astype(np.float32)
    return {"c": c, "dv": dv, "fund": fund, "ok": ok, "vol": vol * np.sqrt(365.0), "X": X}


def labels(d, h: int, kind: str):
    """Next h days' cross-sectional return (NaN where not yet known). A coin that dies inside h is paid its
    last close. Only rows at least 2h days old are ever fitted on."""
    c, ok = d["c"], d["ok"]
    fwd = c.ffill(limit=h).shift(-h) / c - 1.0
    fwd = fwd.where(ok)
    if kind == "rank":
        r = fwd.round(10).rank(axis=1, method="average")
        n = r.count(axis=1)
        y = (r.sub(0.5)).div(n.where(n > 0), axis=0) - 0.5
    else:
        y = fwd.sub(fwd.mean(axis=1), axis=0) / (d["vol"].clip(lower=0.3) * np.sqrt(h / 365.0))
        y = y.clip(-3, 3)
    return y.to_numpy(np.float64)


def quarters(index, first: str = FIRST):
    start = pd.Timestamp(first, tz="UTC")
    return [q for q in pd.date_range(start, index[-1], freq="QS")]


def fit_one(kind: str, par, A: np.ndarray, y: np.ndarray):
    """Returns (predict function, importance vector)."""
    if kind == "ridge":
        am, ym = A.mean(axis=0), y.mean()
        Z = A - am
        G = Z.T @ Z
        G[np.diag_indices_from(G)] += par * len(y) / 12.0
        beta = np.linalg.solve(G, Z.T @ (y - ym))
        return (lambda Q: (Q - am) @ beta), beta.copy()
    depth, leaf = par
    m = RandomForestRegressor(n_estimators=80, max_depth=int(depth), min_samples_leaf=max(20, int(leaf * min(len(y), 20000))),
                              max_features=0.33, max_samples=min(len(y), 20000), random_state=7, n_jobs=4)
    m.fit(A, y)
    return (lambda Q: m.predict(Q)), m.feature_importances_


def walk_forward(X, ok, Y, index, kind, par, h: int, window=None, first: str = FIRST, cols=None, model=None):
    """Forecasts [days, coins] made by models fitted each quarter on rows whose labels were complete before it."""
    okv = np.asarray(ok, dtype=bool)
    T, N = okv.shape
    cols = list(range(X.shape[2])) if cols is None else cols
    pred = np.full((T, N), np.nan)
    imps = []
    days = index
    qs = quarters(days, first)
    fit = model or fit_one
    for i, q in enumerate(qs):
        lo = days.searchsorted(q)
        hi = days.searchsorted(qs[i + 1]) if i + 1 < len(qs) else T
        if hi <= lo:
            continue
        end = days.searchsorted(q - pd.Timedelta(days=2 * h), side="right")
        beg = 0 if window is None else days.searchsorted(q - pd.Timedelta(days=2 * h + window))
        mask = okv[beg:end] & np.isfinite(Y[beg:end])
        if mask.sum() < 500:
            continue
        A = X[beg:end][mask][:, cols].astype(np.float64)
        f, imp = fit(kind, par, A, Y[beg:end][mask])
        now = okv[lo:hi]
        if now.sum() == 0:
            continue
        block = np.full((hi - lo, N), np.nan)
        block[now] = f(X[lo:hi][now][:, cols].astype(np.float64))
        pred[lo:hi] = block
        imps.append((str(q.date()), np.asarray(imp, dtype=float)))
    return pred, imps


def standardise(pred):
    """Cross-sectional rank of a forecast, so two models can be averaged."""
    df = pd.DataFrame(pred).round(10)
    r = df.rank(axis=1, method="average")
    n = r.count(axis=1)
    return ((r.sub(0.5)).div(n.where(n > 0), axis=0) - 0.5).to_numpy()


def book(score, d, shape: str = "rank", smooth: int = 5, cap: float = 0.05, subset: str = "all"):
    """Dollar-neutral book: half long, half short, weight ~ score / vol, per-coin cap, k-day tranches."""
    c, ok, vol = d["c"], d["ok"], d["vol"]
    s = pd.DataFrame(score, index=c.index, columns=c.columns).where(ok)
    if subset == "majors":
        s = s[[k for k in s.columns if k in MAJORS]].reindex(columns=c.columns)
        cap, minn = 5 * cap, 4
    else:
        minn = 10
        if subset == "outside":
            s[[k for k in NAMES9 if k in s.columns]] = np.nan
    r = s.round(10).rank(axis=1, method="average")
    n = r.count(axis=1)
    pct = (r.sub(0.5)).div(n.where(n > 0), axis=0)
    if shape == "tails":
        x = (pct > 0.8).astype(float) - (pct < 0.2).astype(float)
    else:
        x = pct - 0.5
    x = x.where(s.notna() & (n >= minn).to_numpy()[:, None], 0.0).fillna(0.0)
    x = (x / vol.clip(lower=0.3)).fillna(0.0)
    lng, sht = x.clip(lower=0.0), (-x).clip(lower=0.0)
    W = 0.5 * lng.div(lng.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0) \
        - 0.5 * sht.div(sht.sum(axis=1).replace(0.0, np.nan), axis=0).fillna(0.0)
    W = W.clip(-cap, cap)
    W = W.rolling(int(smooth), min_periods=1).mean()
    return W.where(ok, 0.0)                       # gate what is HELD: a coin that stops being tradable is closed


# ---------------------------------------------------------------- universe B: the seven majors, richer features
MGROUPS = {
    "price": ["r1", "r7", "r30", "r90", "r180", "high90", "volratio", "vol30"],
    "funding": ["f3", "f30"],
    "positioning": ["ls", "toppos", "oichg", "taker", "premium"],
    "onchain": ["mvrv", "fng", "dvol"],
    "macro": ["dgs2", "vix", "dollar", "netliq", "spx", "nfci"],
    "market": ["btc_trend", "breadth"],
}
MFEATS = [f for g in MGROUPS.values() for f in g]
MSIGNS = {"r7": 1, "r30": 1, "r90": 1, "r180": 1, "high90": 1, "f3": -1, "f30": -1, "ls": -1, "toppos": 1,
          "oichg": -1, "mvrv": -1, "dgs2": -1, "vix": -1, "dollar": -1, "netliq": 1, "spx": 1, "btc_trend": 1,
          "breadth": 1}


def _trail_z(x, n: int = 365, mp: int = 90):
    m, s = x.rolling(n, min_periods=mp).mean(), x.rolling(n, min_periods=mp).std()
    return ((x - m) / s.where(s > 0)).clip(-3, 3)


def majors_features(ctx):
    c = ctx.close("1d")[MAJORS]
    idx = c.index
    dv = ctx.traded_dollars("1h")[MAJORS].resample("1D", label="right", closed="right").sum(min_count=1).reindex(idx)
    fund = ctx.funding()[MAJORS].resample("1D", label="right", closed="right").sum(min_count=1).reindex(idx)
    ok = tradable(ctx)[MAJORS].reindex(idx, method="ffill").fillna(False).astype(bool) & c.notna()
    lr = np.log(c).diff()
    vol = lr.rolling(30, min_periods=15).std()
    per = {}
    for n in (1, 7, 30, 90, 180):
        per[f"r{n}"] = ((c / c.shift(n) - 1.0) / (vol * np.sqrt(n))).clip(-3, 3)
    per["high90"] = _trail_z(c / c.rolling(90, min_periods=30).max() - 1.0)
    per["volratio"] = _trail_z(lr.rolling(7, min_periods=5).std() / lr.rolling(90, min_periods=30).std())
    per["vol30"] = _trail_z(vol)
    per["f3"] = _trail_z(fund.rolling(3, min_periods=2).mean())
    per["f30"] = _trail_z(fund.rolling(30, min_periods=15).mean())
    pos = {k: pd.DataFrame(np.nan, index=idx, columns=MAJORS) for k in ("ls", "toppos", "oichg", "taker", "premium")}
    for coin in MAJORS:
        m = ctx.ext("deriv", f"metrics_{coin}_1h").sort_values("ts", kind="stable")
        m = m[m["suspect"] != 1.0]
        day = m[["ls_acct_ratio", "top_pos_ratio", "oi_contracts", "taker_ls_vol_ratio"]].resample(
            "1D", label="right", closed="right").mean().reindex(idx)
        pos["ls"][coin] = np.log(day["ls_acct_ratio"].where(day["ls_acct_ratio"] > 0))
        pos["toppos"][coin] = np.log(day["top_pos_ratio"].where(day["top_pos_ratio"] > 0))
        oi = day["oi_contracts"].where(day["oi_contracts"] > 0)
        pos["oichg"][coin] = np.log(oi).diff(7)
        pos["taker"][coin] = day["taker_ls_vol_ratio"].rolling(7, min_periods=4).mean()
        p = ctx.ext("deriv", f"premium_{coin}_1h")["close"]
        pos["premium"][coin] = p.resample("1D", label="right", closed="right").mean().reindex(idx).rolling(3, min_periods=2).mean()
    for k, v in pos.items():
        per[k] = _trail_z(v, 180, 60)

    on = lambda pack, s, col="value": ctx.ext_on(pack, s, idx, col=col, max_age="30D").astype(float)
    one = {}
    one["mvrv"] = _trail_z(on("onchain", "cm_btc_daily", "cap_mvrv_cur"))
    one["fng"] = (on("onchain", "fear_greed") - 50.0) / 25.0
    one["dvol"] = _trail_z(on("onchain", "dvol_btc_1h", "close").diff(7))
    one["dgs2"] = _trail_z(on("macro", "dgs2").diff(30))
    one["vix"] = _trail_z(on("macro", "vixcls"))
    one["dollar"] = _trail_z(on("macro", "dtwexbgs").diff(30))
    liq = on("macro", "walcl") / 1000.0 - on("macro", "wtregen") / 1000.0 - on("macro", "rrpontsyd")
    one["netliq"] = _trail_z(liq.diff(56))
    spx = on("macro", "sp500")
    one["spx"] = _trail_z(spx / spx.rolling(70, min_periods=30).mean() - 1.0)
    one["nfci"] = _trail_z(on("macro", "nfci"))
    one["btc_trend"] = np.sign(c["btc"] / c["btc"].rolling(200, min_periods=60).mean() - 1.0)
    one["breadth"] = (c > c.rolling(50, min_periods=30).mean()).astype(float).mean(axis=1) - 0.5

    T, N = c.shape
    X = np.zeros((T, N, len(MFEATS)), dtype=np.float32)
    for k, f in enumerate(MFEATS):
        v = per[f].to_numpy() if f in per else np.repeat(one[f].to_numpy()[:, None], N, axis=1)
        X[:, :, k] = np.nan_to_num(np.asarray(v, dtype=np.float64), nan=0.0, posinf=3.0, neginf=-3.0).round(8)
    return {"c": c, "dv": dv, "fund": fund, "ok": ok, "vol": vol * np.sqrt(365.0), "X": X}


def majors_labels(d, h: int):
    c, ok = d["c"], d["ok"]
    y = (c.shift(-h) / c - 1.0) / (d["vol"].clip(lower=0.3) * np.sqrt(h / 365.0))
    return y.where(ok).clip(-3, 3).to_numpy(np.float64)


def majors_book(score, d, scale_by, mode: str = "ls", smooth: int = 5, cap: float = 0.20):
    """Time-series book: each coin long or short by its own forecast (in units of the trailing size of the
    forecasts), equal risk, 1/7 of the account at most per unit, capped, k-day tranches."""
    c, ok, vol = d["c"], d["ok"], d["vol"]
    s = pd.DataFrame(score, index=c.index, columns=c.columns)
    if scale_by == "trail":
        ref = s.abs().mean(axis=1).expanding(min_periods=30).mean()
        x = s.div(ref.where(ref > 0), axis=0)
    else:
        x = s / scale_by
    x = x.clip(-2, 2).fillna(0.0) / 2.0
    if mode == "lf":
        x = x.clip(lower=0.0)
    W = (x * (0.6 / vol.clip(lower=0.3)).clip(upper=1.5) * (2.0 / len(c.columns))).fillna(0.0).clip(-cap, cap)
    W = W.rolling(int(smooth), min_periods=1).mean()
    return W.where(ok, 0.0)
