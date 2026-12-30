"""BTC+ETH versions of the ratchet, so that the choice for alt2 is made with all of them beside each other."""
import pandas as pd

from lab.data import Ctx
from lab.score import log_sweep
from research.cycle_value.lib import Scorer, show
from strategies.cycle_value._core import ensemble

ctx = Ctx()
P = dict(ma=50, level=0.2, slice_days=60, min_history=365)
btc = ensemble(ctx, "btc", ("mvrv", "wma200", "puell"), **P)
own = ensemble(ctx, "eth", ("mvrv", "wma200"), **P)
onbtc = ensemble(ctx, "eth", ("mvrv", "wma200", "puell"), state_of="btc", **P)
S = Scorer(ctx, coins=("btc", "eth"), start="2018-09-01")
rows, curves = [], {}
for name, wb, we in (("btc_only", btc, 0 * btc), ("half_each_eth_own", 0.5 * btc, 0.5 * own),
                     ("half_each_eth_on_btc_state", 0.5 * btc, 0.5 * onbtc),
                     ("half_each_eth_both", 0.5 * btc, 0.25 * own + 0.25 * onbtc),
                     ("eth_own_only", 0 * btc, own), ("eth_on_btc_state_only", 0 * btc, onbtc),
                     ("constant_half_each", pd.Series(0.2, index=btc.index), pd.Series(0.2, index=btc.index))):
    W = pd.DataFrame({"btc:spot": wb, "eth:spot": we}).fillna(0.0).loc[pd.Timestamp("2018-08-01", tz="UTC"):]
    row, cv = S(W, curve=True)
    rows.append({"label": name, **row})
    curves[name] = cv
t = pd.DataFrame(rows)
log_sweep("cycle_value", "ratchet_btc_eth", t, curves=curves, what="BTC+ETH splits of the valuation ratchet, from 2018-09")
show(t[["label", "cagr", "mdd", "calmar", "sharpe", "h1_sharpe", "h2_sharpe", "c_cagr", "c_mdd", "c_calmar", "c_sharpe", "gross"]])
