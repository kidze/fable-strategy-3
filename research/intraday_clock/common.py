"""Shared helpers of the intraday_clock research (research scope only, everything through Ctx)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lab.config import MAJORS, PERP_FEE_BPS, SLIP_BPS  # noqa: E402
from lab.data import Ctx  # noqa: E402

OUT = ROOT / "scratch" / "intraday_clock"
OUT.mkdir(parents=True, exist_ok=True)
START = pd.Timestamp("2020-10-01", tz="UTC")
SPLIT = pd.Timestamp("2023-01-01", tz="UTC")
STOP = pd.Timestamp("2025-12-26", tz="UTC")
# round trip cost in bps of one unit of notional, per coin
RT = pd.Series({c: 2.0 * (PERP_FEE_BPS + SLIP_BPS[c]) for c in MAJORS})

_ctx = None


def ctx():
    global _ctx
    if _ctx is None:
        _ctx = Ctx()
    return _ctx


def prices(freq: str = "5min") -> pd.DataFrame:
    """Price AT time t = open of the 5-minute bar starting at t (what a fill at t gets)."""
    g = ctx().grid()
    idx = pd.to_datetime(g["ts"], utc=True)
    P = pd.DataFrame(g["open"][:, :7], index=idx, columns=MAJORS)
    if freq != "5min":
        P = P[P.index == P.index.floor(freq)]
    return P


def tstat(x: pd.Series) -> float:
    x = x.dropna()
    if len(x) < 8 or x.std() == 0:
        return float("nan")
    return float(x.mean() / x.std() * np.sqrt(len(x)))
