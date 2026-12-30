"""Hours around the funding settlements, coin by coin, split by the size of a funding rate already known.

Before a settlement the split uses the PREVIOUS settlement's rate; after it, the rate just paid.
Discovery 2020-10..2022 picks (|t|>=2 and gross above cost); confirmation is printed beside it.
Also logs the fill-time curve and the whole event scan into the ledger.
"""
from common import *
from lab.score import log_sweep

c = ctx()
P = prices("5min")
f = c.funding()[MAJORS]
f = f[(f.index >= START) & (f.index < STOP - pd.Timedelta("1D"))]
f = f[f.index.hour.isin([0, 8, 16])]
cost = float(RT.mean())
prev = c.funding()[MAJORS]
prev = prev[prev.index.hour.isin([0, 8, 16])].shift(1).reindex(f.index)
rows = []
for where, a, b, rate in (("before 4h", -240, 0, prev), ("before 1h", -60, 0, prev), ("before 15m", -15, 0, prev),
                          ("after 15m", 0, 15, f), ("after 1h", 0, 60, f), ("after 4h", 0, 240, f),
                          ("around -1h+1h", -60, 60, prev)):
    r = pd.DataFrame(P.reindex(f.index + pd.Timedelta(minutes=b)).to_numpy()
                     / P.reindex(f.index + pd.Timedelta(minutes=a)).to_numpy() - 1.0, f.index, MAJORS)
    for nm, m in (("all", rate.notna()), ("rate<0", rate < 0), ("0..1bp", (rate >= 0) & (rate <= 1e-4)),
                  ("rate>1bp", rate > 1.0001e-4), ("rate>5bp", rate > 5e-4), ("rate<-3bp", rate < -3e-4)):
        x = r.where(m).mean(axis=1).dropna()          # one observation per settlement: coins averaged
        d, q = x[x.index < SPLIT], x[x.index >= SPLIT]
        if len(d) < 30:
            continue
        side = 1.0 if d.mean() >= 0 else -1.0
        rows.append({"window": where, "cond": nm, "side": int(side), "d_n": len(d), "d_gross": side * d.mean() * 1e4,
                     "d_t": side * tstat(d), "c_n": len(q), "c_gross": side * q.mean() * 1e4 if len(q) else np.nan,
                     "c_t": side * tstat(q) if len(q) else np.nan})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s10_funding.csv", index=False)
print(f"funding windows tried {len(T)}; discovery |t|>=2: {(T.d_t >= 2).sum()}; also gross>cost {cost:.0f}bps: "
      f"{((T.d_t >= 2) & (T.d_gross > cost)).sum()}")
print(T[T.d_t >= 2].to_string(index=False, float_format=lambda v: f"{v:.1f}"))
log_sweep("intraday_clock", "funding_settlement_windows", T,
          what="event study: returns around 00/08/16 settlements split by known funding rate (bps, not an account)")
log_sweep("intraday_clock", "clock_event_scan", pd.read_csv(OUT / "s3_scan.csv"),
          what="event study of 1162 clock windows (hour, session, weekday, weekend, month, conditional); "
               "picked on 2020-10..2022, confirmed 2023..2025; bps per occurrence, not an account")
F = pd.read_csv(OUT / "s1_fill_curve.csv").rename(columns={"cagr_all": "cagr", "calmar_all": "calmar",
                                                          "sharpe_all": "sharpe"})
log_sweep("intraday_clock", "trend_fill_time", F,
          what="plain trend book with its daily orders filled at every time of day (delay in 5-minute bars)")
