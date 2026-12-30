"""Buy right after an expensive funding settlement (longs who stepped out to avoid paying come back).

Account test of the one funding cell that looked alive in both periods. Coin c is bought for `hold`
minutes after a settlement whose just-paid rate was above `thr`; 1/7 of the account per coin.
"""
from common import *
from lab.engine import simulate
from lab.metrics import stats
from lab.score import log_sweep
from itertools import product

c = ctx()
f = c.funding()[MAJORS]
f = f[f.index >= START - pd.Timedelta("10D")]
rows = []
for thr, hold in product((2, 3, 5, 10), (15, 60, 240, 420)):
    sig = (f > thr * 1e-4).astype(float) / 7.0
    on = sig.sum(axis=1) > 0
    entry = sig[on]
    exit_t = entry.index + pd.Timedelta(minutes=hold)
    exit_t = exit_t[exit_t <= c.end]
    W = pd.concat([entry, pd.DataFrame(0.0, index=exit_t, columns=MAJORS)])
    W = W[~W.index.duplicated(keep="first")].sort_index()     # a new entry wins over an exit at the same time
    r = simulate(W, c, start=START)
    st = r.stats
    d, q = stats(r.equity[r.equity.index < SPLIT]), stats(r.equity[r.equity.index >= SPLIT])
    rows.append({"thr_bp": thr, "hold_min": hold, "cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"],
                 "sharpe": st["sharpe"], "disc_sharpe": d["sharpe"], "conf_cagr": q["cagr"], "conf_sharpe": q["sharpe"],
                 "cost2_cagr": simulate(W, c, start=START, cost_mult=2.0).stats["cagr"],
                 "late15_cagr": simulate(W, c, start=START, delay=4).stats["cagr"]})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s11_after_funding.csv", index=False)
log_sweep("intraday_clock", "buy_after_expensive_funding", T,
          what="long a major for 15..420 min after a settlement with funding above 2/3/5/10 bp")
print(T.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
