"""Placebos for the clock: fake period, fake anchor, random blocks. Same walk-forward calibration each time."""
import numpy as np
import pandas as pd

from lab.score import log_sweep
from strategies.cycle_clock import _clock as K
from research.cycle_clock.s1_clock import cl, ctx, grid, run, row, START

pd.set_option("display.width", 220)
c = cl.c
tr = K.trend(c, (20, 50, 100))
FIRST = pd.Timestamp("2012-11-28 15:24:38", tz="UTC")


class Fake(K.Clock):
    def __init__(self, days, shift=0):
        self._days, self._shift = days, shift
        super().__init__(ctx)


def make_clock(days, shift=0):
    old = K.halvings
    fake = [FIRST + pd.Timedelta(days=shift) + pd.Timedelta(days=days * i) for i in range(0, 12)]
    K.halvings = lambda _ctx: [x for x in fake if x <= ctx.end]
    try:
        return K.Clock(ctx)
    finally:
        K.halvings = old


def clocks(k):
    return {"tpl135frac": K.template(k, half=135, unit="frac"), "tpl90": K.template(k, half=90),
            "bucket180": K.buckets(k, 180), "worst": K.worst_stretch(k)}


if __name__ == "__main__":
    rows, curves = [], {}
    for days in (730, 912, 1095, 1278, 1461, 1644, 1826, 2191):
        for shift in (0, 182, 365, 547, 730, 912, 1095, 1278):
            if shift >= days:
                continue
            k = make_clock(days, shift)
            for cn, s in clocks(k).items():
                for comb in ("alone", "and trend"):
                    sig = s if comb == "alone" else K.combine(s, tr, "and")
                    sig = sig.reindex(cl.idx)
                    # same window for everyone: before calibration exists the clock says nothing -> long
                    base = pd.Series(1.0, index=cl.idx) if comb == "alone" else tr
                    sig = sig.where(sig.notna(), base).loc[START:]
                    r, d = row(f"P{days} s{shift} {cn} {comb}", sig)
                    r.update({"period": days, "shift": shift, "clock": cn, "comb": comb})
                    rows.append(r)
                    curves[r["label"]] = d
    tab = pd.DataFrame(rows)
    log_sweep("cycle_clock", "placebo_period_anchor", tab, curves=curves,
              what="PLACEBO: fake cycle length / anchor, same walk-forward calibration; 4 clocks, alone and with trend")
    print(tab.groupby(["comb", "period"])[["calmar", "sharpe", "calmar20", "sharpe20", "cagr"]].median().round(2).to_string())
    hal = {}
    for cn, s in clocks(cl).items():
        for comb in ("alone", "and trend"):
            sig = (s if comb == "alone" else K.combine(s, tr, "and")).loc[START:]
            r, _ = row("x", sig)
            pl = tab[(tab.comb == comb)]
            hal[f"{cn} {comb}"] = {"calmar": round(r["calmar"], 2), "beats_share_of_placebo": round(float((r["calmar"] > pl.calmar).mean()), 2),
                                   "sharpe": round(r["sharpe"], 2), "beats_sharpe": round(float((r["sharpe"] > pl.sharpe).mean()), 2)}
    print("REAL halving clock vs all placebos:")
    for k, v in hal.items():
        print(k, v)

    # random blocks: flat a random 30% of the time in two contiguous blocks per 1461 days
    rng = np.random.default_rng(3)
    idx = c.loc[START:].index
    res = []
    for _ in range(300):
        off = int(rng.integers(0, 1461))
        length = int(rng.integers(300, 600))
        ph = (np.arange(len(idx)) + off) % 1461
        s = pd.Series((ph >= length).astype(float), index=idx)
        a = run(s).stats
        b = run(K.combine(s, tr, "and")).stats
        res.append((a["calmar"], b["calmar"], a["sharpe"], b["sharpe"]))
    res = np.array(res)
    print("random 4-yr flat block (no calibration): quantiles 50/90/95/99")
    for i, n in enumerate(("calmar alone", "calmar and-trend", "sharpe alone", "sharpe and-trend")):
        print(f"  {n:18s}", np.round(np.quantile(res[:, i], [0.5, 0.9, 0.95, 0.99]), 2))
    np.save("research/cycle_clock/random_blocks.npy", res)
