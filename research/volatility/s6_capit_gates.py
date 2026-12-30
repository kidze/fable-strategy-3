"""Volatility-state dials and gates on the capitulation rule (base: ladder 7/10/13, hourly check, hold 24h)."""
import numpy as np, pandas as pd
from research.volatility.common import *
from research.volatility.capit import *

exec(open("research/volatility/s5_capit_deep.py").read().split("V = {f\"thr")[0])
P, S = perp_close(), spot_bars()["close"]
B = dict(thr=(0.07, 0.10, 0.13), step=1, hold=24)

def daily_of(c):  return c[c.index.hour == 0]

def gates(c):
    d = daily_of(c); r = np.log(d).diff(); b = d["btc"]
    mr = d.pct_change(fill_method=None).mean(axis=1)
    out = {}
    for n in (100, 200):
        out[f"btc_above{n}"] = b > b.rolling(n, min_periods=n // 2).mean()
        out[f"btc_below{n}"] = ~out[f"btc_above{n}"]
    v10, v90 = mr.rolling(10).std(), mr.rolling(90).std()
    out["vol_quiet_before"] = (v10 / v90).shift(1) < 1.0
    out["vol_hot_before"] = (v10 / v90).shift(1) >= 1.0
    vp = (mr.rolling(30).std()).rolling(365, min_periods=180).rank(pct=True)
    out["vol_low_half"] = vp < 0.5
    out["vol_high_half"] = vp >= 0.5
    h30 = d.rolling(30, min_periods=15).max()
    dd = (d / h30 - 1).mean(axis=1)
    out["near_high"] = dd.shift(1) > -0.15
    out["already_down"] = dd.shift(1) <= -0.15
    return out

gp, gs = gates(P), gates(S)
V = {"none": dict(B)}
rows, curves = [], {}
def add(lab, kp, ks=None):
    a = row(run(capit_w(P, **kp))); res = run(capit_w(P, **kp))
    s = row(spot_run(capit_w(S, **(ks or kp))))
    rows.append({"variant": lab, **{k: a[k] for k in ("cagr", "mdd", "mddib", "calmar", "sharpe", "h1s", "h2s", "gross")},
                 "s_cagr": s["cagr"], "s_mddib": s["mddib"], "s_sharpe": s["sharpe"]})
    curves[lab] = res.daily()

add("none", B)
for k in gp:
    add(k, {**B, "gate": gp[k]}, {**B, "gate": gs[k]})
add("vol_scaled_size", {**B, "vol_scale": True})
for h in (6, 12, 18, 36):
    add(f"hold{h}", {**B, "hold": h})
for nm, cs in (("btc_only", ["btc"]), ("btc_eth", ["btc", "eth"]), ("alts5", ["sol", "xrp", "ada", "doge", "bnb"])):
    add(nm, {**B, "coins": cs})
# funding gates exist on perps only
f = ctx.funding()[MAJORS].mean(axis=1).rolling("3D").mean()
for nm, g in (("funding3d_neg", f < 0), ("funding3d_pos", f >= 0), ("funding3d_hot", f > 0.0002)):
    a = row(run(capit_w(P, **{**B, "gate": g}))); curves[nm] = run(capit_w(P, **{**B, "gate": g})).daily()
    rows.append({"variant": nm, **{k: a[k] for k in ("cagr", "mdd", "mddib", "calmar", "sharpe", "h1s", "h2s", "gross")}})
# DVOL state (from 2021-04)
iv = (ctx.ext_on("onchain", "dvol_btc_1h", P.index, col="close", max_age="3D") / 100)
ivd = iv[iv.index.hour == 0]
ivp = ivd.expanding(min_periods=90).rank(pct=True)
jump = ivd / ivd.shift(3) - 1
for nm, g in (("dvol_high_half", ivp >= 0.5), ("dvol_low_half", ivp < 0.5), ("dvol_jumping", jump > 0.1), ("dvol_calm", jump <= 0.1)):
    a = row(run(capit_w(P, **{**B, "gate": g}))); curves[nm] = run(capit_w(P, **{**B, "gate": g})).daily()
    rows.append({"variant": nm, **{k: a[k] for k in ("cagr", "mdd", "mddib", "calmar", "sharpe", "h1s", "h2s", "gross")}})
t = pd.DataFrame(rows)
line = log_sweep("volatility", "capit_gates", t, what="gates / dials on the 7-10-13 ladder capitulation rule", curves=curves)
print(t.to_string(index=False, float_format=lambda x: f"{x:5.2f}"))
print("wf", {k: round(v, 2) for k, v in (line.get("wf", {}).get("stats") or {}).items() if k in ("cagr", "mdd", "calmar", "sharpe")})
res = run(capit_w(P, **B))
eq = res.daily()
dd = eq / eq.cummax() - 1
print("worst months:", eq.resample("1ME").last().pct_change().nsmallest(6).round(3).to_dict())
print("by year", {y: round(v, 3) for y, v in res.stats["by_year"].items()})
W = capit_w(P, **B).ffill().fillna(0)
on = (W.sum(axis=1) > 0)
starts = on & ~on.shift(1, fill_value=False)
print("episodes per year", starts[starts.index >= "2020-10-01"].groupby(starts[starts.index >= "2020-10-01"].index.year).sum().to_dict(), "time on", round(on[on.index >= "2020-10-01"].mean(), 3))
