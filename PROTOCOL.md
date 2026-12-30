# PROTOCOL — the rules of this lab, written before any strategy result existed

*Public copy. The rules and dated additions 1 to 22 are as they were; two quotes were replaced by their content.*

Written 2026-12-26, before the first research run. Later changes are added at the bottom with a date
and a reason; nothing above is edited after results are seen.

## 1. Goal

Find the best crypto trading rules: high Calmar and high growth with a worst drop of about -35% at most, held for a day, for weeks or for a whole cycle, on one coin or ten, with any data that gives an edge (cycle, Fed, interest rates, expectations). They must be possible to run through the APIs of the major exchanges.

Ranking order (standing): growth per year compounded as if traded live, then Calmar
(growth / worst drop), then the worst drop itself, then number of orders. Worst drop budget: about -35%.

## 2. What may be traded

- The nine Binance USDT perpetuals of the owner's candle store: BTC ETH SOL XRP ADA DOGE BNB (the
  seven majors, history from 2019-20) and HYPE, FARTCOIN (history from 2025 / late 2024).
  A strategy may use the two late coins but must not depend on them: its result is also shown without them.
- The same coins on the spot market (written `btc:spot`): long only, no funding, spot fee.
- Crypto only. Rates, the Fed, the dollar, stock indices and so on are INPUTS, never traded.
- No tiny coins, nothing that needs speed: every rule must survive orders that arrive minutes late.

## 3. Money rules (lab/engine.py; 19 hand-checked tests in tests/)

- One account. A decision known at time t fills at the open of the first 5-minute bar starting at or
  after t + 5 minutes.
- Cost per fill, market orders: perps 5 bps fee + slippage (BTC 1, ETH 1, SOL 1.5, BNB 1.5, XRP 2,
  DOGE 2, ADA 2.5, HYPE 3, FARTCOIN 5 bps); spot 10 bps fee + the same slippage. If the measured
  order-book costs (venues pack) are higher, the higher figures replace these for every final number.
- Perpetuals pay or receive Binance's real funding at every settlement, on the position held into it.
- The account is marked every 5 minutes. Worst drop is read on these marks, and a second, harsher
  figure uses each bar's low for longs and high for shorts.
- No order under 0.5% of the account (a full close always goes). Sum of |weights| capped at 3.
- If the harsh mark reaches zero, the account is dead.
- Idle dollars earn nothing in every figure.

## 4. Time rules

- T = 2026-12-26 05:05 UTC = end of the data. H = T - 365 days = 2025-12-26 05:05 UTC.
- RESEARCH YEARS = everything known before H. Every idea, sweep and choice uses only these.
- SEALED YEAR = H to T. Opened once, after the finalists and their sizes are frozen and committed.
- Every data row carries the moment it became known; a decision stamped t may use only rows known at t.
  Outside data (macro, on-chain, positioning, flows) uses its publication time, with a safety margin.
- Honest limit: the person running this lab (Claude) has notes from earlier projects of the owner and so
  knows roughly how the sealed year went (a falling market). The sealed year is therefore a check of
  consistency, not a blind exam. The only blind test is the time after T.

## 5. Checks before any number counts

1. Money formula by hand: longs, shorts, positions still open at the end, funding, costs (tests/).
2. The engine against an independently written slow replay on random paths (tests/), and a review of
   engine and timing by a reader who did not write it.
3. Look-ahead test for EVERY strategy (lab/checks.py): the strategy is re-run with the data cut at
   several past moments; every earlier decision must come out identical.
4. Every outside series audited for its publication time by an independent agent.
5. A result that looks too good is audited before it is reported.

## 6. Scoring

- Window for perps: 2020-10-01 to H (all seven majors listed). Slow strategies are also shown on the
  long daily history (BTC from 2012) where the idea allows it.
- Every score is run three times: base costs, double costs, orders one hour late.
- Everything scored goes into results/ledger.jsonl: every strategy and every sweep with ALL its
  variants. Beside any picked variant the report shows the average of everything it was picked from.
- Walk-forward pick: for every sweep, the variant that looked best on the years before each calendar
  year is run on that year; the stitched result is shown as the honest "picked without hindsight" curve.

## 7. Choosing (fixed now)

A variant is a CANDIDATE only if, on the research years:
 a. the look-ahead test passes;
 b. at double costs growth stays above zero and Calmar stays above half of its base value;
 c. with orders 15 minutes late it keeps at least 70% of its growth (one hour late is shown too);
 d. both halves of the window grow, and the weaker half has Calmar of at least 0.3;
 e. it grows in at least 60% of the calendar years and still grows without its best year;
 f. in its sweep at least two thirds of the neighbouring settings grow, and the middle one has at
    least half the pick's Calmar;
 g. its orders are small against the market (under 1% of the coin's traded dollars in that hour
    for a $100,000 account) and it works from a $2,000 account with the exchanges' minimum orders.
Candidates of one family are ranked by the Calmar of their weaker half, then by growth.
FINALISTS = the best candidate of each family (two if they are different ideas, daily correlation
under 0.7).

Books that will be reported:
 - each finalist alone;
 - "the mix": all finalists whose daily results correlate under 0.7, equal risk, in ONE account;
 - the plain trend book (strategies/_baselines/trend_plain.py) and BTC held, as the bars to beat.

Official size of every book: scaled so that its worst drop on the research years, on the harsh
in-bar mark, is 25%. (Room is left because a future drop is usually worse than the worst past one;
sizes for 20% and 35% are shown beside it.)

## 8. The sealed year

After the freeze commit, each finalist and the mix are run once on H to T at their official size.
Fixed marks: CONFIRMED = growth above zero, drop inside -35%, Calmar at least 0.5.
FAILED = drop beyond -35% or a loss beyond -15%. Anything between = NOT CONFIRMED.
No re-tuning afterwards; a second look would not be a test.

## 9. "Past" and "plan"

Every result is given as two numbers together: what the backtest made (past) and what is reasonable to
plan with. Plan = the LOWER of
 (i) the walk-forward-picked result of its family (section 6), and
 (ii) the past Sharpe ratio multiplied by 0.45 for a classical, published kind of rule (trend,
      momentum, carry, volatility scaling, crowd positioning) or by 0.25 for a rule invented here,
      turned back into growth at the official size.
These two factors come from the owner's earlier labs (measured there: 45% of a published signal's
past Sharpe arrived in the following year, 15% of rules written by an AI on years it knew).

## 10. Not done here

No orders, no paper book, no change to any other project. The owner's raw candle store is updated only
with its own updaters; everything else this lab downloads lives in this folder.

---

## Additions (dated; nothing above is edited)

**2026-12-26 05:45 UTC — cost figures raised to the measured ones (section 3 said this would happen).**
The venues pack measured the cost of market orders against the live order books (Binance, Bybit, OKX,
Hyperliquid; 12 snapshots, 2026-12-26 05:24 UTC, a quiet Saturday morning). For a $50,000 order on
Binance: BTC 0.01 bps, ETH 0.03, SOL 0.84, BNB 0.98, XRP 1.01, DOGE 2.25, ADA 3.93, HYPE 2.26,
FARTCOIN 33.9 (12.5 for $10,000). Three coins cost more than the figures of section 3, so slippage is
now DOGE 2.5 (was 2), ADA 4 (was 2.5), FARTCOIN 35 (was 5); the others keep their higher assumed
figures. ADA's price step alone is 7.9 bps of today's price. Made before the result of any research
family was read (only the three baselines had been scored); scores recorded before this moment carry no
`costs` tag in the ledger, later ones `costs: v2`. Every candidate is re-scored at v2 before it is judged.
Consequence: FARTCOIN is not usable in size (the owner's rule against thin coins applies).

**2026-12-26 06:15 UTC — how mark g (order size) is read; the look-ahead test strengthened.**
(1) Section 7g says orders must be "under 1% of the coin's traded dollars in that hour for a $100,000
account". The lab's judge (lab/marks.py, written 05:48 UTC before any family result was read) reads it
as: at least 99% of all orders under 1%. Three auditors pointed out that read literally (every single
order) most multi-coin books fail, because SOL and DOGE perpetuals were thin in their first months
(late 2020). The reading is now fixed as: at least 99% of orders under 1% AND no order above 1% from
2022-01-01 on, at the size the book is judged at. This is stricter than the judge was, looser than the
literal text; it is recorded here because it was settled after results existed. Books are also shown
from 2021-01-01, without the thin first months. The check now runs for long-history files too (it was
skipped for them, which let one entry through wrongly).
(2) The independent engine review found the account arithmetic right and the look-ahead test too weak
for slow one-step leaks. The test now also cuts on rows where the weights change, loads fresh code for
every run and refuses a strategy that builds its own data context. Every entry is re-tested with it;
an entry that passed the old test and fails the new one is out.

**2026-12-26 06:40 UTC — round 2: one liquidity rule, closed list of changes, how finalists are named.**
Settled after the round-1 audits and before any round-2 result.
(1) Liquidity rule for every final entry: a coin may be held only while the median of its daily traded
dollars over the trailing 30 days is at least 100 million (it stays in until that median falls below 50
million); `lab.tools.tradable`. This is the owner's own floor from his earlier work. It replaces the
round-1 coin list "the seven majors from the first day", which the auditors called hindsight (SOL, DOGE
and BNB were small in late 2020) and which made most books fail mark g. Cost: the first months of the
window, the richest ones, are mostly BTC and ETH only. In this lab SOL's volume before 2026-05 is the spot
market's, so SOL enters later than it would on real perpetual volume (errs on the careful side).
(2) Round 2 does not re-tune. Each surviving family's audited entry becomes one `final.py` with a closed
list of changes: the liquidity rule; settings exposed so the judge can move them (mark f); ties and
ordering made deterministic; nothing else, no setting changed. A final that fails a mark is reported as
failed.
(3) Finalists = each family's `final.py` if it passes the seven marks (a family whose round-1 entry
already passes all seven and trades BTC only keeps that entry). The mix takes finalists in the order of
their weaker-half Calmar, skipping any whose daily results correlate 0.7 or more with one already taken.
(4) The order-size check (mark g) now reads the account's own orders and real spot volume (the earlier
version rebuilt orders from weight changes and guessed spot volume; two auditors showed both were wrong).
(5) Spot held above the account's own money needs a loan. The engine does not charge for it; the final
report subtracts 10% a year on any spot holding above 1.0 of the account.
(6) Spot instruments follow the perpetual's price path. Real spot bars were built to check this: the gap
is a median 5 basis points, and an auditor's replay of a spot long/flat book on real spot prices gave the
same result (+51.6% against +51.8% a year). So spot long/flat books stand as they are; a book that holds
spot AGAINST a perpetual of the same coin is not scored (its gap risk is not modelled).

**2026-12-26 07:04 UTC — SOL's traded dollars corrected; rules for the wide universe.**
(1) SOL. Four round-2 auditors and the lead's own measurement found that the lab's SOL panel carries the
SPOT market's volume before 2026-05: 17 to 32% of the real perpetual's dollars in every year (the other
eight coins match the perpetual exactly). Two effects: the liquidity rule shut SOL out for 130 days in
2022-23, while the real perpetual's 30-day median never fell below 187 million dollars a day; and every
mark-g failure of round 2 (three finals) was a SOL order measured against spot volume. From now on the
liquidity rule and the order-size check read the real perpetual's hourly dollars for SOL, from the
exchange's public archive (`Ctx.traded_dollars`; file `data/ext/deriv/perpkl_sol_1h`). On them SOL
becomes tradable on 2021-03-11 (not 2021-04-29) and never leaves. Without the correction the rule would
also change its meaning inside the sealed year, where the lab's SOL data switch to the perpetual.
HONEST NOTE: this was decided AFTER the first round-2 results were seen, and it raises them (SOL did well
on the days that come back). No final file changes; the same files are judged again, and the final report
shows each final both ways (before and after the correction). SOL's PRICES before 2026-05 stay the spot
market's (a gap of a few basis points to the perpetual).
(2) The wide universe (`data/panels_wide`, `ctx.widen()`), fixed before any result on it:
(a) Coins: every Binance USDT perpetual whose 30-day median daily dollars reached 100 million at any time
since 2020, delisted ones included, built from the exchange's public archive and audited independently
before use. The same liquidity rule decides, day by day, which of them may be held (a new listing needs
30 full days of history first).
(b) Costs for a coin outside the measured cost table: fee 5 + slippage 5 basis points a side (so 20 a
side under the double-cost mark). Real funding at each coin's own interval.
(c) A coin whose data ends (delisting) is paid out at its last close, with costs.
(d) Perpetuals only for those coins; the minimum order for a coin outside the venues pack is taken as
6 dollars (Binance asks about 5 for its smaller perpetuals).
(e) Two uses. TRANSFER TEST: each final's rule, unchanged, on coins it was not built on; a figure for the
report, never a finalist. WIDE ENTRIES: families written directly on the wide universe compete as
finalists under the same seven marks and the same audits, written to the round-2 rules from the start.
Their plan haircut is 0.45 only where the rule is a published one applied plainly (time-series momentum,
cross-sectional momentum, funding carry); anything else 0.25.
(f) The final report also gives, for every finalist and for the mix, the largest single-coin position at
the judged size and the loss if the largest short doubled in a day (squeeze stress). Round-2 auditors
showed that the 25%-drop size can hide this when the worst past squeeze fell outside the tradable days.

### 2026-12-26 07:33 UTC: before the freeze, after an independent review of the freeze and sealed tools

An independent reviewer replayed the freeze, the mix and the sealed runner (research/_freeze_review/REVIEW.md).
The arithmetic was right; seven faults around it were fixed (tests/test_books.py). The rules below were settled
at this time: after the research-year results were known, before anything of the sealed year was opened.

1. A book with ONE part runs the strategy's own rows, exactly as the judge scores them (a missing target leaves
   that coin alone). A mix holds standing targets, added up at every decision of any part.
2. In a mix, spot of a coin held while another part is short the same coin's perpetual is netted: the account
   keeps only the difference (lab.book.net_spot_against_short). Reason: the gap between spot and perpetual is
   not modelled, so the pair would collect funding without risk (same reason as the round-2 rule for single
   books). Where it applies this lowers the mix's past result a little.
3. A frozen book records: the hash of its strategy files and their helper files, the hash of the lab code, the
   hash of its research-year targets, and its past in-bar drop at the frozen size. The sealed run opens nothing
   unless, for every book, all four are unchanged when the book is rebuilt on the research years, git is clean
   (git must answer), and every outside series the book reads reaches T (stale = last period older than the
   larger of five days and three times its usual spacing; five, not three, because daily series published with
   a lag stop for four days over a holiday weekend).
4. A fourth sealed mark: NOT VALID, when a book's research-year decisions change once the sealed year's data
   are added (rows and values, compared both ways). It replaces any other mark for that book.
5. The sealed growth and its mark are taken AFTER the loan charge on spot held above 1.0 of the account
   (10% a year on the excess, from the standing targets). The figure before the charge is shown beside it.
6. Once the year is opened, results/sealed/DONE.json holds the commit and the hash of every book. A crashed
   run may be resumed only with that same commit and those same books, and only for books without a finished
   result. Nothing may be repaired and run again.
7. The plan rule of section 9, made exact. (i) = the LOWEST blind walk-forward Sharpe ratio recorded for the
   family (journal/walk_forward_table.json and research/_plan/WALK_FORWARD.md, collected by a separate agent
   from the round-1 sweeps; "blind" = a sweep not built from variants already known to have worked). Where no
   blind walk-forward exists at all (intraday_clock), the plan rests on (ii) alone and the report says so.
   Plan Sharpe = the lower of (i) and (ii); plan growth = that Sharpe at the book's own volatility at the
   official size. The mix has no sweep of its own (its rule is section 7): its plan is each part's average
   daily result times that part's factor (plan Sharpe / past Sharpe), with the mix's risk as it was.
   Factors for (ii), the lead's call: 0.45 for trend_slow and carry_funding (published rules applied fairly
   plainly), 0.25 for every other entry. HONEST NOTE: of the readings of (i) available, this is the most
   cautious one; the kinder readings are shown beside it in the report. The walk-forwards were made in round 1,
   before the liquidity rule and the SOL correction, so they are not exactly like for like.
8. The freeze needs, for every finalist, the judge's seven marks made with the current judge code (the marks
   file carries a hash of it), a walk-forward figure or a stated reason, and unique names; old books are removed.
9. Finalists: every family's round-2 final.py that passes the seven marks and its second audit. The two
   BTC-only families (cycle_value, cycle_clock) need no liquidity rule, so their round-1 primary entry stands.
   Entries of the later wave (positioning, learned mix, wide universe) qualify under the same marks and audit.

### 2026-12-26 07:43 UTC: a second mix, ordered by plan (before the freeze)

10. A second mix, "mix_plan", is frozen beside the section-7 mix. Same rule (skip a book that correlates 0.7 or
    more with one already taken, equal risk, one account, sized to a 25% worst drop), but the finalists are
    taken in the order of their PLAN Sharpe (item 7 above), and a finalist whose plan Sharpe is not above zero
    is left out. Reason, stated honestly: the first trial freeze of the research years (07:40 UTC) showed that
    the section-7 order, the past weaker-half Calmar, fills the mix with the books whose blind evidence is
    thinnest (past +145% a year, plan +10%). The section-7 mix stays THE pre-registered test of the sealed year.
    mix_plan is the book the lead would actually recommend, and its sealed result is reported beside it as a
    second, later-defined test. Both were defined before anything of the sealed year was opened.

### 2026-12-26 07:59 UTC: after the SOL check and the leak hunt (before the freeze)

Two independent reviews came back before the freeze: the check of the SOL volume correction
(research/_sol_check/CHECK.md, confirmed with notes) and the hunt for any way the sealed year could have
reached the strategies (research/_leak_hunt/REPORT.md, clean with notes). What follows from them:

11. Two faults in the liquidity rule's inputs, fixed and tested. (a) A day with no traded hour counted as zero
    dollars, so a busy new listing passed the 30-day median after about 16 days; it now needs 30 days of its
    own history (HYPE enters 2025-06-29 instead of 06-15, FARTCOIN 2025-01-19 instead of 01-06). (b) A context
    ending before the SOL perpetual existed showed SOL spot volume; it is now blank. The nine round-2 finals
    are unaffected by (a) on the seven majors and never use (b); they are re-judged with the final code anyway.
12. The sealed runner builds every book's targets on the whole data BEFORE the year counts as opened. No result
    is computed, shown or stored in that pass. If a book cannot be built (a plumbing fault only the longer data
    reveals), the run stops and the year stays unopened. Every try is written to results/sealed/ATTEMPTS.jsonl
    before the whole data is loaded, with how it ended. A try that stops there may be repaired in lab plumbing
    only (never in a strategy's rule, settings, size or the book list), and the report lists every try.
13. WHO KNEW WHAT (replaces the narrower sentence of section 4). Not only the lead: every research and audit
    agent of this lab may know roughly how 2026 went (the models' own knowledge reaches into 2026, and notes of
    earlier projects were visible). No
    DATA from after H reached any strategy, sweep or stored result (checked), but nobody who wrote these rules
    was blind. The sealed year is a consistency check, not a blind exam. Only the time after T is blind.
14. Two finalists are marked "seen": their sealed mark says little whichever way it falls.
    cycle_clock: its clock follows from three finished halving cycles, so its path was known before the freeze:
    out of the market from late November 2025 to about 2026-10-08, 78% of the sealed days. "Be in cash in
    2026" is what someone who knew 2026 would choose.
    positioning: fading the crowd was already watched on 2026 data in the owner's earlier labs, and its short
    side LOST in the research years, so a good sealed year earned by shorts would not confirm the tested effect.
    Both stay finalists under item 9 and may enter the two mixes by their rules. In addition two further books
    are frozen, "mix_blind" and "mix_plan_blind": the same two mix rules applied WITHOUT the seen finalists
    (picked, weighted and sized afresh). They are a reading aid decided before opening, not further tests:
    the report shows each mix with and without the seen books side by side.
15. Hindsight that touches inputs, none of it a position, all of it disclosed in the report:
    (a) volatility/final.py buys BTC on spot because the BTC perpetual's minimum order at the December 2026
    price was too large for a small account (effect at size 1: +33.0% a year with spot, +33.1% with the perp);
    (b) slippage and minimum orders come from order books of 2026-12-26 (costs were only ever raised);
    (c) the seven traded coins were chosen at T, so their survival through the sealed year is built in; the
    liquidity rule repairs when a coin enters, not which seven; the wide-universe transfer test is the answer;
    (d) the 0.45 factor and the lessons about which families lasted come from earlier labs whose unseen windows
    probably overlap the sealed year: they shape plan figures and order, never a position;
    (e) positioning blanks February to May 2022 on a later remark that the figures were bad: with the rows left
    in, its official size is x0.93 instead of x1.19 and its past growth about +36% instead of +50% a year.
    Both are shown; (f) the wide store's coin list was built up to T, so 7 of its 346 names (coins with no
    price before H) tell which coins grew in 2026. Prices are cut correctly; the list is kept out of the
    researchers' briefs and a research context trades only what `tradable` allows.
16. positioning's factor: 0.25 (the form is this lab's own: per-coin z-score, coin against coin, all-account
    ratio, three daily books), not the 0.45 its own report used. Its walk-forward figure is the auditor's blind
    pick over all 996 first-stage variants (Sharpe 1.26), which does not bind.
17. Mark a (look-ahead test), one change to the comparison, 08:13 UTC. The first judge run on the wide universe
    (the plain trend baseline) failed mark a with "columns differ": a wide strategy returns only the coins it
    ever used, so a coin first used later is missing from a run on a shorter history. From now on a column that
    exists in one of the two runs only is accepted while it holds no target (zero or blank) up to the cut, and
    fails as soon as it holds one; all other columns are compared as before (rows and values, both ways). The
    sealed runner has compared the past this way since 07:33. No majors entry is affected (they return fixed
    columns); every finalist and baseline is judged again with this code before the freeze.
18. The stamp of item 8, made honest (08:20 UTC): the judge reads the hash of its own code BEFORE it starts and
    writes no stamp if a judge file changed while it ran. Found today: a run that began before an edit and
    ended after it carried the new hash although it had run the old code. Every finalist and baseline is
    judged once more after the last edit, with nothing else changing meanwhile.
19. What the report will recommend, fixed BEFORE the sealed year is opened (08:24 UTC), so that the sealed
    result cannot choose it:
    (a) The book: mix_plan (item 10), as frozen. The "seen" flag of item 14 is about how to read the sealed
    year, not about a rule's merit, so mix_plan keeps the seen books it takes; mix_plan_blind is shown beside it.
    (b) The sizes: the official size (worst past drop 25%) is the size for a PAPER book. For first real money:
    HALF the official size. Reason, from the research years only: if no more than the plan arrives (each part's
    average result cut to its plan, risk and clustering as they were), the official size meets a drop beyond 35%
    within three years in more than half of the simulated paths, half the size in fewer than one in ten
    (scripts/make_report.py, table "If only the plan arrives"). The owner's stop for a book is a 35% drop.
    (c) What the sealed year may change: a FAILED or NOT VALID mark on mix_plan withdraws the recommendation;
    NOT CONFIRMED is reported as such and lowers nothing and raises nothing; CONFIRMED raises no plan figure
    (item 13: the year is not a blind test). No size, share or member of any book changes after opening.
    (d) The report gives for every book: past a year, plan a year, sealed year, in that order, at the official
    size, with the 20% and 35% sizes beside the mixes. The plan is the pre-registered cautious one; the
    haircut-only reading is shown beside it and named as the kinder reading.
20. Wide books among the finalists: two more books, and the recommendation made exact (11:44 UTC, before the
    freeze and before the sealed year; known at this moment: the audits of wide_trend and wide_xsection and the
    researcher's summary of wide_shock, research years only).
    (a) Plan rule for wide entries: item 7 applies as written. The wide researchers logged their one blind grid
    in three views (all tradable coins, the 7 majors, the coins outside the lab's 9); the LOWEST of them counts,
    which for wide_trend is the outside-the-9 view (0.14, against 0.62 on the coins the entry trades). That is
    the cautious reading, as everywhere in this lab; the haircut-only reading stands beside it in the report.
    (b) Two more books are frozen: "mix_majors" and "mix_plan_majors" = the two mix rules over the finalists
    that trade only the seven majors (no wide-universe book). Reason: a wide book holds 40 to 60 coins at a
    time, needs a much larger account for the exchange's minimum orders, and its blind evidence is thin.
    (c) Item 19 (a) made exact: the recommended book is whichever of mix_plan and mix_plan_majors has the higher
    plan growth at the official size in the freeze table (research years only); if they are within one
    percentage point, mix_plan_majors, because it is simpler to run. The other one is shown beside it. Sizes
    and item 19 (b) to (d) unchanged.
    (d) Known limits of the marks on wide books, for the report: mark g's small-account test uses the smallest
    venue minimum and one minimum for all coins (on Binance alone a wide book needs a larger account); orders
    in an hour without any recorded volume are not counted by mark g (the marks file gives their number).
21. A steer on size, and the size rule that answers it (12:12 UTC, before the freeze and before the
    sealed year; nothing of the sealed year is known).
    The steer: be bold where an edge is seen. Until now item 19 (b) advised half the official size for first real
    money. That advice is replaced by a rule, fixed now:
    (a) Any book that falls 35% from its peak is retired (a standing rule, on 5-minute marks). So the
    right size is the one that grows money fastest WITH that stop applied. `scripts/size_rule.py` computes it
    from the research years only: the book's past daily results at the official size, the average cut to a share
    f of what it was (risk and clustering unchanged), drawn again in 20-day blocks for three years, 4000 paths,
    the same draws for every size and every f; the book is retired at the first daily mark that sits the stop
    under its peak and the money then stays in cash; the stop on daily marks = 35% x (worst past drop on daily
    marks / worst past drop on 5-minute close marks). Measure: typical growth a year = the average logarithm
    of the three-year result (the growth-optimal measure).
    (b) What the lead believes before the sealed year: 0.40 of the past edge lasts. Reasons: the plan keeps 0.23
    to 0.30 of the mix's past Sharpe; the better books of the earlier labs kept about half; in the transfer
    test the same rules on coins they were not built on kept between 0.36 and 0.87 (middle 0.66), same years.
    The sealed year counts one quarter:
        believed share = 0.75 x 0.40 + 0.25 x (sealed-year Sharpe / past Sharpe, kept inside -1 .. 1.5).
    Why a quarter: one year measures a Sharpe ratio to about +-1.2, which is +-0.4 of a past Sharpe near 3; the
    belief before it is taken as +-0.25.
    (c) Recommended size = the best of the three frozen sizes (half the official, official, 35%) at the believed
    share (rounded DOWN to the table's 0.05 grid), read from the table that the script makes on the frozen
    recommended book and that is committed BEFORE the sealed year is opened. One size, for a paper book and
    for real money alike.
    (d) Unchanged: FAILED or NOT VALID on the recommended book withdraws the recommendation (item 19 c). Added:
    if the sealed year at the recommended size shows an in-bar drop beyond 35%, the next smaller size is
    recommended instead. Nothing else in the sealed year moves a size, a share or a plan figure.
    (e) Known at this moment (trial freeze of the twelve finalists, `results/freeze/size_rule_dry.md`): the
    official size is best for every believed share from 0.25 to 0.65, the 35% size from 0.70, half below 0.25.
    So the size-up the numbers support is from half to the official size. The 35% size pays only if more than
    two thirds of the past edge lasts, which one year cannot show; at that size the owner's own stop retires
    the book within three years in 68 to 97 paths of 100 for any share between 0.30 and 0.60. The report says
    so plainly and gives the table, so the owner can still choose the larger size knowing the odds.
    (f) wide_shock is not a finalist (the lead's decision, before the freeze): its first final.py, the average
    of all 30 variants named before any result, failed mark d, and the file was then replaced by the best of
    the 30. Researcher and auditor both call it a candidate by the letter only. It is reported as tried.
    ml_combo: none of its three entries passes the seven marks (all fail mark d in the researcher's judge
    runs): no finalist.
22. The size rule after an independent referee: four corrections (12:36 UTC, before the freeze and before the
    sealed year; `research/_referee/SIZE_RULE.md`, `research/_referee/FREEZE_TABLE.md`). The referee recomputed
    the table of item 21 with its own code and got the same best size in every row; it also found these points,
    which are accepted:
    (a) The stop is now replayed on real 5-minute marks. The script takes the book's own 5-minute account at
    each of the three sizes from the lab's engine (no linear scaling), draws whole days again in 20-day blocks
    and retires the book when a 5-minute mark sits 35% under the highest mark so far (65% of that peak then
    stays in cash). The first version turned the 35% into a daily-mark figure by dividing two different past
    events and was too harsh: at a share of 0.40 the official size is retired in 39 paths of 100, not 60.
    (b) The belief before the sealed year is 0.30, not 0.40. The plan's own factors, weighted by this mix's
    shares, give 0.23 to 0.30; the transfer test is on the same years, so it says nothing about fading over
    time; the book's latest research year had 0.45 of its average Sharpe. The sealed year still counts a
    quarter: believed share = 0.75 x 0.30 + 0.25 x (sealed-year Sharpe / past Sharpe, inside -1 .. 1.5).
    (c) Item 21 (e) misstated its own table (there the 35% size already won at 0.65). On the trial freeze with
    the exact stop: half is best below 0.25, the official size from 0.25 to 0.60, the 35% size from 0.65.
    With (b) the rule therefore gives the official size for a sealed-year Sharpe of about 0.3 or more and half
    the official size below that; it cannot reach the 35% size (the believed share cannot pass 0.60).
    (d) The script refuses to make the table once the sealed year is opened, stores the hash of the freeze it
    was made from, and `--apply` carries out item 21 (d) through the same function as the report.
    (e) For the report, from the referee's other runs: the official size is the middle answer, not the winner
    in every case. Half wins if the first year brings nothing, on the middle path at shares of 0.30 to 0.35
    and over five years at those shares; the 35% size wins on a one-year view, if the edge comes first and
    fades, or if retired money goes on earning. Block length and the kind of redrawing change nothing.
    (f) The second referee recomputed every plan figure, each mix's order, the 0.7 correlation calls, the
    shares and the recommended book of the trial freeze and found no fault. For the report: the one netted
    account earns 96 to 98% of its parts added up; cutting the account's own average instead of the parts'
    would give mix_plan_majors a plan of +14.5% a year instead of +16.6%.

*Items 23 to 28 were written after the sealed year was opened. They concern the further work on the strategy that was found and are kept private. They change no book, no figure and no verdict above.*
