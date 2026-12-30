"""Which size grows fastest when the owner's stop is applied: a table made BEFORE the sealed year is opened.

    python scripts/size_rule.py                 # books/ + results/freeze/freeze.json -> results/freeze/size_rule.json + .md
    python scripts/size_rule.py --trial [--books scratch/_main/books_trial14]
                                                # the dry-run freeze (dry.json) -> results/freeze/size_rule_dry.json + .md
    python scripts/size_rule.py --apply         # after the sealed run: the size the fixed rule gives (prints only)

PROTOCOL Additions, items 21 and 22. Research years only. For the recommended book (item 20 c):
  * the book's own 5-minute account on the research years at three sizes (half the official size, the official
    size, the "35%" size), from the lab's engine;
  * whole days are drawn again in blocks of 20 days for three years, 4000 paths, the same draws for every size
    and every share f; each 5-minute result is cut so that the average is the share f of what it was (risk,
    clustering and the path inside each day as they were);
  * the owner's stop: the book is retired when a 5-minute mark sits 35% under the highest mark so far; the money
    (65% of that peak) then stays in cash;
  * measure: typical growth a year = the average logarithm of the three-year result (the growth-optimal measure).
The rule: share of the past edge believed after the sealed year
    f = 0.75 * 0.30 + 0.25 * (sealed-year Sharpe / past Sharpe, kept inside -1 .. 1.5)
and the recommended size is the best of the three sizes at that f (f rounded DOWN to the table's 0.05 grid).
FAILED or NOT VALID withdraws the recommendation; a 35% size that fell more than 35% in the new year steps down
to the official size. The table may not be made again once the sealed year is opened, and it carries the hash of
the freeze it was made from.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TRIAL = "--trial" in sys.argv
TAG = "dry" if TRIAL else "freeze"
FREEZE = ROOT / "results" / "freeze" / f"{TAG}.json"
OUT = ROOT / "results" / "freeze" / ("size_rule_dry" if TRIAL else "size_rule")
SEALED = ROOT / "results" / "sealed"
STOP, PRIOR, W_NEW, YEARS, PATHS, BLOCK, SEED = 0.35, 0.30, 0.25, 3, 4000, 20, 20261226
BARS = 288                                              # 5-minute marks in a day
F_GRID = [round(0.05 * i, 2) for i in range(1, 21)]
SIZES = ("half", "official", "35%")


def recommended(fz: dict) -> str:
    """Item 20 (c): the higher plan growth at the official size; the majors-only one if within one point."""
    a, b = fz.get("mix_plan"), fz.get("mix_plan_majors")
    if not b:
        return "mix_plan"
    if not a:
        return "mix_plan_majors"
    ga, gb = a["plan"]["growth"], b["plan"]["growth"]
    return "mix_plan" if ga > gb + 0.01 else "mix_plan_majors"


def freeze_sha() -> str:
    return hashlib.sha256(FREEZE.read_bytes()).hexdigest()


def accounts(book_path: Path, scales: dict) -> tuple[dict, dict]:
    """The book's 5-minute account on the research years at each size (the lab's engine, the freeze's window)."""
    from lab import config as cfg
    from lab.book import build, load_spec
    from lab.data import Ctx
    from lab.engine import simulate
    from lab.score import DEV_START
    spec, parts = load_spec(book_path)
    ctx = Ctx("dev")
    W = build(parts, ctx)
    start = pd.Timestamp(spec.get("start") or DEV_START)
    start = start.tz_localize("UTC") if start.tzinfo is None else start
    eq, st = {}, {}
    for label, sc in scales.items():
        r = simulate(W, ctx, start=start, scale=float(sc))
        eq[label] = r.equity
        st[label] = {k: float(r.stats[k]) for k in ("cagr", "mdd", "mdd_intrabar", "sharpe", "vol", "max_gross") if r.stats.get(k) is not None}
        print(f"  {label:9s} x{sc:.3f}  past {100 * st[label]['cagr']:+.1f}%/yr  worst drop on 5-minute marks {100 * st[label]['mdd']:.1f}%", flush=True)
    return eq, {"start_equity": float(cfg.START_EQUITY), "stats": st}


def by_day(eq: pd.Series, start_equity: float) -> np.ndarray:
    """5-minute results of whole UTC days, one row a day."""
    v = eq.to_numpy(float)
    r = v / np.r_[start_equity, v[:-1]] - 1.0
    idx = eq.index
    first = int(np.argmax((idx.hour == 0) & (idx.minute == 5)))        # the mark at 00:05 closes the day's first bar
    n = (len(r) - first) // BARS
    stamps = idx[first:first + n * BARS:BARS]
    if not ((stamps.hour == 0) & (stamps.minute == 5)).all():
        raise SystemExit("the 5-minute grid has a gap: whole days cannot be cut")
    return r[first:first + n * BARS].reshape(n, BARS)


def pack(r: np.ndarray, cut: float) -> tuple:
    """Per day, relative to the money at the day's start: the end, the lowest and highest mark, and the deepest
    fall from a mark reached earlier the same day."""
    c = np.cumprod(1.0 + r - cut, axis=1)
    run = np.maximum.accumulate(np.c_[np.ones(len(c)), c], axis=1)[:, 1:]
    return c[:, -1], c.min(1), c.max(1), (c / run).min(1)


def draws(n_days: int) -> np.ndarray:
    rng = np.random.default_rng(SEED)
    days = 365 * YEARS
    nb = int(np.ceil(days / BLOCK))
    starts = rng.integers(0, n_days - BLOCK + 1, size=(nb, PATHS))
    return (np.repeat(starts, BLOCK, axis=0) + np.tile(np.arange(BLOCK), nb)[:, None])[:days]      # days x paths


def walk(D: np.ndarray, pk: tuple) -> dict:
    end, low, high, inside = pk
    n = D.shape[1]
    e, p = np.ones(n), np.ones(n)
    dead, fin = np.zeros(n, bool), np.zeros(n)
    keep = 1.0 - STOP
    for d in D:
        hit = ~dead & ((e * low[d] <= keep * p) | (inside[d] <= keep))
        fin[hit] = np.log(keep * np.maximum(p[hit], 1e-12))
        dead |= hit
        p = np.maximum(p, e * high[d])
        e = e * end[d]
    fin[~dead] = np.log(e[~dead])
    return {"typical": float(np.exp(fin.mean() / YEARS) - 1.0), "middle": float(np.exp(np.median(fin) / YEARS) - 1.0),
            "retired": float(dead.mean()), "loss": float((fin < 0).mean())}


def table(fz: dict, name: str, book_path: Path) -> dict:
    d = fz[name]
    scales = {"half": 0.5 * float(d["scale"]), "official": float(d["scale"])}
    if (d.get("other_sizes") or {}).get("35%"):
        scales["35%"] = float(d["other_sizes"]["35%"]["scale"])
    eq, info = accounts(book_path, scales)
    R = {s: by_day(eq[s], info["start_equity"]) for s in scales}
    D = draws(len(R["official"]))
    rows, best = {}, {}
    for f in F_GRID:
        key = f"{f:.2f}"
        rows[key] = {s: walk(D, pack(R[s], (1.0 - f) * float(R[s].mean()))) for s in scales}
        best[key] = max(scales, key=lambda s: rows[key][s]["typical"])
    return {"book": name, "scale_official": float(d["scale"]), "sizes_times_official": {s: scales[s] / float(d["scale"]) for s in scales},
            "past_sharpe": float(d["sharpe"]), "past_growth": float(d["cagr"]), "days_drawn_from": int(len(R["official"])),
            "engine": info["stats"], "rows": rows, "best": best}


def believed(past_sharpe: float, sealed_sharpe: float) -> tuple[float, float]:
    ratio = float(np.clip(sealed_sharpe / past_sharpe, -1.0, 1.5)) if past_sharpe > 0 else 0.0
    return (1.0 - W_NEW) * PRIOR + W_NEW * ratio, ratio


def on_grid(f: float) -> str:
    return f"{max(F_GRID[0], min(F_GRID[-1], np.floor(f / 0.05 + 1e-9) * 0.05)):.2f}"


def decide(rule: dict, s: dict) -> dict:
    """The size the fixed rule gives for this sealed result (items 19 c, 21 c-d, 22)."""
    t = rule["tables"][rule["recommended_book"]]
    f, ratio = believed(t["past_sharpe"], float(s["stats"]["sharpe"]))
    row = on_grid(f)
    size, note = t["best"][row], ""
    if s.get("verdict") in ("FAILED", "NOT VALID"):
        size, note = "withdrawn", f"the book's mark is {s['verdict']} (item 19 c)"
    elif size == "35%" and float(((s.get("other_sizes") or {}).get("35%") or {}).get("drop_inbar", 0.0)) < -0.35:
        size, note = "official", "the 35% size fell more than 35% in the new year: one size down (item 21 d)"
    k = t["sizes_times_official"].get(size)
    return {"sealed_sharpe": float(s["stats"]["sharpe"]), "past_sharpe": t["past_sharpe"], "ratio": ratio, "believed_share": f, "row": row,
            "size": size, "note": note, "scale": None if k is None else t["scale_official"] * k,
            "table_is_of_this_freeze": rule.get("freeze_sha256") == freeze_sha()}


def pct(x, d=0):
    return f"{100 * x:+.{d}f}%"


def markdown(t: dict) -> str:
    sizes = list(t["sizes_times_official"])
    head = "| share of the past edge that lasts | " + " | ".join(
        f"{s} (x{t['scale_official'] * k:.2f}): growth a year, retired" for s, k in t["sizes_times_official"].items()) + " | best |"
    md = [f"**{t['book']}** (past Sharpe {t['past_sharpe']:.2f}; retired at 35% under the highest 5-minute mark; three years, "
          f"{PATHS} paths drawn from {t['days_drawn_from']} past days)", "", head, "|" + "---|" * (len(sizes) + 2)]
    for f, row in t["rows"].items():
        md.append(f"| {float(f):.2f} | " + " | ".join(f"{pct(row[s]['typical'])}, {100 * row[s]['retired']:.0f}%" for s in sizes)
                  + f" | {t['best'][f]} |")
    return "\n".join(md)


def main() -> None:
    argv = sys.argv[1:]
    fz = json.loads(FREEZE.read_text(encoding="utf-8"))
    if "--apply" in argv:
        rule = json.loads(OUT.with_suffix(".json").read_text(encoding="utf-8"))
        name = rule["recommended_book"]
        s = json.loads((SEALED / f"{name}.json").read_text(encoding="utf-8"))
        o = decide(rule, s)
        print(f"{name}: verdict {s['verdict']}; sealed Sharpe {o['sealed_sharpe']:.2f} against past {o['past_sharpe']:.2f} "
              f"(ratio {o['ratio']:.2f}) -> believed share {o['believed_share']:.3f} -> table row {o['row']} -> size: {o['size']}"
              + (f" [{o['note']}]" if o["note"] else "") + ("" if o["table_is_of_this_freeze"] else "   !! THE TABLE WAS NOT MADE FROM THIS FREEZE"))
        return
    if not TRIAL and SEALED.exists() and any(SEALED.glob("*.json")):
        raise SystemExit("refused: the sealed year has been opened; the size table is fixed and may not be made again")
    books = ROOT / (argv[argv.index("--books") + 1] if "--books" in argv else ("scratch/_main/books_trial14" if TRIAL else "books"))
    name = recommended(fz)
    print(f"recommended book by item 20 (c): {name}   (books folder: {books.relative_to(ROOT)})", flush=True)
    t = table(fz, name, books / f"{name}.json")
    out = {"made_utc": pd.Timestamp.now(tz="UTC").isoformat(), "from": f"results/freeze/{TAG}.json", "freeze_sha256": freeze_sha(),
           "books_folder": str(books.relative_to(ROOT)).replace("\\", "/"), "recommended_book": name,
           "rule": {"prior_share": PRIOR, "weight_of_the_sealed_year": W_NEW, "ratio_kept_inside": [-1.0, 1.5], "stop": STOP,
                    "years": YEARS, "paths": PATHS, "block_days": BLOCK, "seed": SEED,
                    "pick": "best typical growth among the three sizes at the believed share, rounded down to the 0.05 grid"},
           "tables": {name: t}}
    OUT.with_suffix(".json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    md = [f"Recommended book by item 20 (c): **{name}**", "", markdown(t), ""]
    lines = []
    for label, sealed_sharpe in (("the new year as good as the past", t["past_sharpe"]), ("half as good", 0.5 * t["past_sharpe"]),
                                 ("Sharpe 1.0", 1.0), ("Sharpe 0.5", 0.5), ("Sharpe 0", 0.0), ("Sharpe -1.0", -1.0)):
        f, _ = believed(t["past_sharpe"], sealed_sharpe)
        lines.append(f"- {label}: believed share {f:.3f}, table row {on_grid(f)}, size **{t['best'][on_grid(f)]}**")
    md += ["What the rule gives for a few possible new years (before FAILED / NOT VALID are looked at):", *lines, ""]
    OUT.with_suffix(".md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
