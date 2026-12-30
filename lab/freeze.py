"""Size the finalists, build the mix, and (with --write) freeze them as books.

    python -m lab.freeze journal/finalists.json            # dry run: table + results/freeze/dry.json
    python -m lab.freeze journal/finalists.json --write    # also writes books/<name>.json and
                                                           # results/freeze/freeze.json; commit, THEN the sealed year
    ... --write --books scratch/<folder>                   # trial books for the rehearsal (table in dry.json)

finalists.json:
    {"finalists": [{"name": "found_trend", "file": "strategies/found_trend/final.py", "haircut": 0.25,
                    "wf_sharpe": 0.54, "wf_note": "where that figure comes from"}, ...],
     "baselines": [{"name": "base_trend", "file": "strategies/_baselines/trend_plain.py"}, ...]}
  wf_sharpe = Sharpe ratio of the walk-forward-picked result of the entry's family (PROTOCOL 9 (i));
  null only together with a wf_note that says why there is none.

Rules (PROTOCOL sections 7-9 and Additions):
  * every book lives in ONE account on the 5-minute grid from 2020-10-01 to the seal;
  * official size: the worst drop on the harsh in-bar mark is 25%, never larger than the size the judge found
    for the entry (long-history files: their longer window). The 20% and 35% sizes are shown beside it; where
    the judge's size is the limit they are 0.8 and 1.4 times that size, so their drop can be smaller than named;
  * the mix: finalists in the order of their weaker-half Calmar, skipping one whose daily results correlate
    0.7 or more with one already taken; shares in inverse proportion to daily volatility; then the whole
    mix is sized to the same 25%. Spot of a coin held against another part's short perpetual of the same coin
    is netted (lab.book.net_spot_against_short);
  * plan figure: plan Sharpe = the LOWER of (i) the family's walk-forward Sharpe and (ii) past Sharpe times the
    haircut (0.45 for a classical published kind of rule, 0.25 for one invented here); growth = that Sharpe at
    the book's own volatility. The mix: each part's average daily result is cut by its own factor
    (plan Sharpe / past Sharpe), the risk is left as it was;
  * spot held above 1.0 of the account needs a loan: 10% a year on the excess, reported as a drag;
  * largest single-coin holdings and the squeeze stress are reported for every finalist and the mix;
  * --write needs, for every finalist: the judge's marks made with the current lab code, all seven passed;
    a walk-forward figure or a stated reason; unique names. Old books in the folder are removed.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import pandas as pd

from . import config as cfg
from .book import (Part, correlations, daily_curve, describe, equal_risk, judge_sha, lab_sha, pick_uncorrelated,
                   plan_growth, run, save_spec, size_to_drop, stack, weights_of, weights_sha)
from .data import Ctx
from .marks import since
from .score import DEV_START

BORROW_RATE = 0.10
TARGET = 0.25


def _utc(x) -> pd.Timestamp:
    t = pd.Timestamp(x)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def judge_marks(file: str) -> dict | None:
    """What the judge recorded for this entry (None if it was never judged)."""
    p = Path(file)
    j = cfg.ROOT / "results" / "marks" / f"{p.parent.name}.{p.stem}.json"
    if not j.exists():
        return None
    try:
        return json.loads(j.read_text(encoding="utf-8"))
    except ValueError:
        return None


def judge_scale(file: str) -> float | None:
    """The official size the judge recorded for this entry (None if it was never judged)."""
    try:
        return float((judge_marks(file) or {})["official"]["scale"])
    except (KeyError, TypeError, ValueError):
        return None


def entry_problems(f: dict, finalist: bool = True) -> list[str]:
    """Why this entry may not be frozen yet (an empty list = it may)."""
    m = judge_marks(f["file"])
    if m is None:
        return ["never judged (python -m lab.marks <file>)"]
    out = []
    if finalist and not m.get("is_candidate"):
        out.append(f"not a candidate: failed {m.get('failed')}, not computed {m.get('not_computed')}")
    if m.get("judge_sha") != judge_sha():
        out.append("its marks were made with older lab code: judge it again")
    if finalist and f.get("wf_sharpe") is None and not f.get("wf_note"):
        out.append("no walk-forward figure and no stated reason (wf_sharpe / wf_note)")
    return out


def _standing(s, start, end):
    """The standing value on every day from start to end (the last one set at or before that day)."""
    days = pd.date_range(_utc(start), _utc(end), freq="1D")
    if not len(days):
        return s.iloc[:0]
    return s.reindex(s.index.union(days)).ffill().reindex(days).fillna(0.0)


def borrow_drag(W: pd.DataFrame, scale: float, start=None, end=None) -> dict:
    """Spot held above the account's own money, from the standing targets, daily over start..end
    (default: the research window from 2020-10-01 to the last decision)."""
    zero = {"avg_spot": 0.0, "max_spot": 0.0, "share_of_days_above_1": 0.0, "drag_per_year": 0.0}
    spot = [c for c in W.columns if str(c).endswith(":spot")]
    if not spot or not len(W):
        return zero
    s = W[spot].ffill().fillna(0.0).clip(lower=0).sum(axis=1) * scale
    lvl = _standing(s, start if start is not None else DEV_START, end if end is not None else s.index[-1])
    if not len(lvl):
        return zero
    over = (lvl - 1.0).clip(lower=0)
    return {"avg_spot": float(lvl.mean()), "max_spot": float(lvl.max()),
            "share_of_days_above_1": float((over > 0).mean()), "drag_per_year": float(over.mean() * BORROW_RATE)}


def largest_positions(W: pd.DataFrame, scale: float, start=DEV_START, end=None) -> dict:
    """Largest single-coin holdings as a share of the account, from the standing targets at this size (spot and
    perpetual of one coin count together), and the squeeze stress: what the account loses if the coin of its
    largest short doubles in a day, before any reaction (PROTOCOL Additions, 07:04 f)."""
    zero = {"largest_long": 0.0, "largest_long_coin": None, "largest_long_at": None, "largest_short": 0.0,
            "largest_short_coin": None, "largest_short_at": None, "largest_total_short": 0.0,
            "loss_if_largest_short_doubles": 0.0, "loss_if_all_shorts_rise_50pct": 0.0}
    if not len(W):
        return zero
    a = _utc(start)
    S = W.ffill().fillna(0.0) * scale
    S = S.reindex(S.index.union([a])).ffill().fillna(0.0)
    S = S.loc[S.index >= a]
    if end is not None:
        S = S.loc[S.index <= _utc(end)]
    if not len(S):
        return zero
    N = S.T.groupby([str(c).split(":")[0] for c in S.columns]).sum().T
    hi, lo = N.max(), N.min()
    cl, cs = hi.idxmax(), lo.idxmin()
    total_short = N.clip(upper=0).sum(axis=1)
    out = dict(zero)
    if hi.max() > 0:
        out.update(largest_long=float(hi.max()), largest_long_coin=str(cl), largest_long_at=str(N[cl].idxmax()))
    if lo.min() < 0:
        out.update(largest_short=float(lo.min()), largest_short_coin=str(cs), largest_short_at=str(N[cs].idxmin()),
                   largest_total_short=float(total_short.min()), loss_if_largest_short_doubles=float(lo.min()),
                   loss_if_all_shorts_rise_50pct=float(0.5 * total_short.min()))
    return out


def row(name: str, W: pd.DataFrame, ctx: Ctx, cap: float | None = None, sizes=(0.20, 0.35)) -> tuple[dict, pd.Series]:
    s, r = size_to_drop(W, ctx, target=TARGET)
    limited = cap is not None and cap < s
    if limited:
        s, r = cap, run(W, ctx, scale=cap)
    d = describe(r, boot=True)
    h = d["halves"]
    d["scale"] = s
    d["limited_by_the_judges_size"] = bool(limited)
    d["weaker_half_calmar"] = min(h["first"]["calmar"], h["second"]["calmar"])
    d["since_2022"] = since(r.equity, "2022-01-01")
    d["since_2023"] = since(r.equity, "2023-01-01")
    d["borrow"] = borrow_drag(W, s, start=DEV_START, end=ctx.end)
    d["cagr_after_spot_loan"] = d["cagr"] - d["borrow"]["drag_per_year"]
    d["largest"] = largest_positions(W, s, start=DEV_START, end=ctx.end)
    d["other_sizes"] = {}
    for t in sizes:
        s2, r2 = size_to_drop(W, ctx, target=t)
        if cap is not None and cap * t / TARGET < s2:
            s2 = cap * t / TARGET
            r2 = run(W, ctx, scale=s2)
        d["other_sizes"][f"{int(t * 100)}%"] = {"scale": s2, "cagr": r2.stats["cagr"],
                                                "mdd_intrabar": r2.stats.get("mdd_intrabar"), "sharpe": r2.stats.get("sharpe")}
    return d, daily_curve(r)


def plan_of(past_sharpe: float, vol: float, haircut: float, wf_sharpe: float | None) -> dict:
    """PROTOCOL 9: the lower of (i) the family's walk-forward Sharpe and (ii) past Sharpe x haircut."""
    by_haircut = past_sharpe * haircut
    sharpe, binding = by_haircut, "haircut"
    if wf_sharpe is not None and wf_sharpe < by_haircut:
        sharpe, binding = float(wf_sharpe), "walk-forward"
    return {"sharpe": sharpe, "growth": plan_growth(sharpe, vol), "binding": binding,
            "factor": (sharpe / past_sharpe) if past_sharpe > 0 else 0.0,
            "by_haircut": {"sharpe": by_haircut, "growth": plan_growth(by_haircut, vol)},
            "by_walk_forward": None if wf_sharpe is None else {"sharpe": float(wf_sharpe),
                                                               "growth": plan_growth(float(wf_sharpe), vol)}}


def main() -> None:
    argv = sys.argv[1:]
    write = "--write" in argv
    trial = "--books" in argv
    books_arg = argv[argv.index("--books") + 1] if trial else "books"
    files = [a for i, a in enumerate(argv) if not a.startswith("--") and not (i > 0 and argv[i - 1] == "--books")]
    folder = cfg.ROOT / books_arg
    spec = json.loads(Path(files[0]).read_text(encoding="utf-8"))
    names_all = ([f["name"] for f in spec["finalists"]] + [f["name"] for f in spec.get("baselines", [])]
                 + ["mix", "mix_plan", "mix_blind", "mix_plan_blind", "mix_majors", "mix_plan_majors"])
    # finalists whose sealed year is NOT a blind test (PROTOCOL Additions): the reason is kept with the book
    seen = {f["name"]: str(f["seen"]) for f in spec["finalists"] if f.get("seen")}
    # finalists that hold coins of the wide universe (they need a larger account: many small positions)
    wide = {f["name"] for f in spec["finalists"] if f.get("wide")}
    dup = sorted({n for n in names_all if names_all.count(n) > 1})
    if dup:
        sys.exit(f"names used twice: {dup}")
    bad = {f["name"]: entry_problems(f) for f in spec["finalists"]}
    bad.update({f["name"]: entry_problems(f, finalist=False) for f in spec.get("baselines", [])})
    bad = {k: v for k, v in bad.items() if v}
    for k, v in bad.items():
        print(f"  !! {k}: {'; '.join(v)}")
    if bad and write and not trial:
        sys.exit("not frozen: settle the points above first")

    ctx = Ctx("dev")
    t0 = time.time()
    rows, curves, Ws, haircut, wf = {}, {}, {}, {}, {}
    for f in spec["finalists"]:
        k = f["name"]
        W = weights_of(Part(f["file"]), Ctx("dev"))
        d, c = row(k, W, ctx, cap=judge_scale(f["file"]))
        d["file"], d["haircut"] = f["file"], float(f.get("haircut", 0.25))
        d["wf_sharpe"], d["wf_note"], d["seen"], d["wide"] = f.get("wf_sharpe"), f.get("wf_note"), seen.get(k), k in wide
        rows[k], curves[k], Ws[k], haircut[k], wf[k] = d, c, W, d["haircut"], f.get("wf_sharpe")
        d["plan"] = plan_of(d["sharpe"], d["vol"], haircut[k], wf[k])
        print(f"{k:16s} x{d['scale']:.2f}  {100 * d['cagr']:+6.1f}%/yr  in-bar drop {100 * d['mdd_intrabar']:.1f}%  "
              f"Sharpe {d['sharpe']:.2f}  weaker half {d['weaker_half_calmar']:.2f}  "
              f"since 2022 {100 * (d['since_2022'].get('cagr') or 0):+.1f}%  plan {100 * d['plan']['growth']:+.1f}% "
              f"({d['plan']['binding']})  largest short {100 * d['largest']['largest_short']:.0f}%  [{time.time() - t0:.0f}s]",
              flush=True)

    names = list(rows)
    corr = correlations(curves)

    def mix_of(label: str, order_: list[str]) -> dict:
        """Section 7: down the given order, skip a book that correlates 0.7 or more with one already taken,
        equal risk, one account, sized to the same 25%."""
        kept_ = pick_uncorrelated(order_, corr, 0.7)
        shares_ = equal_risk({k: curves[k] for k in kept_})
        allocs = {k: shares_[k] * rows[k]["scale"] for k in kept_}
        W_ = stack([(Ws[k], allocs[k]) for k in kept_])
        d_, c_ = row(label, W_, ctx)
        # plan: each part's average daily result cut by its own factor, the risk as it was
        R = pd.DataFrame({k: curves[k].pct_change() for k in kept_}).dropna()
        mix_r = sum(shares_[k] * R[k] for k in kept_)
        sd = float(mix_r.std())
        plan_mu = sum(shares_[k] * rows[k]["plan"]["factor"] * R[k].mean() for k in kept_)
        d_["plan"] = {"sharpe": float(plan_mu / sd * math.sqrt(365.0)) if sd > 0 else 0.0,
                      "sharpe_of_parts_added_up": float(mix_r.mean() / sd * math.sqrt(365.0)) if sd > 0 else 0.0,
                      "rule": "each part's average daily result times its own factor, the mix's risk as it was"}
        d_["plan"]["growth"] = plan_growth(d_["plan"]["sharpe"], d_["vol"])
        d_["parts"] = {k: {"share": shares_[k], "alloc": allocs[k]} for k in kept_}
        d_["order"], d_["left_out"] = order_, [k for k in order_ if k not in kept_]
        print(f"{label}: order {order_}")
        print(f"  taken: { {k: round(shares_[k], 3) for k in kept_} }   left out (correlation): {d_['left_out']}")
        print(f"{label.upper():16s} x{d_['scale']:.2f}  {100 * d_['cagr']:+6.1f}%/yr  in-bar drop {100 * d_['mdd_intrabar']:.1f}%  "
              f"Sharpe {d_['sharpe']:.2f}  weaker half {d_['weaker_half_calmar']:.2f}  "
              f"since 2022 {100 * (d_['since_2022'].get('cagr') or 0):+.1f}%  plan {100 * d_['plan']['growth']:+.1f}%/yr  "
              f"time at the gross cap {100 * (d_.get('time_at_cap') or 0):.1f}%  "
              f"largest short {100 * d_['largest']['largest_short']:.0f}% ({d_['largest']['largest_short_coin']})  "
              f"[{time.time() - t0:.0f}s]", flush=True)
        return {"d": d_, "curve": c_, "W": W_, "parts": [Part(rows[k]["file"], alloc=allocs[k]) for k in kept_],
                "shares": shares_}

    # THE pre-registered mix (section 7): in the order of the past weaker-half Calmar
    mixes = {"mix": mix_of("mix", sorted(names, key=lambda k: (rows[k]["weaker_half_calmar"], rows[k]["cagr"]), reverse=True))}
    # the second mix (PROTOCOL Additions): in the order of the PLAN Sharpe, without books whose plan is not above zero
    by_plan = sorted((k for k in names if rows[k]["plan"]["sharpe"] > 0), key=lambda k: rows[k]["plan"]["sharpe"], reverse=True)
    if by_plan:
        mixes["mix_plan"] = mix_of("mix_plan", by_plan)
    # the same two rules WITHOUT the finalists whose sealed year is not a blind test: decided before opening, so the
    # report can show each mix with and without them (they are a reading aid, not further tests)
    if seen:
        blind = [k for k in names if k not in seen]
        if blind:
            mixes["mix_blind"] = mix_of("mix_blind", sorted(blind, key=lambda k: (rows[k]["weaker_half_calmar"], rows[k]["cagr"]),
                                                            reverse=True))
        if [k for k in by_plan if k not in seen]:
            mixes["mix_plan_blind"] = mix_of("mix_plan_blind", [k for k in by_plan if k not in seen])
    # the same two rules over the finalists that trade ONLY the lab's seven majors (no wide-universe book): the
    # version a small account can run. Decided before opening (PROTOCOL Additions, item 20).
    if wide:
        majors = [k for k in names if k not in wide]
        if majors:
            mixes["mix_majors"] = mix_of("mix_majors", sorted(majors, key=lambda k: (rows[k]["weaker_half_calmar"], rows[k]["cagr"]),
                                                              reverse=True))
        if [k for k in by_plan if k not in wide]:
            mixes["mix_plan_majors"] = mix_of("mix_plan_majors", [k for k in by_plan if k not in wide])
    base, Wb = {}, {}
    for f in spec.get("baselines", []):
        W = weights_of(Part(f["file"]), Ctx("dev"))
        d, c = row(f["name"], W, ctx, cap=judge_scale(f["file"]))
        d["file"] = f["file"]
        base[f["name"]], curves[f["name"]], Wb[f["name"]] = d, c, W
        print(f"{f['name']:16s} x{d['scale']:.2f}  {100 * d['cagr']:+6.1f}%/yr  Sharpe {d['sharpe']:.2f}  "
              f"since 2022 {100 * (d['since_2022'].get('cagr') or 0):+.1f}%", flush=True)
    for k, m in mixes.items():
        curves[k] = m["curve"]
    call = correlations(curves)

    out = {"made_utc": pd.Timestamp.now(tz="UTC").isoformat(), "target_drop": TARGET, "finalists": rows,
           "mix": mixes["mix"]["d"], "mix_plan": mixes["mix_plan"]["d"] if "mix_plan" in mixes else None,
           "mix_blind": mixes["mix_blind"]["d"] if "mix_blind" in mixes else None,
           "mix_plan_blind": mixes["mix_plan_blind"]["d"] if "mix_plan_blind" in mixes else None,
           "mix_majors": mixes["mix_majors"]["d"] if "mix_majors" in mixes else None,
           "mix_plan_majors": mixes["mix_plan_majors"]["d"] if "mix_plan_majors" in mixes else None,
           "seen": seen, "wide": sorted(wide), "baselines": base,
           "not_settled": bad, "lab_sha": lab_sha(), "judge_sha": judge_sha(),
           "correlation": {a: {b: (None if pd.isna(call.loc[a, b]) else round(float(call.loc[a, b]), 3)) for b in call.columns} for a in call.index}}
    d = cfg.ROOT / "results" / "freeze"
    d.mkdir(parents=True, exist_ok=True)
    tag = "freeze" if (write and not trial) else "dry"
    (d / f"{tag}.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    pd.DataFrame(curves).to_parquet(d / f"{tag}_curves.parquet")
    if write:
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.json"):                       # books of an earlier freeze do not linger
            try:
                is_book = "parts" in json.loads(old.read_text(encoding="utf-8"))
            except ValueError:
                is_book = False
            if is_book:
                old.unlink()
        H, code = cfg.H(), lab_sha()

        def frozen(dd, W):
            return {"other_scales": {k: v["scale"] for k, v in dd["other_sizes"].items()}, "past_growth": dd["cagr"],
                    "past_drop_inbar": dd["mdd_intrabar"], "weights_sha": weights_sha(W, H), "lab_sha": code}

        for k in names:
            save_spec(k, [Part(rows[k]["file"])], rows[k]["scale"],
                      {"kind": "finalist", "haircut": haircut[k], "wf_sharpe": wf[k], "plan_growth": rows[k]["plan"]["growth"],
                       "seen": seen.get(k), **frozen(rows[k], Ws[k])}, folder=folder)
        for k, m in mixes.items():
            save_spec(k, m["parts"], m["d"]["scale"], {"kind": "mix", "plan_growth": m["d"]["plan"]["growth"],
                                                     "shares": m["shares"], **frozen(m["d"], m["W"])}, folder=folder)
        for k, v in base.items():
            save_spec(k, [Part(v["file"])], v["scale"], {"kind": "baseline", **frozen(v, Wb[k])}, folder=folder)
        print(f"books written to {folder}:", ", ".join(names + list(mixes) + list(base)))
    print(f"done in {time.time() - t0:.0f}s; table in results/freeze/{tag}.json")


if __name__ == "__main__":
    main()
