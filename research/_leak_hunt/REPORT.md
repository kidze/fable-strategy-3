# Leak hunt before the freeze (2026-12-26, state of commit bae5d07)

**Verdict: clean, with notes.** No finalist, helper, sweep, ledger line or stored curve uses data from after H
(2025-12-26 05:05 UTC). What did get through is knowledge, not data: every agent in this lab knows roughly how 2026
went, and one finalist (cycle_clock) is out of the market by calendar for most of the sealed year. Three things
should be written into PROTOCOL.md before the freeze (list at the end). No strategy file needs to change.

A twelfth finalist (positioning) was added to journal/finalists.json while this review ran. It is covered too.
FS3_UNSEAL was never set, Ctx("full") was never built, results/sealed and books/ do not exist.

## Findings

| # | Severity | Where | What | What to do |
|---|---|---|---|---|
| 1 | must fix (text) | PROTOCOL section 4, "Honest limit" | It says only "the person running this lab" knows how the year went. The researchers and auditors know too: the model's stated knowledge runs to October 2026, about nine of the twelve sealed months, and notes from earlier projects were visible to the agents. | Dated addition: nobody here was blind; the sealed year is a consistency check only. |
| 2 | must fix (text) | cycle_clock | Its clock is computed from three finished cycles and halving dates, so its path is known today: at zero from late November 2025 to about 2026-10-08 (78% of the sealed days). Its weight at H is 0. The family report prints this calendar. "Be in cash in 2026" is what someone who knew 2026 would choose. | State before opening that its sealed mark, and its share of both mixes, says almost nothing. Report both mixes also without it. |
| 3 | must fix (text) | positioning | Fading the crowd was already watched on 2026 data in the owner's earlier labs, and the brief repeats a lesson from there ("mostly reduced to a short position in a falling market"). The family's sealed year is not unseen. | Same addition; mark it "seen family". |
| 4 | note | volatility/final.py | BTC is bought on spot because the BTC perpetual's minimum order in dollars, at the December 2026 price, was too large for a $2,000 account. A price from after H chose an instrument. Effect: +33.0% a year with spot, +33.1% with the perpetual (size 1). | None needed; mention it. |
| 5 | note | lab/config.py costs, lab/marks.py mark g, GUIDE, STATE | Slippage and minimum orders come from order books of 2026-12-26. The texts quote the BTC minimum and ADA's price step against today's price, so both prices can be worked out. Costs were only ever raised. | None needed; no more post-H prices in shared notes. |
| 6 | note | lab-wide coin list | The seven coins were chosen at T. That none of them collapsed in 2026 is itself knowledge of the sealed year. The liquidity rule repairs when a coin enters, not which seven. Touches 9 of 12 finalists (not events, cycle_value, cycle_clock). | Say so. The wide-universe transfer test is the real answer. |
| 7 | note | PROTOCOL section 9, STATE "Lessons" | The 45% haircut and the lesson "trend with shorts survived; neutral books and crowd rules failed" come from unseen windows of earlier labs that probably overlap the sealed year. They shape plan figures, haircuts and order, never a position. | Say so beside the plan. |
| 8 | note | lab/sealed.py, build_all | All books are built on the whole data BEFORE DONE.json is written. If one fails, the run stops and can be repaired and repeated with no trace that sealed data was loaded. Only error texts are shown. | Write an ATTEMPT record (time, commit, errors) before build_all. |
| 9 | note | lab/longhist.py `_candles` | Keeps the uncut price file inside ctx._cache; the cut happens one step later. No strategy touches it. | Cut inside `_candles`. |
| 10 | note | positioning, flagged rows | Blanking February to May 2022 rests on a later remark that the data was bad. Per the family's audit it lifts growth from +36% to +50% a year at the official size. Hindsight, but from inside the research years. | Show both. |
| 11 | note | scratch/_main/deriv_look.py, venues_look.py | The lead printed the last two SOL hours of the store (13:57 local) and the venue price fields (12:41), minutes before the SOL volume correction. The correction itself (vol_check.py) stops at H and rests on 2020-2025 volumes. | None. |
| 12 | note | research/_wide_pack/universe.csv, w.coins, data/panels_wide/meta.json | The wide coin list was built up to T: 7 of 346 coins have no price at all before H, so their names tell which coins grew in 2026. Prices are cut correctly. | Do not give the csv to wave D researchers. |

## 1. Strategy code
All twelve files and their helpers were read or searched line by line.
- No date after H except the 2026 Fed meeting days in events/_core.py. That list matches the Fed's published
  schedule, holds no outcomes, and feeds only the pre-meeting sleeve, which the final entry does not use. The final
  entry takes meetings from ctx.ext, visible one minute after the statement.
- No Ctx(...), Ctx("full"), FS3_UNSEAL, file read, disk cache or network call. ctx.H / ctx.T appear only in
  cycle_value/_core.py (and trend_slow/alt1.py, not a finalist), to drop a last row that cannot fill.
- Constants are round. FIRST dates are all September 2020 or older. No regime dates. The one hand-set date pair is
  positioning's frozen BTC stretch in May 2021.
- Own test: each entry rebuilt with the data cut at 2025-06-11 13:37 gives the same earlier rows, 12 of 12; none
  has a row after H.

## 2. The lab's gates
- Ctx("full") without the switch: refused. A cut after H is pulled back to H. A Ctx built inside a strategy: refused.
- Outside series: ALL 110 readable series in the 6 packs were checked. Ctx("dev").ext shows nothing known after H, a
  context cut at 2023-05-17 13:37 shows nothing after its cut, and row counts equal the rows published by then.
  The three blocked stablecoin series are refused.
- Panels (5-minute, 1h, 4h, 1d, shifted days, dollars, funding, tradable, long history) end at or before the
  context's end at three ends. The arrays carry no hidden longer base.
- widen() keeps the end: checked with a stand-in store and with the real wide store (READY switched on in memory only).
- Readers beside the gates: longhist._candles (finding 9), Ctx.traded_dollars (own file read, cut at end), marks.py
  (venues.json, finding 5), sealed.coverage (time stamps only). tools, book and freeze read no data.
- Nothing STOPS a strategy from opening a file itself. That rests on reading the code, which was done here.

## 3. Rewritten history
| finalist | revisable series read | exposure |
|---|---|---|
| macro_fed | walcl, wtregen, m2sl | Low. All 312 weekly rows since 2020 are first prints; M2 uses first-print value and the year-ago figure of that same print. dff and rrpontsyd are not revised. Noise of 0.05% / 0.2% on the inputs moves targets by 0.4% / 4% of the average position. |
| cycle_value | cm_btc_daily: MVRV, issuance, price | Very low. Seven older copies (2020 to September 2026) agree on every day before H (MVRV and issuance exactly, price to 0.001%). Values before 2021-02 were back-computed by the provider. |
| positioning | metrics_<coin>_1h, all-account ratio | **Worst case.** Files re-uploaded by Binance as late as December 2026, no first prints. The pack's comparison with an older copy: 0.04% of values differ, about 6% in March 2022 (blanked). Moving 1% of hours by 5% changes targets by 0.3%. |
| all others | none | Exchange bars, funding, halvings, Fed dates. The SOL perpetual volume used by the liquidity rule is marked final. |

Other revisable series, read by no finalist: wresbal, dtwexbgs, mpt_sofr, DefiLlama stablecoins (blocked), Coin
Metrics stablecoins, ETF flows, CFTC reports, cm_eth_daily, cm_price_*.

## 4. Stored results (time stamps only)
- Ledger: 364 lines. All 66 strategy lines have scope "dev" and end at or before H. The 298 sweep lines carry no scope
  field; no line holds a year 2026 figure. (Suggestion: log scope and end for sweeps too.)
- 880 parquet / pickle / array files opened, 532 with time stamps. 280 curve files show 2025-12-27 00:00. That is only
  the label of the last part-day: each has exactly one stamp after H, and the account behind it ends at 05:05 on
  2025-12-26.
- All 179 stored sweep files under research/ stop there. 80 JSON files in results/: nothing past H.
- 108 files truly pass H. All are data packs or their audits, none is a result (full list in the summary).
- No results/sealed. The rehearsals ran on 2024-12-26 to 2025-12-26.

## 5. Direct readers
About 90 scripts open the stores directly. By group:
- Pack builders, their checks and the pack auditors (scripts/, scratch/{deriv,flows,macro,onchain,venues},
  scratch/audit_{deriv,flows,macro,onchain,prices,spot,venues}): read, and in places printed, values after H. That was
  their job. They wrote no strategy, and no hand-in reads their output.
- engine_review, sol_check, freeze_review: cut at H or read time stamps only (sol_check/peek.py prints two early rows).
- Second auditors who tested "longer history" replaced H, but on INVENTED data (old bars replayed after H). Checked in
  the four scripts (found_trend, xsection, volatility, intraday_momo).
- Family researchers: no direct read of prices or packs. Only venues.json (minimum orders) in intraday_momo,
  carry_funding and intraday_clock checks.
- Lead: finding 11.
- research/_spot_panels/verify.txt prints a few SOL and HYPE prices of 2026 and is readable by anyone here. No family
  report cites it.

## 6. Knowledge no test can see
Most exposed first:
1. **cycle_clock**: in cash for most of 2026 by calendar. The template clock was taken over the calendar-year clock after
   the sweep, against the best row. Any four-year clock says the same about 2026.
2. **positioning**: family already seen on 2026 data; ratio, z-score form, 3-day hold and window all set late. Its
   short side LOST in the research years, so a good year from shorts would not confirm the tested effect.
3. **macro_fed**: a defensive dial of three inputs chosen from 30 after seeing them all. Before 2022 this trio ranked
   619th of 4,060; its gain is mostly 2022-23. Against exposure: the book is long-only.
4. **xsection, carry_funding**: a short side of about 0.28 on average, on seven coins known to survive. In xsection the
   shorts lost money in the research years.
5. **found_trend**: its three additions all came late. But their net effect is the opposite of what someone betting on
   a falling 2026 would do. *(Details cut from this public copy.)*

Plain enough: **trend_slow** (published rule, round settings, long only), **volatility** (buys falls),
**intraday_momo** and **intraday_clock** (long only, tested on older spot years), **events** (follows either
direction, few bets), **cycle_value** (buys while cheap, cannot sell a fall that starts from a middling reading).
These gain nothing from a falling year, so foreknowledge would have argued against them.

Lab-level late choices: the SOL correction (raises results, disclosed); mix_plan (defined after the first trial freeze,
disclosed); the liquidity floor (from the owner's earlier work).

Reading the sealed year: cycle_clock near zero, books flat because trends were down, and neutral books earning
on shorts are all outcomes a 2026-aware author would expect. Only the time after T is a blind test.

## Before the freeze
1. PROTOCOL addition: findings 1, 2, 3 (who knew what; cycle_clock's calendar; positioning is a seen family), plus 4 to 7 in one line each.
2. Decide now, in writing, to show both mixes with and without cycle_clock.
3. Recommended: ATTEMPT record in lab/sealed.py (8), cut inside `_candles` (9). Both change lab code, so re-judge after.

## What I ran, and limits
Scripts in scratch/leak_hunt/: gates.py, panel.py, wide.py, ledger.py, ledger2.py, stamps.py, late.py, more.py, series.py,
pos.py, manifest.py, revis.py, revis2.py, docs.py, final.py, knowledge.py.
- Whether the earlier labs' unseen windows overlap the sealed year is inferred, not checked.
- That every research agent saw those notes is inferred from this session, not proven. The knowledge cutoff is this
  model's; the Sonnet researchers may have an earlier one.
- Pickles must be loaded whole to see their stamps; no value was printed. Older Coin Metrics copies were filtered to
  days before H before comparing. Data minimum-order figures and similar facts quoted in the lab's own texts were seen.
- One of my commands started Python on empty standard input by mistake, hung, and was stopped. It ran no code.
