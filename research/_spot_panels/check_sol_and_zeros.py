"""Two follow-ups. 1) SOL: the perp panel equals spot for years - compare both with Binance's real perp
archive (fetched into memory, nothing saved). 2) Where the zero-volume spot bars sit. Writes followup.txt."""
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "panels"
S = Path(sys.argv[1]) if len(sys.argv) > 1 else P
ts = np.load(P / "ts.npy")
idx = pd.DatetimeIndex(ts.view("datetime64[ns]"))
pc = np.load(P / "close.npy", mmap_mode="r")
pv = np.load(P / "valid.npy", mmap_mode="r")
sc = np.load(S / "spot_close.npy", mmap_mode="r")
sv = np.load(S / "spot_valid.npy", mmap_mode="r")
svol = np.load(S / "spot_volume.npy", mmap_mode="r")
COINS = ["btc", "eth", "sol", "xrp", "ada", "doge", "bnb", "hype", "fartcoin"]
out = []

j = COINS.index("sol")
both = (sv[:, j] == 1) & (pv[:, j] == 1)
eq = pd.Series(np.where(both, (sc[:, j] == pc[:, j]).astype(float), np.nan), index=idx)
out.append("SOL: share of bars where lab perp close == spot close, by month")
m = eq.resample("MS").mean().dropna()
out += [f"  {d:%Y-%m}  {v:6.3f}" for d, v in m.items()]
day = eq.resample("D").mean().dropna()
out.append(f"last day with more than half of the bars identical: {day[day > 0.5].index.max():%Y-%m-%d}; "
           f"first day with under half: {day[day < 0.5].index.min():%Y-%m-%d}")

for month in ("2021-05", "2023-01", "2025-06", "2026-06"):
    url = f"https://data.binance.vision/data/futures/um/monthly/klines/SOLUSDT/5m/SOLUSDT-5m-{month}.zip"
    r = requests.get(url, timeout=60)
    if r.status_code in (418, 429):
        out.append(f"HTTP {r.status_code}: stopped")
        break
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        raw = z.read(z.namelist()[0])
    a = np.loadtxt(io.BytesIO(raw), delimiter=",", usecols=(0, 4), skiprows=0 if raw[:1].isdigit() else 1)
    t = a[:, 0].astype("int64")
    if t.max() > 10**14:
        t //= 1000
    real = pd.Series(a[:, 1], index=t).reindex(ts // 1_000_000).to_numpy()
    k = np.isfinite(real) & both
    def stat(x, y):
        g = np.abs(x[k] / y[k] - 1) * 1e4
        return f"equal {np.mean(x[k] == y[k]):.3f}  median {np.median(g):6.2f} bps  p99 {np.percentile(g, 99):6.2f}"
    out.append(f"{month}: lab perp vs real perp archive: {stat(np.asarray(pc[:, j]), real)}")
    out.append(f"{month}: spot     vs real perp archive: {stat(np.asarray(sc[:, j]), real)}")

out.append("")
out.append("real spot bars with zero volume, by coin and year (inside the grid)")
for i, c in enumerate(COINS):
    z = pd.Series((sv[:, i] == 1) & (svol[:, i] == 0), index=idx)
    y = z.groupby(z.index.year).sum()
    out.append(f"  {c:9s} " + "  ".join(f"{a}:{int(b)}" for a, b in y.items() if b))
(Path(__file__).with_name("followup.txt")).write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
