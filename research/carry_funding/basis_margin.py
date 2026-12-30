"""What the model leaves out of a cash-and-carry: the spot-perpetual gap and the short leg's margin.

Run:  python -X utf8 research/carry_funding/basis_margin.py   (needs describe.py's basis file)
The position is approximated by the order's target drifted with the coin's price since the order.
"""
import importlib.util
import sys

import numpy as np
import pandas as pd

from lab.config import MAJORS, ROOT
from lab.data import Ctx
from lab.engine import simulate
from lab.score import DEV_START

sys.path.insert(0, str(ROOT / "research" / "carry_funding"))
from carry_lib import carry_weights, pair_frame  # noqa: E402

ctx = Ctx()
B = pd.read_parquet(ROOT / "scratch" / "carry_funding" / "basis_1h.parquet") / 1e4
bars = ctx.bars("1h")
out = []


def entry_file(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "strategies" / "carry_funding" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.make_weights(ctx)


BOOKS = {
    "alt2 BTC+ETH filtered": entry_file("alt2"),
    "BTC+ETH always on": pair_frame(carry_weights(ctx, coins=["btc", "eth"], days=1, enter=-9, exit_=-99, band=0.2)),
    "7 majors filtered, shared slots": pair_frame(carry_weights(ctx, days=30, enter=0.05, exit_=-0.05, slots=3, band=0.2)),
    "7 majors always on": pair_frame(carry_weights(ctx, days=1, enter=-9, exit_=-99, band=0.2)),
}

for tag, W in BOOKS.items():
    res = simulate(W, ctx, start=DEV_START)
    eq = res.equity.resample("1h", label="right", closed="right").last().dropna()
    idx = eq.index
    coins = [c.split(":")[0] for c in W.columns if c.endswith(":spot")]
    Wp = W[[f"{c}:spot" for c in coins]]
    Wp.columns = coins
    px = bars["close"][coins].reindex(idx)
    hi = bars["high"][coins].reindex(idx)
    # order price per coin: the close at the time of the last order
    sent = Wp.notna()
    op = bars["close"][coins].reindex(Wp.index).where(sent).ffill()
    tw = Wp.ffill().fillna(0.0)
    tw_h = tw.reindex(idx, method="ffill").fillna(0.0).shift(1).fillna(0.0)     # held from the next hour
    op_h = op.reindex(idx, method="ffill").shift(1)
    notional = (tw_h * (px.shift(1) / op_h)).where(tw_h > 0, 0.0).fillna(0.0)
    db = B[coins].reindex(idx).ffill().diff().fillna(0.0)
    gap_pnl = -(notional * db).sum(axis=1)
    lab_r = eq.pct_change().fillna(0.0)
    adj = (1 + lab_r + gap_pnl).cumprod()

    def figures(e):
        d = e.resample("1D", label="right", closed="right").last().dropna()
        r = d.pct_change().dropna()
        yrs = (d.index[-1] - d.index[0]).days / 365.25
        last = d[d.index >= d.index[-1] - pd.Timedelta(days=730)]
        return dict(cagr=(d.iloc[-1] / d.iloc[0]) ** (1 / yrs) - 1, last2y=(last.iloc[-1] / last.iloc[0]) ** 0.5 - 1,
                    mdd=float((e / e.cummax() - 1).min()), sharpe=float(r.mean() / r.std() * np.sqrt(365)))

    a, b = figures(eq / eq.iloc[0]), figures(adj)
    s = res.stats
    # funding and costs per year as a share of the account then: growth without funding, without costs
    nof = simulate(W, ctx, start=DEV_START, funding_on=False).stats
    noc = simulate(W, ctx, start=DEV_START, cost_mult=0.0).stats
    out.append(f"\n== {tag}")
    out.append(f"  lab     : CAGR {a['cagr']:+.2%}  last 2y {a['last2y']:+.2%}  drop {a['mdd']:+.2%}  Sharpe {a['sharpe']:.2f}")
    out.append(f"  with gap: CAGR {b['cagr']:+.2%}  last 2y {b['last2y']:+.2%}  drop {b['mdd']:+.2%}  Sharpe {b['sharpe']:.2f}"
               f"   gap total {gap_pnl.sum():+.3%} of account ({gap_pnl.sum() / s['years']:+.3%}/yr), worst hour {gap_pnl.min():+.2%}, worst day {gap_pnl.resample('1D').sum().min():+.2%}")
    out.append(f"  funding adds {s['cagr'] - nof['cagr']:+.2%}/yr, costs take {noc['cagr'] - s['cagr']:.2%}/yr, price result {s['pnl_price_x']:+.4f}x start;"
               f" orders/wk {s['orders_per_week']:.1f}, gross {s['avg_gross']:.2f}, share of time in a pair {(tw_h.sum(axis=1) > 0).mean():.0%}")
    out.append("  by year, lab: " + " ".join(f"{y}:{v:+.1%}" for y, v in s["by_year"].items()))
    # margin: highest price against the short since the last order, and since the pair was opened
    since_order = (hi / op_h - 1).where(tw_h > 0)
    opened = (tw_h > 0) & ~(tw_h.shift(1) > 0)
    ep = px.shift(1).where(opened).ffill()
    since_open = (hi / ep - 1).where(tw_h > 0)
    out.append("  worst rise against a short leg since the last re-size: "
               + " ".join(f"{c}:{since_order[c].max():+.0%}" for c in coins))
    out.append("  worst rise against a short leg since the pair was opened (what an unattended leg would face): "
               + " ".join(f"{c}:{since_open[c].max():+.0%}" for c in coins))
    # all short legs together against the futures wallet (34% of a 66% notional account)
    loss = (notional * (hi / px.shift(1) - 1)).where(tw_h > 0, 0).sum(axis=1)
    loss_from_order = (tw_h * (hi / op_h - 1)).where(tw_h > 0, 0).sum(axis=1)
    out.append(f"  largest loss of the futures wallet since the last re-size: {loss_from_order.max():.1%} of the account "
               f"(wallet holds 34%); largest single hour {loss.max():.1%}")

p = ROOT / "research" / "carry_funding" / "basis_margin.txt"
p.write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))
