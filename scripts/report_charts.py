"""Story charts of the final report, made after the sealed year was opened.

    python scripts/report_charts.py

Writes report/unseen_year.png and report/trend_since_2020.png. It reads the whole data, so it refuses to run
before the sealed year is open (results/sealed/DONE.json). Books are shown at their frozen sizes; the trend book
also at size 1.0, the size the report names (run here with the lab's engine).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "results" / "sealed" / "DONE.json").exists():
    raise SystemExit("the sealed year is not open: no chart")
os.environ["FS3_UNSEAL"] = "1"
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

from lab.data import Ctx
from lab.sealed import _start_of, build, load_spec, simulate

OUT = ROOT / "report"
CURVES = ROOT / "results" / "curves" / "_books"
SEALED = ROOT / "results" / "sealed"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLUE_LIGHT = "#8dbaf0"                       # the same book at its other size
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
H = pd.Timestamp("2025-12-26 05:05", tz="UTC")


def end_labels(ax, items):
    """Name each line at its right end; labels that would sit on each other are moved apart."""
    ax.figure.canvas.draw()
    px = [float(ax.transData.transform((ax.convert_xunits(x), y))[1]) for _, x, y in items]
    order = list(np.argsort(px))
    gap = 14.0 * ax.figure.dpi / 72.0
    pos = [px[i] for i in order]
    for j in range(1, len(pos)):
        if pos[j] - pos[j - 1] < gap:
            pos[j] = pos[j - 1] + gap
    for j, i in enumerate(order):
        text, x, y = items[i]
        ax.annotate(text, (x, y), xytext=(6, (pos[j] - px[i]) * 72.0 / ax.figure.dpi), textcoords="offset points",
                    va="center", color=INK, fontsize=10)


def main() -> None:
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
                         "axes.facecolor": "white", "savefig.facecolor": "white"})
    full = Ctx("full")
    btc = full.close("1h")["btc"].dropna()
    spec, parts = load_spec(ROOT / "books" / "found_trend.json")
    W = build(parts, full)
    one_year = simulate(W, full, start=full.H, scale=1.0)
    one_all = simulate(W, full, start=_start_of(spec), scale=1.0)
    res = {n: json.loads((SEALED / f"{n}.json").read_text(encoding="utf-8")) for n in ("found_trend", "mix_plan_majors")}
    name = {"found_trend": "trend book", "mix_plan_majors": "the fixed pick"}

    # 1. the unseen year, hour by hour
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=160)
    ends = []
    for n, c, w in (("found_trend", BLUE_LIGHT, 1.4), ("mix_plan_majors", ORANGE, 2)):
        eq = pd.read_parquet(CURVES / f"{n}.sealed_hourly.parquet")["equity"].dropna()
        g = 100 * (eq / eq.iloc[0] - 1.0)
        ax.plot(g.index, g.to_numpy(), color=c, lw=w)
        tail = ", as frozen" if n == "found_trend" else ""
        ends.append((f"{name[n]} x{res[n]['scale']:.2f}{tail} {100 * res[n]['growth']:+.1f}%", g.index[-1], float(g.iloc[-1])))
    e1 = one_year.equity.resample("1h").last().dropna()
    g1 = 100 * (e1 / float(one_year.equity.iloc[0]) - 1.0)
    grew1 = 100 * (float(one_year.equity.iloc[-1]) / 100000.0 - 1.0)
    ax.plot(g1.index, g1.to_numpy(), color=BLUE, lw=2.2)
    ends.append((f"trend book x1.0 {grew1:+.1f}%", g1.index[-1], float(g1.iloc[-1])))
    b = btc.loc[btc.index >= H]
    gb = 100 * (b / b.iloc[0] - 1.0)
    ax.plot(gb.index, gb.to_numpy(), color=AQUA, lw=2)
    btc_year = 100 * float(res["found_trend"]["btc_over_the_window"]["growth"])      # the figure of the sealed run (5-minute marks)
    ends.append((f"Bitcoin itself {btc_year:+.1f}%", gb.index[-1], float(gb.iloc[-1])))
    ax.axhline(0, color=AXIS, lw=1)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_title("The unseen year, hour by hour (26 December 2025 to 26 December 2026)", loc="left", fontsize=12)
    span = gb.index[-1] - gb.index[0]
    ax.set_xlim(gb.index[0] - 0.02 * span, gb.index[-1] + 0.38 * span)
    ticks = pd.date_range("2026-01-01", "2026-12-01", freq="2MS", tz="UTC")
    ax.set_xticks(ticks, [t.strftime("%b %Y") for t in ticks])
    fig.tight_layout()
    end_labels(ax, ends)
    fig.savefig(OUT / "unseen_year.png")
    plt.close(fig)

    # 2. the trend book against Bitcoin since the start of the research years
    eq = pd.read_parquet(CURVES / "found_trend.full.parquet")["equity"].dropna()
    g = eq / eq.iloc[0]
    bd = btc.resample("1D").last().dropna()
    bd = bd.loc[(bd.index >= g.index[0].normalize()) & (bd.index <= g.index[-1])]
    gb = bd / bd.iloc[0]
    fig, ax = plt.subplots(figsize=(10, 5.0), dpi=160)
    d1 = one_all.daily().dropna()
    g1 = d1 / d1.iloc[0]
    ax.plot(g.index, g.to_numpy(), color=BLUE_LIGHT, lw=1.4)
    ax.plot(g1.index, g1.to_numpy(), color=BLUE, lw=2.2)
    ax.plot(gb.index, gb.to_numpy(), color=AQUA, lw=2)
    ax.set_yscale("log")
    ticks = [1.0, 2.0, 4.0, 8.0, 16.0]
    ax.set_yticks(ticks)
    ax.set_yticks([], minor=True)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * (v - 1):+,.0f}%"))
    ax.axvline(H, color=AXIS, lw=1)
    ax.annotate("unseen year", xy=(H, 0.0), xycoords=("data", "axes fraction"), xytext=(6, 8), textcoords="offset points",
                color=INK2, fontsize=10)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_title("The trend book at two sizes and Bitcoin itself since October 2020 (log scale)", loc="left", fontsize=12)
    span = g.index[-1] - g.index[0]
    ax.set_xlim(g.index[0] - 0.01 * span, g.index[-1] + 0.27 * span)
    years = pd.date_range("2021-01-01", "2026-01-01", freq="YS", tz="UTC")
    ax.set_xticks(years, [str(t.year) for t in years])
    fig.tight_layout()
    end_labels(ax, [(f"trend book x{res['found_trend']['scale']:.2f} {100 * (g.iloc[-1] - 1):+,.0f}%", g.index[-1], float(g.iloc[-1])),
                    (f"trend book x1.0 {100 * (g1.iloc[-1] - 1):+,.0f}%", g1.index[-1], float(g1.iloc[-1])),
                    (f"Bitcoin {100 * (gb.iloc[-1] - 1):+,.0f}%", gb.index[-1], float(gb.iloc[-1]))])
    fig.savefig(OUT / "trend_since_2020.png")
    plt.close(fig)
    print("written report/unseen_year.png, report/trend_since_2020.png;",
          f"BTC in the unseen year {100 * (b.iloc[-1] / b.iloc[0] - 1):+.1f}%, trend book whole period x{g.iloc[-1]:.2f} (at size 1.0: x{g1.iloc[-1]:.2f}), BTC x{gb.iloc[-1]:.2f}")


if __name__ == "__main__":
    main()
