"""Why did the plain trend book do better with orders at 01:05 than at 00:05 UTC?

The book is run with its once-a-day orders filled at every 5-minute offset of the day, and the
difference 00:05 -> 01:05 is split by period, coin, direction of the order and yesterday's move.
"""
from common import *
import importlib.util
from lab.engine import simulate

spec = importlib.util.spec_from_file_location("tp", ROOT / "strategies/_baselines/trend_plain.py")
tp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tp)

c = ctx()
W = tp.make_weights(c)[MAJORS]

# ---- 1. fill time of day: every 30 minutes, plus the first two hours every 5 minutes ----------
delays = sorted(set(range(1, 25)) | set(range(1, 286, 6)) | {285})
rows = []
for d in delays:
    r = {}
    for lab_, s, e in (("all", START, None), ("disc", START, SPLIT), ("conf", SPLIT, None)):
        st = simulate(W, c, delay=d, start=s, end=e).stats
        r.update({f"cagr_{lab_}": st["cagr"], f"calmar_{lab_}": st["calmar"], f"sharpe_{lab_}": st["sharpe"]})
    rows.append({"delay_bars": d, "fill": f"{(d*5)//60:02d}:{(d*5)%60:02d}", **r})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s1_fill_curve.csv", index=False)
print("fill-time curve of the plain trend book (CAGR %):")
show = T[T.delay_bars.isin([1, 3, 6, 12, 13, 19, 49, 97, 145, 193, 241, 285])]
print(show[["fill", "cagr_all", "cagr_disc", "cagr_conf", "sharpe_all"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print("spread over all fill times: all min/med/max",
      np.round([T.cagr_all.min(), T.cagr_all.median(), T.cagr_all.max()], 3))

# ---- 2. the order-level view: -dw * return(00:05 -> fill) -------------------------------------
P = prices("5min")
days = W.index  # decision times = bar close 00:00
dw = W.diff().loc[START:]
prev_day = (P.reindex(days) / P.reindex(days - pd.Timedelta("1D")).to_numpy() - 1.0)
prev_day = prev_day.loc[dw.index]


def leg(a, b):
    pa = P.reindex(dw.index + pd.Timedelta(a)).to_numpy()
    pb = P.reindex(dw.index + pd.Timedelta(b)).to_numpy()
    return pd.DataFrame(pb / pa - 1.0, index=dw.index, columns=MAJORS)


r1 = leg("5min", "65min")
gain = -(dw * r1)          # fraction of equity saved by waiting one hour (positive = later is better)
g_day = gain.sum(axis=1)
print("\nsaved by waiting 00:05 -> 01:05 (price only, per year of the book, % of equity):")
print((g_day.groupby(g_day.index.year).sum() * 100).round(2).to_string())
for lab_, m in (("disc", g_day.index < SPLIT), ("conf", g_day.index >= SPLIT)):
    x = g_day[m]
    trn = dw.abs().sum(axis=1)[m].sum()
    print(f"{lab_}: {x.mean()*365*100:+.2f}%/yr  t={tstat(x):+.2f}  per unit traded {x.sum()/trn*1e4:+.1f} bps"
          f"  days {len(x)}  turnover/yr {trn/len(x)*365:.0f}x")
# without the biggest days
x = g_day.sort_values()
print(f"without 20 best days: {x.iloc[:-20].sum()/len(x)*365*100:+.2f}%/yr ; without 20 best and 20 worst: "
      f"{x.iloc[20:-20].sum()/len(x)*365*100:+.2f}%/yr")

# generic drift / reversal in that hour, independent of the book
b = r1.mean(axis=1)
pm = prev_day.mean(axis=1)
for lab_, m in (("disc", b.index < SPLIT), ("conf", b.index >= SPLIT)):
    up, dn = b[m & (pm > 0)], b[m & (pm <= 0)]
    bm = (np.sign(pm) * b)[m]
    print(f"{lab_}: basket 00:05->01:05 mean {b[m].mean()*1e4:+.1f}bps (t {tstat(b[m]):+.1f}); after up day "
          f"{up.mean()*1e4:+.1f} (t {tstat(up):+.1f}), after down day {dn.mean()*1e4:+.1f} (t {tstat(dn):+.1f}); "
          f"with-yesterday return {bm.mean()*1e4:+.1f} (t {tstat(bm):+.1f})")
buy, sell = r1.where(dw > 0.005).stack(), r1.where(dw < -0.005).stack()
print(f"price move 00:05->01:05 where the book BOUGHT {buy.mean()*1e4:+.1f}bps (n {len(buy)}), "
      f"where it SOLD {sell.mean()*1e4:+.1f}bps (n {len(sell)})")
