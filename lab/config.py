"""Paths, universe and the cost model of the lab. Numbers here are fixed by PROTOCOL.md."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(r"C:\candles\raw")            # the store of raw 5-minute candles: READ-ONLY for this lab
DATA = ROOT / "data"
PANELS = DATA / "panels"
EXT = DATA / "ext"
RESULTS = ROOT / "results"

COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb", "hype", "fartcoin"]
MAJORS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb"]
SYMBOL = {c: c.upper() + "USDT" for c in COINS}

BAR_NS = 300 * 10**9                     # one 5-minute bar in nanoseconds
BAR = pd.Timedelta(minutes=5)

# ---- cost of one fill, in basis points of the traded notional (market orders) -------------------
# perp: 5 bps taker fee (base tier on Binance / OKX; Bybit 5.5, Hyperliquid 4.5) + slippage by coin.
# spot: 10 bps taker fee (Binance base tier) + the same slippage.
PERP_FEE_BPS = 5.0
SPOT_FEE_BPS = 10.0
# v1 = the figures written before any order book was measured.
SLIP_BPS_V1 = {"btc": 1.0, "eth": 1.0, "sol": 1.5, "bnb": 1.5, "xrp": 2.0, "doge": 2.0, "ada": 2.5,
               "hype": 3.0, "fartcoin": 5.0}
# v2 (2026-12-26 05:50 UTC) = the HIGHER of v1 and the measured cost of a $50,000 market order on Binance
# USDT perpetuals (venues pack, 12 order-book snapshots, 2026-12-26 05:24 UTC):
#   measured bps: btc 0.01, eth 0.03, sol 0.84, bnb 0.98, xrp 1.01, doge 2.25, ada 3.93, hype 2.26,
#   fartcoin 33.9 ($10,000 order: 12.5). ADA's price step alone is 7.9 bps of its price today.
SLIP_BPS = {"btc": 1.0, "eth": 1.0, "sol": 1.5, "bnb": 1.5, "xrp": 2.0, "doge": 2.5, "ada": 4.0,
            "hype": 3.0, "fartcoin": 35.0}
COST_VERSION = "v2"

# ---- engine defaults ----------------------------------------------------------------------------
DELAY_BARS = 1          # a decision known at time t fills at the open of the first bar starting >= t + 5 min
MIN_TRADE = 0.005       # no order smaller than 0.5% of the account (a full close is always sent)
MAX_GROSS = 3.0         # sum of |weights| is capped here
START_EQUITY = 100_000.0


def meta() -> dict:
    p = PANELS / "meta.json"
    if not p.exists():
        raise FileNotFoundError("panels not built yet: run  python -m lab.build_panels")
    return json.loads(p.read_text(encoding="utf-8"))


# Fixed on 2026-12-26 (PROTOCOL section 4). Constants, so that a later data refresh can never move the seal.
T_FIXED = pd.Timestamp("2026-12-26 05:05", tz="UTC")
H_FIXED = pd.Timestamp("2025-12-26 05:05", tz="UTC")


def T() -> pd.Timestamp:
    """End of the data this lab judges on: close time of the last 5-minute bar of 2026-12-26 05:00 UTC."""
    return T_FIXED


def H() -> pd.Timestamp:
    """Start of the sealed last year (T minus 365 days). Research sees only what was known before H."""
    return H_FIXED


# ---- the wide universe (second panel store; see journal/STATE.md and PROTOCOL Additions)
PANELS_WIDE = PANELS.parent / "panels_wide"
SLIP_OTHER_BPS = 5.0          # slippage for coins outside the measured table above (wide universe)
WIDE_MIN_ORDER_USD = 6.0      # minimum order taken for a perpetual outside the venues pack (Binance asks about 5)


def wide_ready() -> bool:
    """True once the wide store has been built AND audited (the lead writes the READY file)."""
    return (PANELS_WIDE / "READY").exists()
