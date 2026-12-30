# Review of the freeze tool and the sealed-year tool (2026-12-26, 07:20 UTC)

Files read: PROTOCOL.md, GUIDE.md, lab/freeze.py, sealed.py, book.py, marks.py, engine.py, data.py, metrics.py,
score.py, checks.py, tools.py, longhist.py. My scripts and their output: `scratch/freeze_review/`. Test list: 11
entries (nine finals, two cycle primaries) and 2 baselines. It is a plumbing list, not the real finalists.
Nothing sealed was opened. FS3_UNSEAL was never set. After H, only file time stamps were read.

## Verdict: FIX FIRST. Do not open the sealed year with the tools as they are.

The arithmetic is right: size, shares, correlation, engine and the start at H. The faults are around it: the
sealed tool runs a slightly different book from the one that was sized, nothing ties a frozen book to the lab
code and data, and the once-only lock has holes.

## Must fix

**1. A single-strategy book is sized on one set of targets and run on another.**
`lab/freeze.py` 96-97 and 132-133 (raw targets) against `lab/sealed.py` 69 -> `lab/book.py` 61-69 (`build`).
In a strategy file an empty target means "leave that coin alone". `combine` fills it with the last target, so the
account trades back to that target at every row. Freeze sizes the first kind, the sealed run trades the second.
Same frozen size, research years:

| book | as frozen: growth / in-bar drop | rebuilt from its stored json |
|---|---|---|
| trend_slow/final | +37.9% / 25.0% | +33.3% / 24.5% |
| volatility/final | +17.1% / 25.0% | +18.3% / 26.2% |
| intraday_momo/final | +50.1% / 24.9% | +50.2% / 24.8% |

The other ten books, and the mix, come back identical (weights and equity).
Smallest fix, in `build`: with ONE part return `weights_of(part, ctx) * part.alloc` without `combine`. That keeps
the rule the judge and the auditors looked at. The mix is sized and run the same way, so it may stay as it is.

**2. A frozen book does not notice that the lab code or the data changed.**
`lab/book.py` 35-43 and 158-167; `lab/sealed.py` 46-53 and 170-187. The hash covers the strategy file and the
`_*.py` files beside it. It does not cover lab/, helpers in other folders, or anything under data/. The git check
only asks whether everything is committed, so a lab change committed after the freeze passes. data/ is git-ignored.
This happened during the review: I wrote books at 14:08 local, lab/tools.py, marks.py and data.py changed at
14:11, and every book still loads without a word:

| book | frozen past | past now, same book file |
|---|---|---|
| found_trend | +49.5% | +55.4% |
| carry_funding | +31.5% | +36.9% |
| xsection | +64.9% | +74.5% |
| mix | +128.0% | +141.9% |

Smallest fix: at freeze, store a hash of each book's research-year weights, its past in-bar drop, and a hash of
lab/*.py. In `preflight`, rebuild the book on Ctx("dev"), re-run it at the frozen size and refuse if the hashes or
`past_growth` / drop differ (more than 1e-6). This also catches changed data, and it would have caught item 1.

**3. The once-only lock and --resume (`lab/sealed.py` 226-250). Found by reading; I did not run this branch.**
 a. A book that errors gets a result file (248-249), and resume skips every book that has a file (240). After a
    one-off error (memory, a locked file) that book can never be finished with the tool.
 b. `--resume` without DONE.json passes the check at 228, runs every book, and never writes DONE.json. A later
    plain run then opens the year a second time.
 c. Resume takes whatever is in books/ now, not the list stored in DONE.json. A new or resized book, once
    committed, gets a look at the sealed year after others were seen.
 d. Result files are written in place. A power cut can leave an empty or zeroed file, which counts as done.
Smallest fix: resume requires DONE.json; run only books listed there, with the same json hash and the same commit
(store both when opening); "done" = the file parses and holds a `verdict`; write to a .tmp file and `os.replace`.
Write down now that re-running an errored book is allowed only if no figure of it was printed.

**4. The git check says "clean" when git itself fails (`lab/sealed.py` 48-51).**
The return code is ignored and empty output counts as clean. With a simulated git failure (code 128, nothing on
stdout) `_git_clean()` returned `(True, '')`. Fix: clean only if both calls return 0 and HEAD is 40 characters.

**5. "Past unchanged" can pass when it should fail, and a failure changes nothing (`lab/sealed.py` 71-82, 92).**
The long run is re-indexed to the short run's rows, so a decision before H that exists ONLY in the long run is
dropped without notice. My case: an extra row before H flipping long to short gives `(True, 0.0)`. An empty
research run also passes. A row missing from the long run is caught. And when the check does fail, the book still
gets CONFIRMED or FAILED. Fix: use `lab.checks._compare(Wf, Wd, dev.end, 1e-9)`, which looks both ways, and set
the verdict to "NOT VALID" when it reports a problem. Decide that rule before opening.

**6. The plan figure is only half of PROTOCOL section 9 (`lab/freeze.py` 111-122, 157-159).**
The protocol says plan = the LOWER of (i) the family's walk-forward result and (ii) past Sharpe x factor. Only
(ii) is computed, yet it is stored as `plan_growth`. (ii) itself is right (rebuilt by hand; the cut is applied to
the average return, the risk is kept). For some families (i) may be the lower one: the journal gives xsection's
strict family walk-forward as about +1.5% a year, against a stored plan of +9.2%. Fix: a `walk_forward` field per
finalist in the list, resized to its official size; plan = the lower; refuse `--write` when it is missing (or an
explicit "none" with a reason). State the rule for the mix too (for example each part capped the same way).

**7. The preflight would block the real run on a false alarm (`lab/sealed.py` 162).**
macro/dff ends 2026-12-22 (age 4.2 days, allowed 3.0): the Fed funds rate comes out a working day late and T falls
on the Christmas weekend. macro_fed reads it, one stale series stops ALL books, and there is no way past it. Fix:
raise the floor from 3 to 5 days, or refresh that series before the freeze. Do not add a "skip the check" switch.

## Should fix

1. **Spot against a short perpetual inside the mix.** The judge refuses such a book (PROTOCOL, 06:40 (6)); the mix
   is never checked. In my test mix, BTC spot is held against a short BTC perpetual in 15.6% of rows: 3% of the
   account on average, 23% at most. Report it in freeze.py and settle in PROTOCOL, before the freeze, what is
   allowed. Spot and perpetual do not net out in a real account.
2. **Freeze does not check that a finalist passed.** carry_funding/final was accepted while its marks file said
   "failed g". `judge_scale` returns None (no size limit) when the file is missing, and uses it when it is older
   than the lab code. At 14:16 local, five of my eleven entries still had marks from before the 14:11 change
   (carry_funding, intraday_momo, volatility, cycle_clock, cycle_value). Refuse `--write` unless
   `is_candidate` is true and the marks are newer than the strategy file and lab/.
3. **Spot loan.** The sealed figure and verdict do not subtract the 10% a year; it is only shown beside them. Say
   before opening which figure the verdict uses. `borrow_drag` is also averaged over the whole target history (from
   2012 or 2016), not from 2020-10: BTC cycle 0.03% a year shown, 0.04% true. In the sealed tool it starts 30 days
   before H, so a book whose last row is older gives nan. Use all rows, fill forward, then cut to the window.
4. **Coverage rule blind spots.** Files read around `ctx.ext` are not recorded (tested: a direct read_parquet was
   missed). No current entry does this. Only the age of the last row is checked, not holes inside the year, nor
   columns that stop early. fomc_events may be 168 days old and still pass. I checked stamps for holes and counts
   by hand: no holes; 8 Fed meetings, 12 CPI and 12 jobs releases in the sealed year; panels end exactly at T.
   A wide-universe book also needs its store checked.
5. **Leftover files.** `--write` does not clear books/, so a book from an earlier freeze would be run too. A dry run
   overwrites results/freeze/freeze.json and curves.parquet. Write the real freeze to its own file and make the
   sealed run check books/ against it. Refuse duplicate names (one called "mix" would be overwritten).
6. **FS3_UNSEAL stays set in the PowerShell window** and lifts the seal for anything started there later
   (`lab.run --scope full` too). Use a fresh window and close it afterwards.
7. **First bar without trades.** If a coin has no valid bar at a fill, the order is dropped, not retried (tested on
   the first bar: 0 orders for the whole run). No major had such a bar from 2021 to H. Low risk, worth one line.
8. The "35%" size is limited to 1.4 x the judge's size, so it gives 33 to 35%, not 35%. Label it so.
9. The rehearsal prints CONFIRMED for a year the sizes were fitted on. Print "rehearsal, no verdict" instead.
10. DONE.json: open it with mode "x", so two runs started together cannot both pass.

## What was checked and is right

- **Size.** Own account replay (written from PROTOCOL section 3, not from the engine) with own search:
  trend_slow x1.039 (freeze 1.038), carry_funding 1.333 (1.333), xsection 1.769 (1.761), intraday_momo 0.912
  (0.906), mix 2.512 (2.512). Growth and drop agree to 0.01 points. The small gaps are the judge's 1% search step.
- **Order, filter, shares.** Order = weaker-half Calmar at official size. Correlation = daily returns of the
  account curves at official size, 2020-10-01 to H; own figures agree to rounding (0.0005). Left out: macro_fed
  (0.84 with found_trend), carry_funding (0.77 with xsection), trend_slow (0.79), btc_value (0.79). Shares =
  1 / daily volatility, sum 1.
- **Mix.** Rebuilt from mix.json alone: weights and equity identical. Shares are applied once. At 400 random
  moments every mix target equals my hand sum of the parts' standing targets, so a part's target does persist when
  another part writes a row. The mix re-trades parts to target at the other parts' rows; it is sized that way too.
- **Gross cap.** Mix targets peak at 1.84 (2.66 at the 35% size), so the cap of 3 was never touched here. Above 3
  the engine shrinks everything in proportion.
- **Sealed run.** Sizes, shares and settings come from the frozen file only; nothing is fitted on the sealed year.
  The verdict function matches section 8 (it uses the harsh in-bar drop, the stricter reading).
- **The seam.** First bar opens at H (05:05), first mark 05:10, last mark T. Decisions up to H - 5 minutes are bought
  at the first open with costs; one stamped H fills at 05:10. No funding is charged on a position not yet held (tested
  with a start on a settlement). A fresh account at H and the same year inside the long account differ by 0.07 points
  at most over six books, so the way of starting is fair.
- **Two helper files named `_core.py`** do not collide: only intraday_momo imports it by its bare name.
- **Tests.** 40 passed, 5 skipped. None covers book.py, freeze.py or sealed.py; add one per must-fix.

## Is the rehearsal the real path?

`run_book` is the same code, with four differences: Ctx("dev") cut one year earlier in place of dev/full; H and T;
the output folder; the `rehearsal` flag. None changes the arithmetic. NOT rehearsed: everything in `main()` (git
check, preflight, DONE.json, resume), which is where items 3, 4 and 7 are. Also not exercised: the switch of the
SOL panel from spot to perpetual data in 2026-05, inside the sealed year.

## Order of work

Fix 1 to 7, finish judging with the current lab code, commit, freeze, commit books/, preflight, rehearse, and only
then open. Any lab change after the freeze means a new freeze.
