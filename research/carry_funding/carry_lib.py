"""Cash-and-carry weights (long spot, short perpetual of the same coin), used by the sweeps."""
import numpy as np
import pandas as pd

from lab.config import MAJORS


def trailing_funding(ctx, coins, days, offset="1h"):
    """Annualised funding over the last `days` days, known at each daily decision time (01:00 UTC)."""
    idx = ctx.close("1d", offset=offset).index
    return day_funding(ctx, coins, idx, offset).rolling(days, min_periods=days).mean() * 365.0


def day_funding(ctx, coins, idx, offset="1h"):
    """Sum of the settlements in the 24 h up to each decision time."""
    f = ctx.funding()[coins].copy()
    f.index = f.index - pd.Timedelta(offset)
    day = f.resample("1D", label="right", closed="right").sum(min_count=1)
    day.index = day.index + pd.Timedelta(offset)
    out = day.reindex(idx)
    # a settlement with rate exactly 0 shows as NaN in ctx.funding(): after a coin's first one, no sum = 0
    out = out.fillna(0.0).where(out.notna().cummax())
    if not out.notna().any().any():
        raise ValueError("funding did not line up with the decision times")
    return out


def held_state(x: pd.DataFrame, enter: float, exit_: float) -> pd.DataFrame:
    """1 from the day x > enter until the day x < exit_."""
    s = pd.DataFrame(np.nan, index=x.index, columns=x.columns)
    s = s.mask(x > enter, 1.0).mask(x < exit_, 0.0)
    return s.ffill().fillna(0.0).where(x.notna(), 0.0)


def pair_frame(w: pd.DataFrame) -> pd.DataFrame:
    """w: notional per coin (>= 0) -> spot long + perpetual short columns."""
    spot = w.copy()
    spot.columns = [f"{c}:spot" for c in w.columns]
    return pd.concat([spot, -w], axis=1)


def band_trades(ctx, w: pd.DataFrame, band: float, offset="1h") -> pd.DataFrame:
    """Send a target only when it changes or the coin moved more than `band` since its last order (else NaN)."""
    px = ctx.close("1d", offset=offset)[list(w.columns)].reindex(w.index).to_numpy(float)
    a = w.to_numpy(float)
    out = np.full(a.shape, np.nan)
    last_w = np.zeros(a.shape[1])
    last_p = np.full(a.shape[1], np.nan)
    for i in range(len(a)):
        # no price yet at the last order (coin not listed then) = the order never happened: send again
        moved = (np.abs(px[i] / last_p - 1.0) > band) | (np.isnan(last_p) & np.isfinite(px[i]))
        send = (np.abs(a[i] - last_w) > 1e-12) | (moved & (last_w != 0))
        out[i, send] = a[i, send]
        last_w[send] = a[i, send]
        last_p[send] = px[i, send]
    return pd.DataFrame(out, index=w.index, columns=w.columns)


def carry_weights(ctx, coins=MAJORS, days=7, enter=0.05, exit_=0.0, notional=0.66, top=0, band=0.0, slots=0):
    """top = 0: each coin has a fixed slice notional/len(coins). top = n: the n best held coins share it.
    slots = m: the held coins share the notional equally, but never more than notional/m each."""
    x = trailing_funding(ctx, coins, days)
    st = held_state(x, enter, exit_)
    if slots:
        w = st.div(st.sum(axis=1).clip(lower=slots), axis=0) * notional
    elif not top:
        w = st * (notional / len(coins))
    else:
        rank = x.where(st > 0).rank(axis=1, ascending=False, method="first")
        sel = (rank <= top).astype(float)
        w = sel * (notional / top)
    w = w.iloc[31:]
    return band_trades(ctx, w, band) if band else w
