# AUDIT 2 of events: `final.py` (independent, 2026-12-26)

Research years only. Scripts: `scratch/audit2_events/` (build.py, a1.py = own rule, gate and account; a2.py; cmp.py).
Output of the main script: `a1.out`.

## Verdict: candidate. All seven marks pass and checks 1 to 4 hold. `final` IS the audited `primary`, target for target.

| size 1 unless said | judge | own account |
|---|---|---|
| growth / drop / drop in bar / Calmar / Sharpe | +18.3% / -17.5% / -18.6% / 1.05 / 1.35 | same |
| 2022-01-01 on | +15.1%, Calmar 1.09 | same |
| official size | x1.372: +25.5%, since 2022 +20.9% | x1.375: +25.5%, +20.9% |
| without the best 3 / best 5 meetings | (engineer) +12.0%, 0.69 / +8.6%, 0.49 | same |
| 15 / 60 minutes late | +18.9%, 1.41 / +17.4%, 1.28 | same |

1. **Differences.** Only these: the liquidity gate (with a row added where a coin's status flips), the text of META, and an
   unused `size` argument dropped from `holdings`. PARAMS, NEIGHBOURS, coins, blend, first date: identical. My own rule
   code, written from the description, gives the same standing target on every 5-minute bar (gap 0.0).
2. **Liquidity.** Own gate from `ctx.dollar_volume("1d")`: 0 bars and 0 rows with a target on a closed gate. BTC and ETH
   are open on every day since 2020-02; the lowest 30-day medians since 2020-10 are $1,735M and $550M. My gate and the
   lab's differ on two BTC days in October 2019 (first part-days of the data), a year before the window. Since the gate
   never closes, I raised its thresholds (12/9, 8/6, 20/15 billion) to make it close inside holdings: `final` then equals
   my own gating on every bar. For 12/9 and 20/15, a gate read one day late or early gives hundreds of different bars.
   Held targets are gated, not only new ones.
3. **Determinism.** Two fresh processes with different hash seeds: identical bytes, and identical to `primary`. Shuffled
   coin order in the context and reversed COINS in the file: identical.
4. **Longer history.** No end date, last-row or whole-sample statistic in the path used. Look-ahead passes three ways: the
   judge's, mine with 75 cuts at zero tolerance, and 72 cuts placed on releases, first moves and exits. It also passes
   16 cuts with the gate forced to flip.
5. **Marks.** Judge re-run: file identical to the engineer's but for the run time. b, c, d, e, f and the order-size part of
   g recomputed on an own account (curve equals the engine's to 4e-15): double cost +17.3%, 0.96; halves 1.07 / 1.91; 6 of
   6 years up; largest of 504 orders 0.08% of the hour.
6. **Hindsight.** `final` minus `primary` since 2022: exactly zero. Nothing to explain.

## Mark f: passes, and what it does not show
Steps are real: holds a third either way; windows a third to a half down, and double up (more than the guide asks). But
each window neighbour shares two of its three windows with the pick, so the mark is softened. More steps, own account
(growth, Calmar; not a choice, not logged in the ledger because this audit may not write there):

| closer steps | | further steps and single windows | |
|---|---|---|---|
| 10/20/45 | +16.0%, 0.84 | 5/10/20 | +16.6%, 0.65 |
| 20/40/75 | +18.0%, 1.11 | 60/120/240 | +4.7%, 0.14 |
| 20/45/90 | +12.3%, 0.52 | only 15 / 30 / 60 | 0.55 / 1.26 / 0.34 |
| hold 24 | +8.7%, 0.71 | only 45 | +11.9%, 0.32 |
| hold 144 | +21.1%, 1.08 | | |

All grow. The holding time is not sharp. The window is: the blend's quality comes from 30 minutes. As the first audit said.

## Weak points (not failures)
- 42 meetings, 27 up; the best five carry 51%. Without them Calmar is 0.49.
- 15 and 60 minutes late look BETTER on Calmar than on time (1.41, 1.28 against 1.05). That is luck in one path, not a
  feature; it shows how loosely 42 events pin the drop, and so the official size.
- The first audit's failed outside tests (2019-09 to 2020-09, the minutes) still stand. Plan about +5% a year.
- At the official size each coin is 0.69 of the account, long or short, and both always point the same way.

## For the lead
- Engineer's open question, answered from the macro MANIFEST only (dates, no rows read): `fomc_events` runs to a last date
  of 2027-11-17, so 2026 meetings are in the pack. The book will not be empty in the sealed year for that reason.
- PROTOCOL (07:04 UTC) and GUIDE say `tradable` and the order-size check read `ctx.traded_dollars`. At 14:09 local time
  `lab/tools.py` line 131 and `lab/marks.py` line 163 still read `dollar_volume`. No effect here (BTC and ETH are
  identical in both), but books holding SOL are not yet judged on the corrected volume.
- `final.py` rests on `_core.py`: freeze both.
