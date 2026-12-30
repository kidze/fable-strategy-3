"""Books, the freeze and the sealed runner: the faults the independent review found (2026-12-26) stay fixed."""
from __future__ import annotations

import json
import sys
import textwrap
import types

import numpy as np
import pandas as pd
import pytest

from lab import book, freeze, sealed
from lab import config as cfg

needs_panels = pytest.mark.skipif(not (cfg.PANELS / "ts.npy").exists(), reason="panels not built")


def days(n, start="2024-01-01"):
    return pd.date_range(start, periods=n, freq="1D", tz="UTC")


# ---------------------------------------------------------------- book

@needs_panels
def test_one_part_book_keeps_the_strategys_own_rows(tmp_path):
    p = tmp_path / "s.py"
    p.write_text(textwrap.dedent("""
        import numpy as np, pandas as pd
        META = {"family": "t", "name": "x", "desc": "test", "params": {}}
        def make_weights(ctx):
            c = ctx.close("1d")[["btc", "eth"]].iloc[-40:]
            w = pd.DataFrame(np.nan, index=c.index, columns=["btc", "eth"])
            w.iloc[::5, 0] = 0.5                      # btc decided every fifth day; eth never: NaN = leave alone
            return w
        """), encoding="utf-8")
    from lab.data import Ctx
    one = book.build([book.Part(str(p), alloc=2.0)], Ctx("dev"))
    assert one["eth"].isna().all() and one["btc"].isna().sum() == 32          # not forward-filled
    assert np.allclose(one["btc"].dropna(), 1.0)
    two = book.build([book.Part(str(p), 1.0), book.Part(str(p), 1.0)], Ctx("dev"))
    assert not two.isna().any().any()                                        # a mix holds standing targets


def test_a_mix_nets_spot_against_a_short_perpetual_of_the_same_coin():
    i = days(3)
    a = pd.DataFrame({"btc:spot": [0.3, 0.3]}, index=i[:2])
    b = pd.DataFrame({"btc": [-0.2, 0.5], "eth": [0.1, 0.1]}, index=i[1:])
    m = book.combine([(a, 1.0), (b, 1.0)])
    assert np.allclose(m["btc:spot"], [0.3, 0.1, 0.3]) and np.allclose(m["btc"], [0.0, 0.0, 0.5])
    assert np.allclose(m["eth"], [0.0, 0.1, 0.1])
    big_short = book.combine([(a, 1.0), (pd.DataFrame({"btc": [-0.5]}, index=i[:1]), 1.0)])
    assert np.allclose(big_short["btc:spot"], 0.0) and np.allclose(big_short["btc"], -0.2)


def test_weights_hash_is_stable_and_notices_a_change():
    i = days(3)
    w = pd.DataFrame({"btc": [0.1, np.nan, -0.0], "eth:spot": [0.3, 0.3, 0.1]}, index=i)
    w2 = w.copy()
    w2.iloc[1, 0] = -np.nan                                     # another bit pattern of "missing"
    w2.iloc[2, 0] = 0.0
    assert book.weights_sha(w) == book.weights_sha(w2)
    assert book.weights_sha(w, i[1]) == book.weights_sha(w.iloc[:2])
    w3 = w.copy()
    w3.iloc[0, 1] = 0.3000001
    assert book.weights_sha(w) != book.weights_sha(w3)
    assert book.weights_sha(w) != book.weights_sha(w.rename(columns={"btc": "sol"}))


def test_the_judge_hash_ignores_the_freeze_tools_and_the_book_hash_does_not():
    assert len(book.lab_sha()) == 64 and book.lab_sha() != book.judge_sha()
    assert "freeze.py" in book.NOT_THE_JUDGE and "freeze.py" not in book.REPORT_ONLY
    assert "engine.py" not in book.NOT_THE_JUDGE and "marks.py" not in book.NOT_THE_JUDGE


# ---------------------------------------------------------------- freeze

def test_plan_is_the_lower_of_walk_forward_and_haircut():
    hair = freeze.plan_of(2.0, 0.25, 0.25, None)
    assert hair["binding"] == "haircut" and abs(hair["sharpe"] - 0.5) < 1e-12 and abs(hair["factor"] - 0.25) < 1e-12
    assert freeze.plan_of(2.0, 0.25, 0.25, 1.2)["binding"] == "haircut"
    wf = freeze.plan_of(2.0, 0.25, 0.25, 0.17)
    assert wf["binding"] == "walk-forward" and abs(wf["sharpe"] - 0.17) < 1e-12 and abs(wf["factor"] - 0.085) < 1e-12
    assert wf["growth"] < hair["growth"]
    assert freeze.plan_of(2.0, 0.25, 0.25, -0.1)["growth"] < 0


def test_largest_positions_and_the_squeeze_stress():
    i = days(4)
    w = pd.DataFrame({"btc": [0.2, np.nan, -0.1, 0.0], "btc:spot": [0.3, 0.3, 0.0, 0.0],
                      "doge": [0.0, -0.4, -0.4, 0.0], "sol": [0.0, -0.1, 0.0, 0.0]}, index=i)
    r = freeze.largest_positions(w, 2.0, start=i[0])
    assert r["largest_long_coin"] == "btc" and abs(r["largest_long"] - 1.0) < 1e-12          # 0.2 perp + 0.3 spot, x2
    assert r["largest_short_coin"] == "doge" and abs(r["largest_short"] + 0.8) < 1e-12
    assert abs(r["loss_if_largest_short_doubles"] + 0.8) < 1e-12
    assert abs(r["largest_total_short"] + 1.0) < 1e-12                                        # doge -0.8, btc -0.2
    flat = freeze.largest_positions(w[["btc:spot"]], 1.0, start=i[0])
    assert flat["largest_short"] == 0.0 and flat["loss_if_largest_short_doubles"] == 0.0


def test_spot_loan_is_measured_on_its_own_window():
    i = days(10)
    w = pd.DataFrame({"btc:spot": [1.5] * 5 + [0.5] * 5}, index=i)
    whole = freeze.borrow_drag(w, 1.0, start=i[0], end=i[-1])
    assert abs(whole["share_of_days_above_1"] - 0.5) < 1e-12 and abs(whole["drag_per_year"] - 0.025) < 1e-12
    late = freeze.borrow_drag(w, 1.0, start=i[5], end=i[-1])
    assert late["drag_per_year"] == 0.0 and abs(late["avg_spot"] - 0.5) < 1e-12
    after = freeze.borrow_drag(w, 1.0, start=i[-1] + pd.Timedelta(days=40), end=i[-1] + pd.Timedelta(days=50))
    assert abs(after["avg_spot"] - 0.5) < 1e-12                       # the last target stands; never nan
    assert freeze.borrow_drag(w.rename(columns={"btc:spot": "btc"}), 1.0)["drag_per_year"] == 0.0


def test_a_finalist_needs_fresh_passing_marks_and_a_walk_forward_figure(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    (tmp_path / "results" / "marks").mkdir(parents=True)
    f = {"name": "x", "file": "strategies/fam/final.py"}
    assert "never judged" in freeze.entry_problems(f)[0]
    j = tmp_path / "results" / "marks" / "fam.final.json"
    monkeypatch.setattr(freeze, "judge_sha", lambda: "now")
    j.write_text(json.dumps({"is_candidate": False, "failed": ["g"], "judge_sha": "old", "official": {"scale": 1.2}}))
    assert len(freeze.entry_problems(f)) == 3
    j.write_text(json.dumps({"is_candidate": True, "judge_sha": "now", "official": {"scale": 1.2}}))
    assert freeze.entry_problems({**f, "wf_sharpe": 0.4}) == []
    assert freeze.entry_problems({**f, "wf_note": "no blind walk-forward exists"}) == []
    assert freeze.entry_problems(f, finalist=False) == [] and freeze.judge_scale(f["file"]) == 1.2


# ---------------------------------------------------------------- sealed

def test_verdict_marks():
    assert sealed.verdict(0.20, -0.30) == "CONFIRMED"
    assert sealed.verdict(0.10, -0.30) == "NOT CONFIRMED"            # growth / drop below 0.5
    assert sealed.verdict(-0.05, -0.10) == "NOT CONFIRMED"
    assert sealed.verdict(0.50, -0.36) == "FAILED" and sealed.verdict(-0.16, -0.20) == "FAILED"


def test_git_that_does_not_answer_is_not_clean(monkeypatch):
    monkeypatch.setattr(sealed.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=128, stdout="", stderr="x"))
    assert sealed._git_clean()[0] is False
    monkeypatch.setattr(sealed.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="", stderr=""))
    assert sealed._git_clean()[0] is False                           # no HEAD hash
    answers = iter([types.SimpleNamespace(returncode=0, stdout="", stderr=""),
                    types.SimpleNamespace(returncode=0, stdout="a" * 40 + "\n", stderr="")])
    monkeypatch.setattr(sealed.subprocess, "run", lambda *a, **k: next(answers))
    assert sealed._git_clean() == (True, "a" * 40)


def test_the_past_is_compared_both_ways():
    i = days(6)
    cut = i[3]
    wd = pd.DataFrame({"btc": [1.0, np.nan, -1.0, 0.5]}, index=i[:4])
    wf = pd.DataFrame({"btc": [1.0, np.nan, -1.0, 0.5, 0.2, 0.1]}, index=i)
    assert sealed.past_check(wf, wd, cut)[0] == []
    extra = pd.concat([wf, pd.DataFrame({"btc": [-1.0]}, index=[i[1] + pd.Timedelta(hours=1)])]).sort_index()
    assert sealed.past_check(extra, wd, cut)[0]                      # a row before H only in the long run
    assert sealed.past_check(wf, wd.iloc[:3], cut)[0]                # a row before H missing from the research run
    flip = wf.copy()
    flip.iloc[2, 0] = 1.0
    assert sealed.past_check(flip, wd, cut)[0]
    gone = wf.copy()
    gone.iloc[0, 0] = np.nan
    assert sealed.past_check(gone, wd, cut)[0]                       # a target on one side only
    assert sealed.past_check(wf, wd.iloc[:0], cut)[0]                # an empty research run is not "unchanged"
    new_coin = wf.assign(hype=[np.nan, 0.0, np.nan, 0.0, 0.3, 0.3])
    assert sealed.past_check(new_coin, wd, cut)[0] == []             # a coin that first trades after H
    assert sealed.past_check(wf.assign(hype=[0.0, 0.2, 0.0, 0.0, 0.3, 0.3]), wd, cut)[0]


def test_a_result_is_finished_only_with_a_verdict(tmp_path):
    p = tmp_path / "a.json"
    assert not sealed._finished(p)
    p.write_text("", encoding="utf-8")
    assert not sealed._finished(p)                                   # the empty file a power cut leaves
    p.write_text(json.dumps({"book": "a", "error": "boom"}), encoding="utf-8")
    assert not sealed._finished(p)
    sealed._write(p, {"book": "a", "verdict": "CONFIRMED"})
    assert sealed._finished(p) and not p.with_suffix(".tmp").exists()


def _result(name):
    return {"book": name, "verdict": "NOT CONFIRMED", "growth": 0.0, "drop": -0.1, "drop_inbar": -0.1,
            "double_cost": {}, "past_unchanged_by_new_data": True}


def test_the_year_opens_once_and_resume_finishes_only_that_run(tmp_path, monkeypatch):
    (tmp_path / "books").mkdir()
    for n in ("a", "b"):
        (tmp_path / "books" / f"{n}.json").write_text(json.dumps({"name": n, "parts": []}), encoding="utf-8")
    out = tmp_path / "results" / "sealed"
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    monkeypatch.setattr(sealed, "OUT", out)
    monkeypatch.setattr(sealed, "preflight", lambda books, end, verbose=True: [])
    monkeypatch.setattr(sealed, "build_all", lambda books: ({}, []))
    monkeypatch.setattr(sealed.cfg, "T", lambda: pd.Timestamp("2026-12-26", tz="UTC"))
    monkeypatch.setenv("FS3_UNSEAL", "1")
    head = {"v": "a" * 40}
    monkeypatch.setattr(sealed, "_git_clean", lambda: (True, head["v"]))
    ran = []

    def run_book(b, fail=("b",), Wf=None):
        ran.append(b.stem)
        if b.stem in fail:
            raise RuntimeError("crash")
        return _result(b.stem)

    def go(*argv):
        monkeypatch.setattr(sys, "argv", ["sealed", *argv])
        sealed.main()

    monkeypatch.setattr(sealed, "run_book", run_book)
    with pytest.raises(SystemExit):
        go("--resume")                                               # nothing was opened yet
    assert not out.exists()
    go()
    rec = json.loads((out / "DONE.json").read_text(encoding="utf-8"))
    assert rec["freeze_commit"] == "a" * 40 and set(rec["books"]) == {"a.json", "b.json"} and ran == ["a", "b"]
    assert sealed._finished(out / "a.json") and not sealed._finished(out / "b.json")
    assert len((out / "ATTEMPTS.jsonl").read_text(encoding="utf-8").splitlines()) == 2    # the try, and that it opened
    with pytest.raises(SystemExit):
        go()                                                         # a second look is refused
    ran.clear()
    monkeypatch.setattr(sealed, "run_book", lambda b, Wf=None: run_book(b, fail=()))
    head["v"] = "b" * 40
    with pytest.raises(SystemExit):
        go("--resume")                                               # the code moved on since the run
    head["v"] = "a" * 40
    (tmp_path / "books" / "c.json").write_text(json.dumps({"name": "c", "parts": []}), encoding="utf-8")
    with pytest.raises(SystemExit):
        go("--resume")                                               # a book that was not in the run
    (tmp_path / "books" / "c.json").unlink()
    assert ran == []
    go("--resume")
    assert ran == ["b"] and sealed._finished(out / "b.json")         # only the one that had no result
    ran.clear()
    go("--resume")
    assert ran == []


def test_preflight_failure_opens_nothing(tmp_path, monkeypatch):
    (tmp_path / "books").mkdir()
    (tmp_path / "books" / "a.json").write_text(json.dumps({"name": "a", "parts": []}), encoding="utf-8")
    out = tmp_path / "results" / "sealed"
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    monkeypatch.setattr(sealed, "OUT", out)
    monkeypatch.setattr(sealed.cfg, "T", lambda: pd.Timestamp("2026-12-26", tz="UTC"))
    monkeypatch.setattr(sealed, "_git_clean", lambda: (True, "a" * 40))
    monkeypatch.setattr(sealed, "preflight", lambda books, end, verbose=True: ["a: stale"])
    monkeypatch.setattr(sealed, "run_book", lambda b, Wf=None: pytest.fail("must not run"))
    monkeypatch.setattr(sealed, "build_all", lambda books: ({}, []))
    monkeypatch.setenv("FS3_UNSEAL", "1")
    monkeypatch.setattr(sys, "argv", ["sealed"])
    with pytest.raises(SystemExit):
        sealed.main()
    assert not (out / "DONE.json").exists()
    monkeypatch.delenv("FS3_UNSEAL")
    monkeypatch.setattr(sealed, "preflight", lambda books, end, verbose=True: [])
    with pytest.raises(SystemExit):
        sealed.main()                                                # sealed without the switch
    assert not (out / "DONE.json").exists()

def test_a_book_that_cannot_be_built_on_the_whole_data_opens_nothing(tmp_path, monkeypatch):
    (tmp_path / "books").mkdir()
    (tmp_path / "books" / "a.json").write_text(json.dumps({"name": "a", "parts": []}), encoding="utf-8")
    out = tmp_path / "results" / "sealed"
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    monkeypatch.setattr(sealed, "OUT", out)
    monkeypatch.setattr(sealed.cfg, "T", lambda: pd.Timestamp("2026-12-26", tz="UTC"))
    monkeypatch.setattr(sealed, "_git_clean", lambda: (True, "a" * 40))
    monkeypatch.setattr(sealed, "preflight", lambda books, end, verbose=True: [])
    monkeypatch.setattr(sealed, "build_all", lambda books: ({}, ["a: KeyError: 'x'"]))
    monkeypatch.setattr(sealed, "run_book", lambda b, Wf=None: pytest.fail("must not run"))
    monkeypatch.setenv("FS3_UNSEAL", "1")
    monkeypatch.setattr(sys, "argv", ["sealed"])
    with pytest.raises(SystemExit):
        sealed.main()
    assert not (out / "DONE.json").exists()
    # the try leaves its trace: one line written before the whole data was loaded, one for how it ended
    tries = [json.loads(x) for x in (out / "ATTEMPTS.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(tries) == 2 and tries[0]["freeze_commit"] == "a" * 40 and set(tries[0]["books"]) == {"a.json"}
    assert tries[1]["errors"] == ["a: KeyError: 'x'"]
