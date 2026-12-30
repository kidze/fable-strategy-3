"""Sweep 7 (execution only, rule unchanged): spread each change over n days, spot or perps."""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.score import evaluate, log_sweep, DEV_START
from lab.marks import capacity
from strategies.macro_fed.primary import make_weights

ctx = Ctx()
rows, curves = [], {}
for kind in ("spot", "perp"):
    for k in (1, 3, 5, 7):
        w = make_weights(ctx).rolling(k, min_periods=1).mean()
        if kind == "perp":
            w.columns = [c.split(":")[0] for c in w.columns]
        ev = evaluate(w, ctx)
        b = ev["base"]
        for scale in (1.0, 1.4):
            cap = capacity(w, ctx, delay=1, start=DEV_START, scale=scale)
            rows.append({"kind": kind, "smooth": k, "scale": scale, "cagr": b["cagr"], "mdd": b["mdd_intrabar"], "calmar": b["calmar"],
                         "sharpe": b["sharpe"], "late": ev["late"]["cagr"], "x2": ev["cost2"]["cagr"],
                         "under1": cap["share_under_1pct"], "max22": cap["max_since_2022"]})
        curves[f"{kind}_{k}"] = ev["_result"].daily()
t = pd.DataFrame(rows)
log_sweep("macro_fed", "s7_exec", t[t.scale == 1.0], what="primary rule, spot or perp, change spread over 1/3/5/7 days", curves=curves)
print(t.round(4).to_string(index=False))
