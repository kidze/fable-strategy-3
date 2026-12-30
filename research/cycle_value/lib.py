"""Shared, causal building blocks for the cycle_value family (research scripts).

Everything is built on ONE daily decision clock (00:00 UTC). Outside series are first put on that
clock with ctx.ext_on (publication time respected), and only then are expanding statistics taken,
so no statistic can see a row that was not published yet.
"""
import numpy as np
import pandas as pd

from lab.data import Ctx
from lab.engine import simulate
from lab.longhist import long_bars, long_grid
from lab.metrics import stats

FIRST = pd.Timestamp("2010-08-01", tz="UTC")


def panel(ctx: Ctx, coin: str = "btc") -> pd.DataFrame:
    """One row per day at 00:00 UTC: price and on-chain values as known at that moment."""
    days = pd.date_range(FIRST if coin == "btc" else pd.Timestamp("2015-08-10", tz="UTC"),
                         ctx.end.floor("1D"), freq="1D")
    s = f"cm_{coin}_daily"
    out = pd.DataFrame(index=days)
    for col in ("price_usd", "cap_mvrv_cur", "cap_mrkt_cur_usd", "iss_tot_usd", "tx_tfr_cnt", "adr_act_cnt",
                "hash_rate"):
        out[col] = ctx.ext_on("onchain", s, days, col=col).to_numpy(float)
    px = long_bars(ctx, [coin])["close"][coin].reindex(days)
    # before the exchange history starts, the published Coin Metrics price fills the warm-up
    out["px"] = px.where(px.notna(), out["price_usd"])
    # realised price of day D = price_D / MVRV_D (moves slowly); today's price over it = a fresher MVRV
    out["rprice"] = out["price_usd"] / out["cap_mvrv_cur"]
    fg = ctx.ext_on("onchain", "fear_greed", days, col="value", max_age="10D")
    out["fng"] = fg.to_numpy(float)
    return out


def indicators(p: pd.DataFrame) -> pd.DataFrame:
    """Raw valuation readings; HIGH always means RICH."""
    px = p["px"]
    x = pd.DataFrame(index=p.index)
    x["mvrv"] = p["cap_mvrv_cur"]
    x["mvrv_now"] = px / p["rprice"]                                   # price against realised price
    x["mayer"] = px / px.rolling(200, min_periods=200).mean()          # price / 200-day mean
    x["wma200"] = px / px.rolling(1400, min_periods=700).mean()        # price / 200-week mean (partial warm-up)
    x["ath"] = px / px.cummax()                                        # 1 = at the high, small = deep below it
    x["puell"] = p["iss_tot_usd"] / p["iss_tot_usd"].rolling(365, min_periods=365).mean()
    x["nvt"] = p["cap_mrkt_cur_usd"] / (p["tx_tfr_cnt"].rolling(90, min_periods=90).mean())
    x["nvt"] = np.log(x["nvt"]) - np.log(x["nvt"]).rolling(730, min_periods=365).mean()   # detrended
    x["fng"] = p["fng"].rolling(7, min_periods=5).mean()
    return x


def pct(x: pd.DataFrame, mode: str = "expanding", min_periods: int = 365) -> pd.DataFrame:
    """Percentile 0..1 of each reading among its own past (expanding, or a trailing window in days)."""
    if mode == "expanding":
        return x.expanding(min_periods=min_periods).rank(pct=True)
    return x.rolling(int(mode), min_periods=min_periods).rank(pct=True)


def trend(px: pd.Series, spans=(20, 50, 100, 200)) -> pd.Series:
    """Share of the moving averages the close is above (0..1)."""
    s = sum((px > px.rolling(n, min_periods=n).mean()).astype(float) for n in spans) / len(spans)
    return s.where(px.rolling(max(spans), min_periods=max(spans)).mean().notna())


def vol(px: pd.Series, days: int = 30) -> pd.Series:
    return np.log(px).diff().rolling(days, min_periods=days).std() * np.sqrt(365.0)


class Scorer:
    """Score daily target weights on the long daily grid (from `start`) and on the 5-minute grid."""

    def __init__(self, ctx: Ctx, coins=("btc",), start="2012-06-01"):
        self.ctx = ctx
        self.grid = long_grid(ctx, list(coins))
        self.start = pd.Timestamp(start, tz="UTC")
        self.common = pd.Timestamp("2020-10-01", tz="UTC")

    def __call__(self, W: pd.DataFrame, curve: bool = False):
        W = W.loc[W.index >= self.start - pd.Timedelta(days=30)]
        r = simulate(W, self.ctx, grid=self.grid, start=self.start, delay=0)
        c = simulate(W, self.ctx, start=self.common)
        a, b = r.stats, c.stats
        eq = r.equity
        mid = eq.index[len(eq) // 2]
        h1, h2 = stats(eq.loc[:mid]), stats(eq.loc[mid:])
        row = dict(cagr=a["cagr"], mdd=a["mdd"], calmar=a["calmar"], sharpe=a["sharpe"],
                   h1_calmar=h1["calmar"], h2_calmar=h2["calmar"], h1_sharpe=h1["sharpe"], h2_sharpe=h2["sharpe"],
                   c_cagr=b["cagr"], c_mdd=b["mdd_intrabar"], c_calmar=b["calmar"], c_sharpe=b["sharpe"],
                   gross=a["avg_gross"], opw=a["orders_per_week"])
        if curve:
            return row, r.daily()
        return row


def show(table: pd.DataFrame, n: int = 40) -> None:
    f = table.copy()
    for c in ("cagr", "mdd", "c_cagr", "c_mdd"):
        if c in f:
            f[c] = (100 * f[c]).round(0)
    for c in f.columns:
        if f[c].dtype == float and c not in ("cagr", "mdd", "c_cagr", "c_mdd"):
            f[c] = f[c].round(2)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(f.head(n).to_string(index=False))
