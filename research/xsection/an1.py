"""Deeper look at the ensembles: legs, coins, years, what BTC and the plain trend book explain."""
import sys
from common import *
from signals import *
from lab.run import load_strategy

low_priority()
d = D()
coins = list(d.c.columns)

tp = load_strategy("strategies/_baselines/trend_plain.py").make_weights(d.ctx)
trend = run(d, tp).daily().pct_change().dropna()
btc = d.c["btc"][d.c.index.hour == 0].pct_change().dropna()


def regress(r, factors: dict):
    X = pd.concat(factors, axis=1).reindex(r.index).fillna(0.0)
    A = np.column_stack([np.ones(len(r)), X.to_numpy()])
    y = r.to_numpy()
    coef = np.linalg.lstsq(A, y, rcond=None)[0]
    e = y - A @ coef
    cov = np.linalg.inv(A.T @ A) * (e @ e / (len(y) - A.shape[1]))
    t = coef / np.sqrt(np.diag(cov))
    return (f"alpha/yr {coef[0]*365:+.3f} (t {t[0]:.2f}) "
            + " ".join(f"b_{k} {coef[i+1]:+.2f}" for i, k in enumerate(factors))
            + f" corr " + " ".join(f"{k}={np.corrcoef(y, X[k])[0,1]:+.2f}" for k in factors))


res_all = {}
for name, fn in (("carry", w_carry), ("resid", w_resid), ("mom", w_mom)):
    for K, hold in ((6, "1d"),):
        w = tranche(fn(d), K)
        r = run(d, w)
        res_all[name] = r
        print(f"== {name} hold {hold}: {line(r)}")
        print(f"   pnl price {r.stats['pnl_price_x']:+.2f}x funding {r.stats['pnl_funding_x']:+.2f}x cost {r.stats['pnl_cost_x']:+.2f}x")
        for k, kw in (("cost2", {"cost_mult": 2.0}), ("late15m", {"delay": 4}), ("late1h", {"delay": 13})):
            print(f"   {k:7s} {line(run(d, w, **kw))}")
        lr = run(d, w.clip(lower=0))
        sr = run(d, w.clip(upper=0))
        print(f"   LONG leg  {line(lr)}")
        print(f"   SHORT leg {line(sr)}")
        ew = d.c.notna().astype(float).div(d.c.notna().sum(axis=1), axis=0) * 0.5
        er = run(d, ew).daily().pct_change()
        print(f"   long leg minus equal basket (0.5): mean/yr {(lr.daily().pct_change()-er).mean()*365:+.3f}"
              f"   short leg plus basket: {(sr.daily().pct_change()+er).mean()*365:+.3f}")
        rr = r.daily().pct_change().dropna()
        print("   vs BTC:        ", regress(rr, {"btc": btc}))
        print("   vs BTC+trend:  ", regress(rr, {"btc": btc, "trend": trend}))
        bi = r.by_instrument
        tot = bi.pnl_price + bi.pnl_funding + bi.pnl_cost
        print("   pnl by coin (x start): " + " ".join(f"{i}:{v/100000:+.2f}" for i, v in tot.items()))
        out = []
        for x in coins:
            cols = [y for y in coins if y != x]
            if x == "btc" and name == "resid":
                cols_fn = coins
                ww = tranche(fn(d, cols=coins), K).drop(columns="btc")
            else:
                ww = tranche(fn(d, cols=cols), K)
            q = run(d, ww)
            out.append(f"-{x}: cagr {q.stats['cagr']:+.3f} sh {q.stats['sharpe']:.2f} cal {q.stats['calmar']:.2f}")
        print("   without one coin: " + " | ".join(out))

m = pd.concat({k: v.daily().pct_change() for k, v in res_all.items()} | {"trend": trend, "btc": btc}, axis=1).dropna()
print("daily correlations\n", m.corr().round(2).to_string())
