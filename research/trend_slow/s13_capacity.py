"""Mark g with the real Binance SPOT hourly dollar volume (prices pack) instead of 10% of the perp's,
plus where the large orders sit in time. $100,000 account, fill in the hour after the decision."""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, r"C:\fable-strategy-3")
from lab.data import Ctx
from lab.run import load_strategy

ctx = Ctx()
for name in ["primary", "alt2"]:
    m = load_strategy(rf"C:\fable-strategy-3\strategies\trend_slow\{name}.py")
    W = m.make_weights(ctx)
    d = W.ffill().fillna(0.0).diff().abs()
    d = d.loc[d.index >= pd.Timestamp("2020-10-01", tz="UTC")]
    rows = []
    for col in W.columns:
        coin = col.split(":")[0]
        h = ctx.ext("prices", f"spot_{coin}_1h")
        q = pd.Series(h["quote_volume"].to_numpy(float), index=pd.DatetimeIndex(h["ts"]))
        q = q[~q.index.duplicated()].sort_index()
        usd = d[col] * 100_000
        usd = usd[usd > 500]
        hour = q.reindex(usd.index.floor("1h")).to_numpy()
        rows.append(pd.DataFrame({"t": usd.index, "share": usd.to_numpy() / hour, "coin": coin}))
    t = pd.concat(rows).dropna()
    print(name, "orders", len(t), "share under 1% of the hour:", round(float((t.share < 0.01).mean()), 4),
          "p99", round(float(t.share.quantile(0.99)), 5), "max", round(float(t.share.max()), 4),
          "max since 2021-01:", round(float(t[t.t >= "2021-01-01"].share.max()), 4))
