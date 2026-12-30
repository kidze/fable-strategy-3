"""Robustness of the entry: macro data read later than published, coins left out, the score's regimes."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.score import evaluate, log_sweep
from strategies.macro_fed import primary
from strategies.macro_fed._gate import dial, INPUTS

ctx = Ctx()
base = primary.make_weights(ctx, floor=1.0)
score = pd.Series(dial(ctx, base.index, INPUTS, (63, 126), 0.0), index=base.index)
rows, curves = [], {}


def go(label, W):
    ev = evaluate(W, ctx, stress=False)
    b = ev["base"]
    d = ev["_result"].daily()
    x = d.loc["2022-01-01":].pct_change().dropna()
    rows.append({"name": label, "cagr": b["cagr"], "mdd": b["mdd_intrabar"], "calmar": b["calmar"], "sharpe": b["sharpe"],
                 "sh22": x.mean() / x.std() * np.sqrt(365)})
    curves[label] = d


for lag in (0, 7, 14, 30, 60):
    go(f"data_late_{lag}d", base.mul(score.shift(lag).bfill(), axis=0))
for drop in (["doge"], ["sol"], ["doge", "sol"], ["btc"], ["eth", "bnb"]):
    W = base.drop(columns=drop) * 7 / (7 - len(drop))
    go("without_" + "_".join(drop), W.mul(score, axis=0))
    go("ungated_without_" + "_".join(drop), W)
for coin in ("btc", "eth"):
    W = base[[coin]] * 7
    go(f"only_{coin}", W.mul(score, axis=0))
    go(f"ungated_only_{coin}", W)
t = pd.DataFrame(rows)
log_sweep("macro_fed", "s9_stress", t, what="primary with late macro data, coins left out, single coin; ungated twins", curves=curves)
print(t.round(2).to_string(index=False))
s = score.resample("1D").last().dropna()
print("score share of days", s.round(2).value_counts(normalize=True).sort_index().round(2).to_dict())
low = s < 0.4
starts = s.index[low & ~low.shift(1, fill_value=False)]
print("spells with score < 0.4:", len(starts), "; spells >= 30 days:",
      [(str(a.date()), int(n)) for a, n in ((g.index[0], len(g)) for _, g in s[low].groupby((low != low.shift()).cumsum()[low])) if n >= 30])
print("mean score by year", s.groupby(s.index.year).mean().round(2).to_dict())
