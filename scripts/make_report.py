"""Tables and charts for the final report, from what the freeze and the sealed run wrote.

    python scripts/make_report.py                # results/freeze/freeze.json + results/sealed/
    python scripts/make_report.py --trial        # results/freeze/dry.json + results/sealed_rehearsal/ (plumbing test)

Writes report/tables.md, report/tables.json and report/*.png. It reads results only: it runs no strategy and
opens nothing. The words of the report (REPORT.md) are written by hand around these tables.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab.book import plan_growth  # noqa: E402
from lab.metrics import bootstrap_dd  # noqa: E402

TRIAL = "--trial" in sys.argv
TAG = "dry" if TRIAL else "freeze"
SEALED = ROOT / "results" / ("sealed_rehearsal" if TRIAL else "sealed")
CURVES = ROOT / "results" / "curves" / ("_books_rehearsal" if TRIAL else "_books")
OUT = ROOT / "report"

MIXES = ("mix", "mix_plan", "mix_majors", "mix_plan_majors", "mix_blind", "mix_plan_blind")
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"


def pct(x, d=1, plus=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{100 * x:+.{d}f}%" if plus else f"{100 * x:.{d}f}%"


def load():
    fz = json.loads((ROOT / "results" / "freeze" / f"{TAG}.json").read_text(encoding="utf-8"))
    curves = pd.read_parquet(ROOT / "results" / "freeze" / f"{TAG}_curves.parquet")
    sealed = {}
    if SEALED.exists():
        for p in sorted(SEALED.glob("*.json")):
            if p.name == "DONE.json":
                continue
            try:
                sealed[p.stem] = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                pass
    return fz, curves, sealed


def plan_world(curve: pd.Series, factor: float) -> dict:
    """The past daily results with their average cut to the plan (risk and clustering as they were), drawn again
    in blocks of 20 days: how deep the drop gets within one and three years at this size and at half of it."""
    r = curve.pct_change().dropna()
    if len(r) < 250:
        return {}
    shifted = r - r.mean() + factor * r.mean()
    out = {}
    for label, k in (("full", 1.0), ("half", 0.5)):
        for h_label, days in (("1y", 365), ("3y", 1095)):
            b = bootstrap_dd(k * shifted, n_paths=4000, block=20, horizon_days=days)
            out[f"{label}_{h_label}"] = {"p_drop_beyond_35": b.get("p_dd_worse_35"), "drop_median": b.get("mdd_median"),
                                         "drop_p05": b.get("mdd_p05"), "growth_median": b.get("cagr_median"),
                                         "p_loss": b.get("p_loss")}
    return out


def haircut_only(fz, curves) -> dict:
    """The kinder reading of the plan: the haircut alone (past Sharpe x 0.45 or 0.25), without the walk-forward
    side. For a mix: each part's average daily result times its haircut, the mix's risk as it was."""
    out = {}
    for k, d in fz["finalists"].items():
        out[k] = plan_growth(d["haircut"] * d["sharpe"], d["vol"])
    for name in MIXES:
        d = fz.get(name)
        if not d:
            continue
        kept = [k for k in d["parts"] if k in curves]
        R = pd.DataFrame({k: curves[k].pct_change() for k in kept}).dropna()
        mix_r = sum(d["parts"][k]["share"] * R[k] for k in kept)
        sd = float(mix_r.std())
        mu = sum(d["parts"][k]["share"] * fz["finalists"][k]["haircut"] * R[k].mean() for k in kept)
        out[name] = plan_growth(float(mu / sd * math.sqrt(365.0)), d["vol"]) if sd > 0 else None
    return out


def books_table(fz, sealed, kinder=None) -> tuple[list[dict], str]:
    rows, kinder = [], kinder or {}
    items = [(k, v, "finalist") for k, v in fz["finalists"].items()]
    items += [(k, fz[k], "mix") for k in MIXES if fz.get(k)]
    items += [(k, v, "baseline") for k, v in fz["baselines"].items()]
    for name, d, kind in items:
        s = sealed.get(name) or {}
        plan = d.get("plan") or {}
        rows.append({"book": name, "kind": kind, "seen": bool((fz.get("seen") or {}).get(name)), "size": d["scale"], "past": d["cagr"],
                     "since_2022": (d.get("since_2022") or {}).get("cagr"), "sharpe": d["sharpe"],
                     "past_drop_inbar": d.get("mdd_intrabar"),
                     "plan": plan.get("growth"), "plan_binding": plan.get("binding"), "plan_haircut_only": kinder.get(name),
                     "sealed": s.get("growth"), "sealed_drop": s.get("drop_inbar"), "mark": s.get("verdict"),
                     "sealed_x2cost": (s.get("double_cost") or {}).get("total_return"),
                     "sealed_late15": (s.get("late_15min") or {}).get("total_return"),
                     "sealed_late1h": (s.get("late_1h") or {}).get("total_return"),
                     "largest_long": (d.get("largest") or {}).get("largest_long"),
                     "largest_long_coin": (d.get("largest") or {}).get("largest_long_coin"),
                     "largest_short": (d.get("largest") or {}).get("largest_short"),
                     "largest_short_coin": (d.get("largest") or {}).get("largest_short_coin"),
                     "orders_per_week": d.get("orders_per_week"), "max_gross": d.get("max_gross")})
    md = ["| book | size | past a year | since 2022 | Sharpe | plan a year | plan, haircut alone | sealed year | sealed worst drop | mark |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        plan = "n/a" if r["plan"] is None else f"{pct(r['plan'])}" + (" (wf)" if r["plan_binding"] == "walk-forward" else "")
        md.append(f"| {r['book']}{' (seen)' if r['seen'] else ''} | x{r['size']:.2f} | {pct(r['past'])} | {pct(r['since_2022'])} | {r['sharpe']:.2f} | {plan} | {pct(r['plan_haircut_only'])} | "
                  f"{pct(r['sealed'])} | {pct(r['sealed_drop'])} | {r['mark'] or 'n/a'} |")
    return rows, "\n".join(md)


def tried_table(fz) -> tuple[list[dict], str]:
    """Every variant ever scored in a family against the one that was picked from it (the ledger keeps them all).
    Size 1 on both sides, so the picked rule's advantage over the middle of its family shows plainly."""
    from lab.review import summary
    spec = {}
    p = ROOT / "journal" / "finalists.json"
    if p.exists():
        spec = {f["name"]: f for f in json.loads(p.read_text(encoding="utf-8")).get("finalists", [])}
    rows = []
    for r in summary().to_dict("records"):
        fam = r["family"]
        if fam.startswith("_") or not r["variants"]:
            continue
        d = fz["finalists"].get(fam) or {}
        rows.append({"family": fam, "sweeps": int(r["sweeps"]), "variants": int(r["variants"]),
                     "share_growing": r["share_growing"], "mean_growth": r["mean_cagr"], "mean_sharpe": r["mean_sharpe"],
                     "wf_median_sharpe": r["wf_median_sharpe"], "final_sharpe": d.get("sharpe"),
                     "final_wf_sharpe": (spec.get(fam) or {}).get("wf_sharpe"), "is_finalist": bool(d)})
    num = lambda x, f="{:.2f}": "n/a" if x is None or not np.isfinite(x) else f.format(x)
    md = ["| family | variants tried | of them growing | average growth a year (size 1) | average Sharpe | the picked rule's Sharpe | blind walk-forward Sharpe |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['family']}{'' if r['is_finalist'] else ' (no finalist)'} | {r['variants']:,} | {pct(r['share_growing'], 0, False)} | {pct(r['mean_growth'])} | "
                  f"{num(r['mean_sharpe'])} | {num(r['final_sharpe'])} | {num(r['final_wf_sharpe'])} |")
    return rows, "\n".join(md)


def stress_table(rows) -> str:
    md = ["| book | sealed year | double cost | 15 min late | 1 hour late | orders a week | largest long | largest short | if that short doubles |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ll = "none" if not r["largest_long_coin"] else f"{pct(r['largest_long'], 0, False)} {r['largest_long_coin']}"
        ls = "none" if not r["largest_short_coin"] else f"{pct(-r['largest_short'], 0, False)} {r['largest_short_coin']}"
        md.append(f"| {r['book']} | {pct(r['sealed'])} | {pct(r['sealed_x2cost'])} | {pct(r['sealed_late15'])} | {pct(r['sealed_late1h'])} | "
                  f"{(r['orders_per_week'] or 0):.0f} | {ll} | {ls} | {pct(r['largest_short'], 0) if r['largest_short_coin'] else 'no loss'} |")
    return "\n".join(md)


def sizes_table(fz, sealed) -> str:
    md = ["| book | size for a worst past drop of | size | past a year | sealed year | sealed worst drop |", "|---|---|---|---|---|---|"]
    for name in MIXES:
        d = fz.get(name)
        if not d:
            continue
        s = sealed.get(name) or {}
        other, s_other = d.get("other_sizes") or {}, s.get("other_sizes") or {}
        lines = [("20%", other.get("20%"), s_other.get("20%")),
                 ("25% (official)", {"scale": d["scale"], "cagr": d["cagr"]}, {"growth": s.get("growth_before_spot_loan", s.get("growth")), "drop_inbar": s.get("drop_inbar")}),
                 ("35%", other.get("35%"), s_other.get("35%"))]
        for label, a, b in lines:
            if not a:
                continue
            b = b or {}
            md.append(f"| {name} | {label} | x{a['scale']:.2f} | {pct(a.get('cagr'))} | {pct(b.get('growth'))} | {pct(b.get('drop_inbar'))} |")
    return "\n".join(md)


def size_rule_section(sealed) -> tuple[dict, str]:
    """PROTOCOL Additions items 21-22: the table fixed before the sealed year, and the size its rule gives after it."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import size_rule as sr
    p = sr.OUT.with_suffix(".json")
    if not p.exists():
        return {}, "(scripts/size_rule.py has not been run on this freeze)"
    rule = json.loads(p.read_text(encoding="utf-8"))
    name = rule["recommended_book"]
    t = rule["tables"][name]
    out = {"book": name, "table_made_utc": rule["made_utc"], "past_sharpe": t["past_sharpe"]}
    md = [f"Recommended book (item 20 c): **{name}**. The table was made {rule['made_utc'][:16]} UTC from the research years only.", "",
          sr.markdown(t), ""]
    s = sealed.get(name)
    if s and (s.get("stats") or {}).get("sharpe") is not None:
        o = sr.decide(rule, s)
        out.update(o)
        md.append(f"The new year: Sharpe {o['sealed_sharpe']:.2f} against {o['past_sharpe']:.2f} in the past (ratio {o['ratio']:.2f}); "
                  f"believed share {1 - sr.W_NEW:.2f} x {sr.PRIOR:.2f} + {sr.W_NEW:.2f} x {o['ratio']:.2f} = {o['believed_share']:.2f}; "
                  f"table row {o['row']}; **size by the rule: {o['size']}"
                  + ("" if o["scale"] is None else f" (x{o['scale']:.2f})") + "**" + (f" ({o['note']})" if o["note"] else "") + "."
                  + ("" if o["table_is_of_this_freeze"] else " **!! The table was NOT made from this freeze.**"))
        # the new year at the three sizes: official and 35% from the sealed run itself (before any spot-loan charge),
        # half from the book's hourly marks of the year (half the hourly results: close, not exact)
        from lab import config as cfg
        lines = ["", "| size | new year: growth | worst drop |", "|---|---|---|"]
        cp = CURVES / f"{name}.sealed_hourly.parquet"
        exact = ROOT / "research" / "_after" / "referee_check.json"      # an engine run at half size, made after opening
        ex = json.loads(exact.read_text(encoding="utf-8")).get(f"{name}_half") if exact.exists() else None
        if ex:
            lines.append(f"| half (x{ex['scale']:.2f}) | {pct(ex['growth'])} | {pct(ex['drop_inbar'])} (in-bar) |")
            out["half_year"] = {"growth": float(ex["growth"]), "drop_inbar": float(ex["drop_inbar"]), "source": "engine run after opening"}
        elif cp.exists():
            eq = pd.read_parquet(cp)["equity"].dropna()
            v = eq.to_numpy(float)
            r = v / np.r_[float(cfg.START_EQUITY), v[:-1]] - 1.0
            h = np.cumprod(1.0 + 0.5 * r)
            dd = float((h / np.maximum.accumulate(np.r_[1.0, h])[1:] - 1.0).min())
            lines.append(f"| half (x{0.5 * t['scale_official']:.2f}) | about {pct(float(h[-1] - 1.0))} | about {pct(dd)} (hourly marks) |")
            out["half_year"] = {"growth": float(h[-1] - 1.0), "drop_hourly": dd}
        lines.append(f"| official (x{t['scale_official']:.2f}) | {pct(s.get('growth_before_spot_loan', s.get('growth')))} | {pct(s.get('drop_inbar'))} (in-bar) |")
        o35 = (s.get("other_sizes") or {}).get("35%")
        if o35:
            lines.append(f"| 35% (x{o35['scale']:.2f}) | {pct(o35.get('growth'))} | {pct(o35.get('drop_inbar'))} (in-bar) |")
        drag = float(((s.get("spot_loan") or {}).get("drag_per_year")) or 0.0)
        lines.append("")
        lines.append("Growth above is before the loan charge on spot held above the account's own money ("
                     + ("none for this book" if drag < 5e-5 else f"{pct(-drag, 2)} a year for this book at the official size") + ").")
        md += lines
    return out, "\n".join(md)


def plan_world_table(fz, curves) -> tuple[dict, str]:
    out = {}
    md = ["| book | size | chance of a drop beyond 35% within 1 year | within 3 years | middle 1-year growth | at HALF size: within 1 year | within 3 years |",
          "|---|---|---|---|---|---|---|"]
    for name in MIXES:
        d = fz.get(name)
        if not d or name not in curves:
            continue
        past_sharpe = (d.get("plan") or {}).get("sharpe_of_parts_added_up") or d["sharpe"]
        factor = ((d.get("plan") or {}).get("sharpe") or 0.0) / past_sharpe if past_sharpe else 0.0
        w = plan_world(curves[name].dropna(), factor)
        out[name] = {"factor": factor, **w}
        if w:
            md.append(f"| {name} | x{d['scale']:.2f} | {pct(w['full_1y']['p_drop_beyond_35'], 0, False)} | {pct(w['full_3y']['p_drop_beyond_35'], 0, False)} | "
                      f"{pct(w['full_1y']['growth_median'])} | {pct(w['half_1y']['p_drop_beyond_35'], 0, False)} | {pct(w['half_3y']['p_drop_beyond_35'], 0, False)} |")
    return out, "\n".join(md)


def kinder_factor(fz, curves, name) -> float | None:
    """Share of a mix's past average daily result that is left when each part keeps only its haircut."""
    d = fz.get(name)
    kept = [k for k in d["parts"] if k in curves]
    R = pd.DataFrame({k: curves[k].pct_change() for k in kept}).dropna()
    past = sum(d["parts"][k]["share"] * R[k].mean() for k in kept)
    kind = sum(d["parts"][k]["share"] * fz["finalists"][k]["haircut"] * R[k].mean() for k in kept)
    return float(kind / past) if past else None


def readings_table(fz, curves) -> tuple[dict, str]:
    """Each mix at three sizes under three readings of the future: the past repeats / the kinder plan (each part
    keeps its haircut share) / the cautious plan (the protocol's). Growth is the middle of 4000 three-year paths
    drawn from the past daily results in blocks of 20 days with the average cut to the reading; the drop odds
    are read on daily marks (the 5-minute mark is a little deeper)."""
    out = {}
    md = ["| book | size | past a year | kinder plan a year | cautious plan a year | drop beyond 35% within 3 years: past repeats | kinder plan | cautious plan |",
          "|---|---|---|---|---|---|---|---|"]
    for name in MIXES:
        d = fz.get(name)
        if not d or name not in curves:
            continue
        r = curves[name].dropna().pct_change().dropna()
        if len(r) < 250:
            continue
        plan = d.get("plan") or {}
        past_sharpe = plan.get("sharpe_of_parts_added_up") or d["sharpe"]
        f_caut = (plan.get("sharpe") or 0.0) / past_sharpe if past_sharpe else 0.0
        f_kind = kinder_factor(fz, curves, name)
        other = d.get("other_sizes") or {}
        sizes = [("half the official size", 0.5), ("official (worst past drop 25%)", 1.0)]
        if other.get("35%"):
            sizes.append(("worst past drop 35%", other["35%"]["scale"] / d["scale"]))
        out[name] = {"factor_cautious": f_caut, "factor_kinder": f_kind, "sizes": {}}
        for label, k in sizes:
            row = {"scale": k * d["scale"], "past": float(np.exp(np.log1p(k * r).mean() * 365.0) - 1.0)}
            for key, f in (("past_repeats", 1.0), ("kinder", f_kind), ("cautious", f_caut)):
                if f is None:
                    continue
                b = bootstrap_dd(k * (r - r.mean() + f * r.mean()), n_paths=4000, block=20, horizon_days=1095)
                row[key] = {"growth_median": b["cagr_median"], "p_drop_beyond_35": b["p_dd_worse_35"], "p_loss": b["p_loss"]}
            out[name]["sizes"][label] = row
            g = lambda key: pct((row.get(key) or {}).get("growth_median"))
            p = lambda key: pct((row.get(key) or {}).get("p_drop_beyond_35"), 0, False)
            md.append(f"| {name} | {label}: x{row['scale']:.2f} | {pct(row['past'])} | {g('kinder')} | {g('cautious')} | {p('past_repeats')} | {p('kinder')} | {p('cautious')} |")
    return out, "\n".join(md)


def years_table(names) -> tuple[dict, str]:
    """Calendar years of each book's one continuous account (research years and the sealed year together)."""
    out = {}
    for n in names:
        p = CURVES / f"{n}.full.parquet"
        if not p.exists():
            continue
        eq = pd.read_parquet(p)["equity"].dropna()
        last = eq.groupby(eq.index.year).last()
        first = eq.groupby(eq.index.year).first()
        prev = last.shift(1).fillna(first)
        out[n] = {int(y): float(last[y] / prev[y] - 1.0) for y in last.index}
    if not out:
        return out, ""
    years = sorted({y for v in out.values() for y in v})
    md = ["| book | " + " | ".join(str(y) for y in years) + " |", "|---|" + "---|" * len(years)]
    for n, v in out.items():
        md.append(f"| {n} | " + " | ".join(pct(v.get(y), 0) if y in v else "" for y in years) + " |")
    return out, "\n".join(md)


def sol_table() -> str:
    before, after = ROOT / "results" / "marks_before_sol_fix", ROOT / "results" / "marks"
    if not before.exists():
        return ""
    md = ["| final | size before | past a year before | size after | past a year after |", "|---|---|---|---|---|"]
    for p in sorted(before.glob("*.final.json")):
        q = after / p.name
        if not q.exists():
            continue
        a, b = json.loads(p.read_text(encoding="utf-8"))["official"], json.loads(q.read_text(encoding="utf-8"))["official"]
        md.append(f"| {p.name.split('.')[0]} | x{a['scale']:.2f} | {pct(a['cagr'])} | x{b['scale']:.2f} | {pct(b['cagr'])} |")
    return "\n".join(md)


def charts(fz, rows, names, size_rule=None) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "axes.edgecolor": AXIS,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": "white",
                         "axes.facecolor": "white", "savefig.facecolor": "white"})
    made = []
    H = pd.Timestamp("2025-12-26 05:05", tz="UTC")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import size_rule as sr
    rec = sr.recommended(fz)                                # the recommended book (PROTOCOL Additions, item 20 c)
    series = [(n, c) for n, c in ((rec, BLUE), ("mix", ORANGE), ("base_btc_hold", AQUA)) if (CURVES / f"{n}.full.parquet").exists()]
    label = {rec: "recommended mix", "mix": "mix by past", "base_btc_hold": "BTC held"}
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

    if series and TRIAL:                # the real run's two story charts are made by scripts/report_charts.py
        fig, ax = plt.subplots(figsize=(10, 5.2), dpi=160)
        ends = []
        for n, c in series:
            eq = pd.read_parquet(CURVES / f"{n}.full.parquet")["equity"].dropna()
            g = eq / eq.iloc[0]
            ax.plot(g.index, g.to_numpy(), color=c, lw=2)
            ends.append((label[n], g.index[-1], float(g.iloc[-1])))
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * (v - 1):+,.0f}%"))
        ax.axvline(H, color=AXIS, lw=1)
        ax.annotate("sealed year", xy=(H, 0.0), xycoords=("data", "axes fraction"), xytext=(6, 8), textcoords="offset points", color=INK2, fontsize=10)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_title("Growth of the account since October 2020, each book at its official size (log scale)", loc="left", fontsize=12)
        ax.margins(x=0.09)
        fig.tight_layout()
        end_labels(ax, ends)
        fig.savefig(OUT / "growth.png")
        plt.close(fig)
        made.append("growth.png")
        fig, ax = plt.subplots(figsize=(10, 4.6), dpi=160)
        ends = []
        for n, c in series:
            p = CURVES / f"{n}.sealed_hourly.parquet"
            if not p.exists():
                continue
            eq = pd.read_parquet(p)["equity"].dropna()
            g = eq / eq.iloc[0] - 1.0
            ax.plot(g.index, 100 * g.to_numpy(), color=c, lw=2)
            ends.append((label[n], g.index[-1], float(100 * g.iloc[-1])))
        ax.axhline(0, color=AXIS, lw=1)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}%"))
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_title("TRIAL, the last research year hour by hour (not the sealed year)" if TRIAL
                     else "The sealed year, hour by hour: result since 26 December 2025", loc="left", fontsize=12)
        ax.margins(x=0.16)
        fig.tight_layout()
        end_labels(ax, ends)
        fig.savefig(OUT / "sealed_year.png")
        plt.close(fig)
        made.append("sealed_year.png")
    # the size rule (PROTOCOL Additions, items 21-22): growth with the stop applied, and the odds of the stop
    p = sr.OUT.with_suffix(".json")
    if p.exists():
        rule = json.loads(p.read_text(encoding="utf-8"))
        t = rule["tables"][rule["recommended_book"]]
        keys = [k for k in t["rows"] if float(k) <= 0.80 + 1e-9]
        fs = [float(k) for k in keys]
        nice = {"half": "half size", "official": "standard size", "35%": "large size"}
        mark = (size_rule or {}).get("believed_share")
        for fname, field, title, fmt in (
                ("size_growth.png", "typical", "Typical growth a year over three years with the 35% stop applied, by size", "{:+.0f}%"),
                ("size_retired.png", "retired", "Chance that the 35% stop ends the book within three years, by size", "{:.0f}%")):
            fig, ax = plt.subplots(figsize=(10, 4.8), dpi=160)
            ends = []
            for s, c in (("half", AQUA), ("official", BLUE), ("35%", ORANGE)):
                if s not in t["sizes_times_official"]:
                    continue
                y = [100 * t["rows"][k][s][field] for k in keys]
                ax.plot(fs, y, color=c, lw=2)
                ends.append((f"{nice[s]} (x{t['scale_official'] * t['sizes_times_official'][s]:.2f})", fs[-1], float(y[-1])))
            ax.axhline(0, color=AXIS, lw=1)
            if mark is not None:
                ax.axvline(mark, color=AXIS, lw=1)
                ax.annotate("believed after the unseen year", xy=(mark, 1.0), xycoords=("data", "axes fraction"), xytext=(6, -12),
                            textcoords="offset points", color=INK2, fontsize=10)
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * v:.0f}%"))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _, f=fmt: f.format(v)))
            ax.set_xlabel("share of the past edge that lasts")
            ax.grid(axis="y", color=GRID, lw=0.8)
            ax.set_title(title, loc="left", fontsize=12)
            ax.margins(x=0.02)
            ax.set_xlim(fs[0], fs[-1] + 0.19)
            fig.tight_layout()
            end_labels(ax, ends)
            fig.savefig(OUT / fname)
            plt.close(fig)
            made.append(fname)
    show = [r for r in rows if r["kind"] != "baseline"]
    if show:
        show = sorted(show, key=lambda r: (r["plan"] if r["plan"] is not None else -9), reverse=True)
        fig, ax = plt.subplots(figsize=(10, 0.52 * len(show) + 1.6), dpi=160)
        y = np.arange(len(show))
        h = 0.25
        for i, (key, c, lab) in enumerate((("past", BLUE, "past, a year"), ("plan", ORANGE, "plan, a year"), ("sealed", AQUA, "unseen year"))):
            vals = [100 * (r[key] if r[key] is not None else 0.0) for r in show]
            ax.barh(y + (i - 1) * (h + 0.03), vals, height=h, color=c, label=lab)
        ax.set_yticks(y, [r["book"] for r in show])
        ax.invert_yaxis()
        ax.axvline(0, color=AXIS, lw=1)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}%"))
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, loc="lower right", fontsize=10)
        ax.set_title("Each book at its frozen size: the past a year, the plan a year, and what the unseen year gave", loc="left", fontsize=12)
        fig.tight_layout()
        fig.savefig(OUT / "past_plan_sealed.png")
        plt.close(fig)
        made.append("past_plan_sealed.png")
    return made


def main() -> None:
    OUT.mkdir(exist_ok=True)
    fz, curves, sealed = load()
    rows, t_books = books_table(fz, sealed, haircut_only(fz, curves))
    names = [r["book"] for r in rows]
    pw, t_pw = plan_world_table(fz, curves)
    yrs, t_years = years_table(names)
    tried, t_tried = tried_table(fz)
    readings, t_readings = readings_table(fz, curves)
    size_rule, t_size = size_rule_section(sealed)
    parts = []
    for name in MIXES:
        d = fz.get(name)
        if d:
            parts.append(f"- **{name}** (x{d['scale']:.2f}): " + ", ".join(f"{k} {100 * v['share']:.0f}%" for k, v in d["parts"].items())
                         + f". Left out for moving too closely with one already taken: {', '.join(d['left_out']) or 'none'}.")
    md = ["# Tables for the report" + (" (TRIAL: rehearsal year, not the sealed year)" if TRIAL else ""), "",
          f"Made from results/freeze/{TAG}.json and {SEALED.relative_to(ROOT)}.", "",
          "## Books", t_books, "", "## What the two mixes hold", *parts, "",
          "## The mixes at three sizes", sizes_table(fz, sealed), "",
          "## If only the plan arrives: how deep can the drop get", t_pw, "",
          "## Each mix at three sizes, under three readings of the future", t_readings, "",
          "## Which size grows fastest with the 35% stop applied (fixed before the sealed year)", t_size, "",
          "## Sealed year under stress, and the largest single-coin holdings", stress_table(rows), "",
          "## Calendar years of each book's one continuous account", t_years, "",
          "## Everything that was tried, against what was picked", t_tried, "",
          "## SOL volume correction, before and after", sol_table(), ""]
    (OUT / "tables.md").write_text("\n".join(md), encoding="utf-8")
    (OUT / "tables.json").write_text(json.dumps({"books": rows, "plan_world": pw, "readings": readings, "size_rule": size_rule, "years": yrs, "tried": tried}, indent=1, default=str), encoding="utf-8")
    made = charts(fz, rows, names, size_rule)
    print("written report/tables.md, report/tables.json,", ", ".join(made))


if __name__ == "__main__":
    main()
