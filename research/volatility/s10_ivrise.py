import numpy as np, pandas as pd
from research.volatility.common import *
start = pd.Timestamp("2021-05-01", tz="UTC")
d = daily(); c = d["close"][["btc", "eth"]]
iv = pd.DataFrame({k: dvol(k, c.index) for k in ("btc", "eth")})
r = np.log(c).diff()
V = {}
def W(on):
    return (on * 0.5).where(iv.notna() & c.notna()).fillna(0.0).loc["2021-04-20":]
for n in (2, 3, 5, 7, 10, 14, 21, 30):
    V[f"ivrise{n}_long"] = W((iv > iv.shift(n)).astype(float))
    V[f"ivrise{n}_ls"] = W(np.sign(iv - iv.shift(n)))
    V[f"rvrise{n}_long"] = W((r.rolling(7).std() > r.rolling(7).std().shift(n)).astype(float))
    V[f"pxup{n}_long"] = W((c > c.shift(n)).astype(float))
t, _ = sweep("dvol_rising", "BTC+ETH long while DVOL is above its value n days ago; realised-vol and price controls", V, start=start, show=False)
t["kind"] = t.variant.str.replace(r"\d+", "", regex=True)
print(t.groupby("kind")[["cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].mean().round(2).to_string())
print(t[t.variant.str.startswith("ivrise") & t.variant.str.endswith("long")][["variant", "cagr", "mddib", "calmar", "sharpe", "h1s", "h2s"]].round(2).to_string(index=False))
