"""Stress and audit of the three entries: late orders, legs, coins, sizes, small account, market footprint,
what BTC and the plain trend book explain, the months before the window, and the un-trimmed settings."""
import json
from common import *
from signals import *
from lab.run import load_strategy
from lab.metrics import bootstrap_dd
from lab.tools import size_for_drop

low_priority()
d = D()
c = d.c
coins = list(c.columns)
mods = {n: load_strategy(f"strategies/xsection/{n}.py") for n in ("primary", "alt1", "alt2")}
W = {n: m.make_weights(d.ctx) for n, m in mods.items()}
ew = c.notna().astype(float).div(c.notna().sum(axis=1), axis=0)
trend = w_trend_btc(d)

# the research signals must be the same thing as the strategy files
chk = tranche((w_carry(d) + w_resid(d)) / 2, 6).loc[W["primary"].index]
print("signals == primary file: max diff", float((chk - W["primary"]).abs().max().max()))


def build(n, cols=coins, full=False):
    """An entry rebuilt on a subset of coins, or with every lookback of the sweeps instead of the trimmed set."""
    kc = dict(days=(1, 3, 7, 14, 30, 60)) if full else {}
    kr = dict(looks=(3, 7, 14, 30, 60, 90)) if full else {}
    if n == "alt2":
        w = w_resid(d, cols=cols, **kr)
    else:
        w = (w_carry(d, cols=cols, **kc) + w_resid(d, cols=cols, **kr)) / 2
        if n == "alt1":
            e = c[list(cols)].notna().astype(float)
            w = w + e.div(e.sum(axis=1), axis=0).mul(0.5 * trend.clip(lower=0), axis=0)
    return tranche(w, 6).iloc[200:]


rob = []


def note(n, test, res, **extra):
    r = {"entry": n, "test": test}
    r.update(row(res))
    r.update(extra)
    rob.append(r)
    return res


tp = load_strategy("strategies/_baselines/trend_plain.py").make_weights(d.ctx)
tr_d = run(d, tp).daily().pct_change().dropna()
btc_d = c["btc"][c.index.hour == 0].pct_change().dropna()
curves = {}
for n, w in W.items():
    print(f"\n===== {n}")
    base = note(n, "base", run(d, w))
    curves[n] = base.daily().pct_change().dropna()
    for lab_, dl in (("late15m", 4), ("late1h", 13), ("late4h", 49), ("late1d", 289)):
        r = note(n, lab_, run(d, w, delay=dl))
        print(f"  {lab_:8s} cagr {r.stats['cagr']:+.3f} cal {r.stats['calmar']:.2f} sh {r.stats['sharpe']:.2f}")
    for lab_, ww in (("long_leg", w.clip(lower=0)), ("short_leg", w.clip(upper=0))):
        r = note(n, lab_, run(d, ww))
        print(f"  {lab_:9s} {line(r)}")
    neutral = w
    if n == "alt1":
        twin = tranche(ew.mul(0.5 * trend.clip(lower=0), axis=0), 6).loc[w.index]
        r = note(n, "twin_tilt_only", run(d, twin))
        print(f"  twin (tilt, no ranking) {line(r)}")
    bi = base.by_instrument
    tot = bi.pnl_price + bi.pnl_funding + bi.pnl_cost
    best = tot.idxmax()
    print("  pnl by coin (x start):", " ".join(f"{i}:{v / 1e5:+.2f}" for i, v in tot.items()), "| best:", best)
    out = []
    for x in coins:
        r = note(n, f"without_{x}", run(d, build(n, cols=[y for y in coins if y != x])))
        out.append(f"-{x} {r.stats['cagr']:+.2f}/{r.stats['sharpe']:.2f}")
    print("  without one coin (cagr/sharpe):", " | ".join(out))
    r = note(n, "all_lookbacks", run(d, build(n, full=True)))
    print("  all sweep lookbacks, none trimmed:", line(r))
    r = note(n, "from_2022", simulate(w, d.ctx, start=pd.Timestamp("2022-01-01", tz="UTC")))
    print("  from 2022:", line(r), f"inbar {r.stats['mdd_intrabar']:.2f}")
    r = note(n, "before_window_2020H1", simulate(w, d.ctx, start=pd.Timestamp("2020-02-15", tz="UTC"),
                                                 end=pd.Timestamp("2020-10-01", tz="UTC")))
    print(f"  2020-02-15..10-01 (unused): total {r.stats['total_return']:+.3f} mdd {r.stats['mdd']:.2f} sh {r.stats['sharpe']:.2f}")
    r = note(n, "min_order_5pct", simulate(w, d.ctx, start=DEV_START, min_trade=0.05))
    print(f"  $2k account (min order 5%): cagr {r.stats['cagr']:+.3f} cal {r.stats['calmar']:.2f} sh {r.stats['sharpe']:.2f} ord/wk {r.stats['orders_per_week']:.0f}")
    r = note(n, "min_order_2pct", simulate(w, d.ctx, start=DEV_START, min_trade=0.02))
    print(f"  min order 2%: cagr {r.stats['cagr']:+.3f} cal {r.stats['calmar']:.2f} ord/wk {r.stats['orders_per_week']:.0f} turnover/yr {r.stats['turnover_per_year']:.0f}")
    print(f"  turnover/yr base {base.stats['turnover_per_year']:.0f}")
    sizes = {}
    for tgt in (0.20, 0.25, 0.35):
        s, st = size_for_drop(lambda sc: simulate(w, d.ctx, start=DEV_START, scale=sc).stats, target=tgt)
        sizes[tgt] = (round(float(s), 3), round(st["cagr"], 3), round(st["mdd"], 3), round(st["sharpe"], 2))
    print("  size for harsh drop 20/25/35 -> (scale, cagr, mdd, sharpe):", sizes)
    s25 = sizes[0.25][0]
    off = note(n, "official_size_25", simulate(w, d.ctx, start=DEV_START, scale=s25), scale=s25)
    print(f"  at official size {s25}: {line(off)} avg gross {off.stats['avg_gross']:.2f} max {off.stats['max_gross']:.2f}")
    bd = bootstrap_dd(off.daily().pct_change(), n_paths=1000, horizon_days=365)
    print("  1-year block bootstrap at official size:", {k: round(v, 3) for k, v in bd.items()})
    # order size against the market, $100k account at official size
    dv1h = d.ctx.dollar_volume("1h")[coins]
    ch = (w * s25).diff().abs()
    ch = ch[ch.index >= DEV_START]
    nxt = dv1h.reindex(ch.index + pd.Timedelta("1h"))
    share = (ch * 1e5).to_numpy() / nxt.to_numpy()
    share = share[np.isfinite(share) & (ch.to_numpy() > 0.005)]
    print(f"  order / that hour's traded dollars ($100k): max {share.max():.4%} p99 {np.quantile(share, .99):.4%}")
    rr = curves[n]
    X = pd.concat({"btc": btc_d, "trend": tr_d}, axis=1).reindex(rr.index).fillna(0)
    A = np.column_stack([np.ones(len(rr)), X.to_numpy()])
    coef = np.linalg.lstsq(A, rr.to_numpy(), rcond=None)[0]
    e = rr.to_numpy() - A @ coef
    cov = np.linalg.inv(A.T @ A) * (e @ e / (len(rr) - 3))
    print(f"  vs BTC+plain trend: alpha/yr {coef[0] * 365:+.3f} (t {coef[0] / np.sqrt(cov[0, 0]):.2f}) b_btc {coef[1]:+.2f} "
          f"b_trend {coef[2]:+.2f} corr_btc {np.corrcoef(rr, X.btc)[0, 1]:+.2f} corr_trend {np.corrcoef(rr, X.trend)[0, 1]:+.2f}")
    mm = base.daily().resample("ME").last().pct_change().dropna()
    srt = np.sort(np.log1p(mm.to_numpy()))[::-1]
    print(f"  months: {len(mm)}, up {np.mean(mm > 0):.2f}, share of log growth from best 5 months {srt[:5].sum() / srt.sum():.2f}")

print("\ndaily correlations\n", pd.concat(curves | {"trend": tr_d, "btc": btc_d}, axis=1, sort=True).dropna().corr().round(2).to_string())
pd.DataFrame(rob).to_csv("research/xsection/robustness.csv", index=False)
log_sweep("xsection", "entry_robustness", pd.DataFrame(rob), what="stress runs of the three entries: late, legs, without each coin, untrimmed lookbacks, sizes, minimum order")
