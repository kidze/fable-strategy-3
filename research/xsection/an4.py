"""Family level: walk-forward pick across every sweep, average of everything, and the "plan" numbers."""
import glob
from common import *
from lab.run import load_strategy
from lab.metrics import stats as mstats

low_priority()
single = ["relative_strength", "relative_reversal", "residual_strength", "carry_rank", "relative_volume",
          "low_risk", "near_high", "ratio_trend", "ratio_reversion"]


def load(names):
    out = {}
    for n in names:
        df = pd.read_parquet(f"scratch/xsection/curves_{n}.parquet")
        for col in df.columns:
            out[f"{n}|{col}"] = df[col].dropna()
    return out


def k_for_drop(r, target=0.25):
    lo, hi = 0.01, 20.0
    for _ in range(50):
        k = (lo * hi) ** 0.5
        eq = (1 + k * r).clip(lower=0).cumprod()
        dd = -(eq / eq.cummax() - 1).min()
        lo, hi = (k, hi) if dd < target else (lo, k)
    return lo


for label, names in (("single signals only", single), ("single + combo", single + ["combo"]),
                     ("everything incl. tilt", single + ["combo", "market_tilt", "rebalance_hour"])):
    cur = load(names)
    R = pd.DataFrame({k: v.pct_change() for k, v in cur.items()}).dropna(how="all")
    print(f"== {label}: {R.shape[1]} variants; full-window sharpe median {(R.mean() / R.std() * 365 ** .5).median():.2f}")
    for m in ("sharpe", "calmar"):
        wf = wf_pick(cur, metric=m)
        r = wf["returns"]
        k = k_for_drop(r)
        sz = mstats((1 + k * r).cumprod())
        s = wf["stats"]
        print(f"  wf({m}) since 2022: cagr {s['cagr']:+.3f} mdd {s['mdd']:.2f} sh {s['sharpe']:.2f}; sized to 25% drop (x{k:.2f}): cagr {sz['cagr']:+.3f}")
        print("    picks:", {y: v[:70] for y, v in wf["picks"].items()})
    a = wf["average_of_all"]
    print(f"  equal mix of all since 2022: cagr {a['cagr']:+.3f} mdd {a['mdd']:.2f} sh {a['sharpe']:.2f}")

print("== plan numbers (official size = 25% harsh drop)")
d = D()
for n, s25 in (("primary", 0.811), ("alt1", 0.807), ("alt2", 0.789)):
    res = simulate(load_strategy(f"strategies/xsection/{n}.py").make_weights(d.ctx), d.ctx, start=DEV_START, scale=s25)
    st = res.stats
    v = st["vol"]
    for f in (0.45, 0.25):
        sr = st["sharpe"] * f
        print(f"  {n}: past cagr {st['cagr']:+.3f} sharpe {st['sharpe']:.2f} vol {v:.3f} -> sharpe x{f} = {sr:.2f} growth {np.exp(sr * v - v * v / 2) - 1:+.3f}")
