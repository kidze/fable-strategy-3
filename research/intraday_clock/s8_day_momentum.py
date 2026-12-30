"""Which single weekday carries momentum? Next-day return (bps) after an up move, three separate eras."""
from common import *
from lab.longhist import long_bars

c = ctx()
for label, coins in (("btc", ["btc"]), ("majors", MAJORS)):
    close = long_bars(c, coins)["close"]
    nxt = close.shift(-1) / close - 1.0                       # event study only: the day that follows t
    up = sum((close / close.shift(L) - 1.0 > 0).astype(float) for L in (1, 3, 7)) / 3.0
    dn = sum((close / close.shift(L) - 1.0 < 0).astype(float) for L in (1, 3, 7)) / 3.0
    nxt = nxt[nxt.index < STOP - pd.Timedelta("2D")]
    cnt = nxt.notna().sum(axis=1)
    cnt = cnt.where(cnt >= (1 if label == "btc" else 4))
    for nm, w in (("long after up", up), ("with momentum (long up, short down)", up - dn)):
        x = (nxt * w.reindex(nxt.index)).sum(axis=1) / cnt
        x = x.dropna()
        out = []
        for d, day in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()):
            y = x[x.index.dayofweek == d]        # timestamp = start of the day being traded
            parts = []
            for lo, hi in ((pd.Timestamp("2012-06-01", tz="UTC"), START), (START, SPLIT), (SPLIT, STOP)):
                z = y[(y.index >= lo) & (y.index < hi)]
                parts.append((z.mean() * 1e4, tstat(z), len(z)))
            out.append((day, *[v for p in parts for v in p[:2]]))
        T = pd.DataFrame(out, columns=["day", "pre_bps", "pre_t", "disc_bps", "disc_t", "conf_bps", "conf_t"])
        print(f"\n{label}: {nm} (day = the UTC day traded)")
        print(T.to_string(index=False, float_format=lambda v: f"{v:+.1f}"))
