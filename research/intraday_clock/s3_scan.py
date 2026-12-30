"""Event study of every clock window, on the equal-weight basket of the seven majors.

Discovery = 2020-10-01..2022-12-31 ONLY: the candidates are picked from it by a rule fixed here
(gross move bigger than the round trip cost AND |t| >= 2). Then the same windows, unchanged and with
the same sign, are read on 2023-01-01..2025-12-25. Every window tried is written to the csv.

gross = average move in bps per occurrence in the traded direction
net   = gross - round trip cost - funding paid (the settlements strictly inside the window or at its end)
"""
from common import *

c = ctx()
P5 = prices("5min")
P = P5[P5.index == P5.index.floor("1h")]
P = P[P.index >= START - pd.Timedelta("10D")]
idx = P.index
f = c.funding()[MAJORS].fillna(0.0)
F = f.cumsum().reindex(idx.union(f.index)).ffill().reindex(idx).fillna(0.0)
cost = float(RT.mean())


def move(hold_h):
    """basket return and funding of a long entered at t and held hold_h hours (index = entry time)."""
    end = idx + pd.Timedelta(hours=hold_h)
    r = pd.DataFrame(P.reindex(end).to_numpy() / P.to_numpy() - 1.0, index=idx, columns=MAJORS)
    fu = pd.DataFrame(F.reindex(end).to_numpy() - F.to_numpy(), index=idx, columns=MAJORS)
    ok = r.notna().all(axis=1)
    return r.mean(axis=1).where(ok), fu.mean(axis=1).where(ok)


def past(hours):
    """basket move of the last `hours`, known five minutes before the entry."""
    t = idx - pd.Timedelta("5min")
    r = P5.reindex(t).to_numpy() / P5.reindex(t - pd.Timedelta(hours=hours)).to_numpy() - 1.0
    return pd.Series(np.nanmean(r, axis=1), index=idx)


PREV = {"d1": past(24), "s8": past(8), "h1": past(1), "w1": past(168)}
MOVES = {h: move(h) for h in (1, 2, 4, 8, 16, 24, 48, 72, 96)}
hour, dow = idx.hour, idx.dayofweek
# days to the end of the month / day of the month
dom = idx.day
to_end = idx.days_in_month - idx.day


def specs():
    """(family, window name, hold hours, entry mask)"""
    for hold in (1, 2, 4, 8):
        for h in range(24):
            yield "hour", f"{h:02d}:00+{hold}h", hold, hour == h
    for n, h in (("pre_funding_1h", (23, 7, 15)), ("post_funding_1h", (0, 8, 16))):
        yield "funding", n, 1, np.isin(hour, h)
    for n, h in (("pre_funding_2h", (22, 6, 14)), ("post_funding_2h", (0, 8, 16))):
        yield "funding", n, 2, np.isin(hour, h)
    for d, nm in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()):
        for h in (0, 8, 16, 21):
            yield "weekday", f"{nm} {h:02d}:00+24h", 24, (dow == d) & (hour == h)
        for h, hold in ((0, 8), (8, 8), (16, 8), (13, 8)):
            yield "weekday", f"{nm} {h:02d}:00+{hold}h", hold, (dow == d) & (hour == h)
    yield "weekend", "Sat00+48h", 48, (dow == 5) & (hour == 0)
    yield "weekend", "Fri21+48h", 48, (dow == 4) & (hour == 21)
    yield "weekend", "Fri00+72h", 72, (dow == 4) & (hour == 0)
    yield "weekend", "Mon00+96h(weekdays)", 96, (dow == 0) & (hour == 0)
    yield "month", "last day+24h", 24, (to_end == 0) & (hour == 0)
    yield "month", "first day+24h", 24, (dom == 1) & (hour == 0)
    yield "month", "first 3 days (72h)", 72, (dom == 1) & (hour == 0)
    yield "month", "last day+3 (96h)", 96, (to_end == 0) & (hour == 0)
    yield "month", "days -4..-2 (72h)", 72, (to_end == 3) & (hour == 0)
    yield "month", "mid month 14th (72h)", 72, (dom == 14) & (hour == 0)


def one(x, fu, sign):
    g = (sign * x).dropna()
    net = g - cost / 1e4 - (sign * fu).reindex(g.index)
    return {"n": len(g), "gross": g.mean() * 1e4, "t": tstat(g), "net": net.mean() * 1e4}


rows = []
disc = (idx >= START) & (idx < SPLIT)
conf = (idx >= SPLIT) & (idx < STOP - pd.Timedelta("1D"))
for fam, name, hold, mask in specs():
    r, fu = MOVES[hold]
    modes = {"long": None}
    modes.update({f"with_{k}": v for k, v in PREV.items()})          # +: momentum, -: reversal
    modes.update({"long_after_up_d1": ("up", PREV["d1"]), "long_after_down_d1": ("dn", PREV["d1"])})
    for mode, cond in modes.items():
        m = mask.copy()
        if cond is None:
            sign = pd.Series(1.0, index=idx)
        elif isinstance(cond, tuple):
            which, s = cond
            m = m & (s > 0 if which == "up" else s < 0).to_numpy()
            sign = pd.Series(1.0, index=idx)
        else:
            sign = np.sign(cond)
        rec = {"family": fam, "window": name, "hold_h": hold, "mode": mode}
        d = one(r[m & disc], fu[m & disc], sign[m & disc])
        if not d["n"]:
            continue
        # the direction is chosen on discovery and carried unchanged to confirmation
        side = 1.0 if d["gross"] >= 0 else -1.0
        d = one(r[m & disc], fu[m & disc], side * sign[m & disc])
        q = one(r[m & conf], fu[m & conf], side * sign[m & conf])
        rec.update({"side": int(side), **{f"d_{k}": v for k, v in d.items()}, **{f"c_{k}": v for k, v in q.items()}})
        rows.append(rec)

T = pd.DataFrame(rows)
T.to_csv(OUT / "s3_scan.csv", index=False)
sel = T[(T.d_gross > cost) & (T.d_t >= 2.0)].sort_values("d_t", ascending=False)
sel.to_csv(OUT / "s3_selected.csv", index=False)
print(f"round trip cost used: {cost:.1f} bps (+ funding)")
print(f"windows tried {len(T)}; |t|>=2 in discovery {int((T.d_t >= 2).sum())}; also gross > cost: {len(sel)}")
print(f"of the selected: confirm with same sign {int((sel.c_gross > 0).sum())}, gross > cost {int((sel.c_gross > cost).sum())}, "
      f"net > 0 and t>=1.5: {int(((sel.c_net > 0) & (sel.c_t >= 1.5)).sum())}")
print(f"median gross of the selected: discovery {sel.d_gross.median():.0f} bps, confirmation {sel.c_gross.median():.0f} bps")
cols = ["window", "mode", "side", "d_n", "d_gross", "d_t", "d_net", "c_gross", "c_t", "c_net"]
pd.set_option("display.width", 200)
print(sel[cols].head(30).to_string(index=False, float_format=lambda x: f"{x:.1f}"))
good = sel[(sel.c_gross > cost) & (sel.c_t >= 1.0)].sort_values("c_t", ascending=False)
print("\nselected AND confirmed (c_gross > cost, c_t >= 1):")
print(good[cols].head(30).to_string(index=False, float_format=lambda x: f"{x:.1f}"))
