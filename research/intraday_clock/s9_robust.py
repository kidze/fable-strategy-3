"""Stress of the two entries: later fills, exchange minimum orders, each coin, best year, weekends,
both periods, relation to the plain trend book, and the official size (worst in-bar drop 25%)."""
from common import *
import importlib.util
from lab.engine import simulate
from lab.metrics import stats, bootstrap_dd
from lab.score import halves
from lab.tools import size_for_drop

c = ctx()


def load(p):
    spec = importlib.util.spec_from_file_location(Path(p).stem, ROOT / p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


S = dict(start=START)
trend = simulate(load("strategies/_baselines/trend_plain.py").make_weights(c), c, **S).daily().pct_change()


def line(st):
    return f"cagr {st['cagr']*100:+6.1f}% mdd {st['mdd']*100:+6.1f}% calmar {st['calmar']:.2f} sharpe {st['sharpe']:.2f}"


for name in ("primary", "alt1"):
    W = load(f"strategies/intraday_clock/{name}.py").make_weights(c)
    r = simulate(W, c, **S)
    print(f"\n==== {name}: {line(r.stats)} turnover/yr {r.stats['turnover_per_year']:.0f} max gross {r.stats['max_gross']:.2f}")
    for dl, lab_ in ((4, "fill 20 min late-ish (delay 4)"), (13, "1 h late"), (49, "4 h late"), (145, "12 h late")):
        print(f"  {lab_:30s} {line(simulate(W, c, delay=dl, **S).stats)}")
    print(f"  {'min order 5% of account':30s} {line(simulate(W, c, min_trade=0.05, **S).stats)}")
    print(f"  {'costs x3':30s} {line(simulate(W, c, cost_mult=3.0, **S).stats)}")
    print(f"  {'no funding':30s} {line(simulate(W, c, funding_on=False, **S).stats)}")
    for lab_, a, b in (("2020-10..2022", START, SPLIT), ("2023..2025", SPLIT, None)):
        print(f"  {lab_:30s} {line(simulate(W, c, start=a, end=b).stats)}")
    print("  halves:", {k: {m: round(v, 2) for m, v in d.items()} for k, d in halves(r).items()})
    by = r.by_instrument
    pnl = (by.pnl_price + by.pnl_funding + by.pnl_cost) / 1e5
    print("  P&L by coin (x start equity):", pnl.round(2).to_dict())
    one = {x: simulate(W[[x]] * 7, c, **S).stats for x in MAJORS}
    print("  coin alone at full account: cagr/calmar",
          {x: (round(v["cagr"], 2), round(v["calmar"], 2)) for x, v in one.items()})
    best = pnl.idxmax()
    print(f"  without {best}: {line(simulate(W.drop(columns=best), c, **S).stats)}")
    d = r.daily()
    rets = d.pct_change().dropna()
    y = rets.groupby(rets.index.year).apply(lambda x: (1 + x).prod() - 1)
    keep = rets[rets.index.year != y.idxmax()]
    print("  by year", y.round(3).to_dict(), "| without best year:", line(stats((1 + keep).cumprod())))
    wk = (1 + rets).resample("W-WED").prod() - 1
    wk = wk[wk != 0]
    print(f"  traded weekends {len(wk)}, share up {(wk > 0).mean():.2f}, mean {wk.mean()*100:.2f}%, median "
          f"{wk.median()*100:.2f}%, worst {wk.min()*100:.1f}%, total without 10 best "
          f"{((1 + wk.sort_values().iloc[:-10]).prod() - 1)*100:+.0f}% vs all {((1 + wk).prod() - 1)*100:+.0f}%")
    j = pd.concat([rets, trend], axis=1).dropna()
    print(f"  daily correlation with plain trend book: {j.corr().iloc[0, 1]:.2f}")
    k, st = size_for_drop(lambda s: simulate(W, c, scale=s, **S).stats, target=0.25)
    print(f"  official size: scale {k:.2f} -> {line(st)} in-bar {st['mdd_intrabar']*100:+.1f}%")
    bd = bootstrap_dd(rets, n_paths=800)
    print("  bootstrap:", {k_: round(v, 2) for k_, v in bd.items()})
    sr = r.stats["sharpe"]
    for f in (0.45, 0.25):
        print(f"  Sharpe x {f} = {sr*f:.2f}")
    if name == "primary":
        r.daily().to_frame("equity").to_parquet(OUT / "primary_daily.parquet")
