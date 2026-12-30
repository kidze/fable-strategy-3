"""The path of the saving after the order time, and the same book with days that close at other hours."""
from common import *
from lab.engine import simulate
from lab.config import MAJORS

c = ctx()
P = prices("5min")


def book(off_h):
    cl = c.close("1d", offset=f"{off_h}h")[MAJORS]
    sig = sum(np.sign(cl / cl.rolling(n).mean() - 1.0) for n in (20, 50, 100)) / 3.0
    vol = np.log(cl).diff().rolling(30).std() * np.sqrt(365.0)
    w = sig * (0.5 / vol) / len(MAJORS)
    return w.clip(-0.5, 0.5).where(cl.notna()).fillna(0.0).iloc[100:]


def saving(W, mins):
    """mean bps per unit traded saved by filling at t0+mins instead of t0+5min (disc, conf)."""
    dw = W.diff().loc[START:]
    a = P.reindex(dw.index + pd.Timedelta("5min")).to_numpy()
    b = P.reindex(dw.index + pd.Timedelta(minutes=mins)).to_numpy()
    g = pd.DataFrame(-(dw.to_numpy() * (b / a - 1.0)), index=dw.index).sum(axis=1, min_count=1)
    n = dw.abs().sum(axis=1)
    out = []
    for m in (g.index < SPLIT, g.index >= SPLIT):
        out.append((g[m].sum() / n[m].sum() * 1e4, tstat(g[m])))
    return out


print("Saving per unit traded (bps) of filling later than 00:05 — midnight-close book")
W0 = book(0)
for mins in (10, 15, 20, 30, 60, 65, 120, 240, 480, 720, 960, 1200, 1440):
    (d, td), (q, tq) = saving(W0, mins)
    print(f"  +{mins:5d} min   2020-22 {d:+6.1f} (t {td:+.1f})   2023-25 {q:+6.1f} (t {tq:+.1f})")

print("\nsame book, day closing at other hours: saving of +10/+60 min, and CAGR 2020-10..2025 at fill +5m / +65m")
rows = []
for off in range(0, 24, 2):
    W = book(off)
    (d1, t1), (q1, u1) = saving(W, 15)
    (d2, t2), (q2, u2) = saving(W, 65)
    a = simulate(W, c, delay=1, start=START).stats
    b = simulate(W, c, delay=13, start=START).stats
    rows.append({"close_h": off, "s10_disc": d1, "s10_conf": q1, "s60_disc": d2, "s60_conf": q2,
                 "cagr_05": a["cagr"], "cagr_65": b["cagr"], "calmar_05": a["calmar"], "sharpe_05": a["sharpe"],
                 "mdd": a["mdd"], "cagr": a["cagr"], "calmar": a["calmar"], "sharpe": a["sharpe"]})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s2_offsets.csv", index=False)
print(T[["close_h", "s10_disc", "s10_conf", "s60_disc", "s60_conf", "cagr_05", "cagr_65"]].to_string(
    index=False, float_format=lambda x: f"{x:.3f}" if abs(x) < 1 else f"{x:.1f}"))
print("mean over close hours:", T[["s10_disc", "s10_conf", "s60_disc", "s60_conf", "cagr_05", "cagr_65"]].mean().round(3).to_dict())
from lab.score import log_sweep
log_sweep("intraday_clock", "trend_day_close_hour", T[["close_h", "cagr", "mdd", "calmar", "sharpe", "cagr_65"]],
          what="plain trend book with the day closing at each even hour UTC, fill +5 min (window 2020-10..H)")
