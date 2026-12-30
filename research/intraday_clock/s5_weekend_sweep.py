"""Full-account sweep of the weekend rule: entry hour, exit hour, what "up" means, long-only or both sides.

Every variant goes through the lab's engine (fees, slippage, funding, 5-minute fill delay) and into the
ledger. The variant that would have been chosen on 2020-10..2022-12 alone is read on 2023-2025.
"""
from common import *
from itertools import product
from lab.engine import simulate
from lab.metrics import stats
from lab.score import log_sweep
from lab.tools import wf_pick

c = ctx()
close = c.close("1h")[MAJORS]
close = close[close.index >= START - pd.Timedelta("10D")]
idx = close.index
how = idx.dayofweek * 24 + idx.hour          # hour of the week of each decision time
C = {L: (close / close.shift(L) - 1.0) for L in (8, 24, 72, 168)}
BASK = {L: (close / close.shift(L) - 1.0).mean(axis=1) for L in (8, 24, 72, 168)}

ENTRY = {"Fri12": 4 * 24 + 12, "Fri16": 4 * 24 + 16, "Fri18": 4 * 24 + 18, "Fri21": 4 * 24 + 21, "Sat00": 5 * 24}
EXIT = {"Sun00": 6 * 24, "Sun12": 6 * 24 + 12, "Sun21": 6 * 24 + 21, "Mon00": 0}


def weights(entry, exit_, L, scope, side):
    e = idx[how == ENTRY[entry]]
    x = idx[how == EXIT[exit_]]
    if L == 0:
        s = pd.DataFrame(1.0, index=e, columns=MAJORS)
    else:
        m = C[L].reindex(e) if scope == "coin" else pd.DataFrame(
            np.repeat(BASK[L].reindex(e).to_numpy()[:, None], 7, axis=1), e, MAJORS)
        s = (m > 0).astype(float) - (side == "both") * (m < 0).astype(float)
    W = pd.concat([s / 7.0, pd.DataFrame(0.0, index=x, columns=MAJORS)]).sort_index()
    return W


variants = []
for en, ex in product(ENTRY, EXIT):
    variants.append((en, ex, 0, "-", "long"))
    for L, sc, sd in product((8, 24, 72, 168), ("coin", "basket"), ("long", "both")):
        variants.append((en, ex, L, sc, sd))

rows, curves = [], {}
for v in variants:
    r = simulate(weights(*v), c, start=START)
    st = r.stats
    d = stats(r.equity[r.equity.index < SPLIT], r.eq_low)
    q = stats(r.equity[r.equity.index >= SPLIT], r.eq_low)
    name = "|".join(map(str, v))
    curves[name] = r.daily()
    rows.append({"name": name, "entry": v[0], "exit": v[1], "L": v[2], "scope": v[3], "side": v[4],
                 "cagr": st["cagr"], "mdd": st["mdd"], "calmar": st["calmar"], "sharpe": st["sharpe"],
                 "disc_cagr": d["cagr"], "disc_calmar": d["calmar"], "disc_sharpe": d["sharpe"],
                 "conf_cagr": q["cagr"], "conf_mdd": q["mdd"], "conf_calmar": q["calmar"], "conf_sharpe": q["sharpe"],
                 "orders_per_week": st["orders_per_week"]})
T = pd.DataFrame(rows)
T.to_csv(OUT / "s5_weekend.csv", index=False)
log_sweep("intraday_clock", "weekend_rule", T,
          what="long (or long/short) 7 majors over the weekend: entry Fri12..Sat00, exit Sun00..Mon00, "
               "condition none / move of last 8,24,72,168h (coin or basket); 1/7 each")
pct = lambda s: s.round(3).to_dict()
cols = ["cagr", "mdd", "calmar", "sharpe", "disc_calmar", "conf_cagr", "conf_calmar", "conf_sharpe"]
print(f"variants {len(T)}, share growing {(T.cagr > 0).mean():.2f} (disc {(T.disc_cagr > 0).mean():.2f}, conf {(T.conf_cagr > 0).mean():.2f})")
print("median:", pct(T[cols].median()))
for k in ("side", "scope", "L", "entry", "exit"):
    print(f"\nmedians by {k}")
    print(T.groupby(k)[cols].median().round(2).to_string())
print("\nbest 8 on DISCOVERY Calmar (what would have been chosen at end-2022):")
print(T.nlargest(8, "disc_calmar")[["name"] + cols].to_string(index=False, float_format=lambda x: f"{x:.2f}"))
print("\nthe top 30 on discovery, median of their confirmation:",
      pct(T.nlargest(30, "disc_calmar")[["conf_cagr", "conf_calmar", "conf_sharpe"]].median()))
for met in ("sharpe", "calmar"):
    w = wf_pick(curves, met, first_year=2022)
    print(f"\nwalk-forward by {met}: picks {w['picks']}")
    print("  picked:", {k: round(v, 3) for k, v in w["stats"].items() if k != "by_year"},
          {y: round(v, 3) for y, v in w["stats"]["by_year"].items()})
    print("  average of all:", {k: round(v, 3) for k, v in w["average_of_all"].items()})
