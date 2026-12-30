# AUDIT of ml_combo (independent; research years only, to 2025-12-26)

## Verdict
No entry is a candidate. All three fail mark d; alt1 also fails g. The researcher's "nothing" is right.
The lowest blind walk-forward Sharpe is **-0.35** (blind grid, coins outside the lab's nine), so the plan is zero.

## 1. Judge
Re-run on all three. final and alt1: every field equals the researcher's file. alt2: equal to about 14 digits.
Look-ahead passed for all. My own cuts at 2022-05-12, 2023-07-01 and 2025-02-20: same coin list; weight difference 0
(final, alt1) or 1e-16 (alt2).

| | final | alt1 | alt2 |
|---|---|---|---|
| growth / in-bar drop / Sharpe, size 1 | +12.8 / -40.6 / 0.61 | +16.6 / -21.9 / 0.90 | +28.9 / -35.4 / 0.86 |
| Calmar first / second half | -0.00 / 1.27 | 0.14 / 1.52 | 0.10 / 1.93 |
| official size, growth | x0.64, +9.9 | x1.18, +20.2 | x0.68, +20.6 |
| without the best year | +3.7 | +7.0 | +7.5 |
| without the ten best days (size 1) | +1.1 | +6.5 | +2.6 |
| t of the mean (alt2: about, Sharpe x 2) | 1.2 | 1.8 | 1.7 |

## 2 to 4. Code, gate, universe, determinism
- Timing is right: day-end features, labels complete at least h days before each quarterly refit, trailing scaling. The
  outside series of alt2 are read at their publication time; NFCI and Fed balance-sheet rows are first prints.
- final averages the two models' cross-sectional RANKS, not their forecasts as its text says. Harmless.
- My own 100/50 million gate equals the lab's on all 97,710 tradable coin-days. Targets on untradable coins 0, after a
  coin's last price 0. Rows are written daily, so no target stands between gate checks.
- Two processes: final and alt1 byte-identical. alt2 differs in the last bit (1e-16; the forest adds up in threads and
  the file does not round).
- **Coin order matters for final and alt2.** The forest's random draw follows the column order. Shuffled: final moves up to
  2.5% of the account in one coin (about 7% of the book), Sharpe 0.61 to 0.63. alt2 moves up to 6%, Sharpe 0.86. This breaks
  the letter of the round-2 rule; the result does not hang on it. alt1 is unaffected.
- Forest seed (not tested by the researcher): final 0.60 to 0.67 over 5 seeds, alt2 0.81 to 0.92 over 7. Not seed luck.
- Orders into hours without trades: final 2 (icp 2022-06-12, 1.7%; aia 2025-12-13), alt1 3. Mark g leaves them out.
- `bnx_presplit`, whose funding is missing (trap 3), is held 17 to 18 days with a funding feature. Negligible.

## Outside the lab's nine (own account, 2022 to 2025, official size)
| | growth | Sharpe | in-bar drop | first half Sharpe | by year |
|---|---|---|---|---|---|
| final | +4.3 | 0.36 | -33 | -0.03 | +19 -18 0 +22 |
| final, trained and ranked on outside coins only | +3.9 | 0.33 | -31 | 0.14 | +18 -14 -2 +17 |
| alt1 | +11.4 | 0.59 | -28 | 0.00 | +1 -4 +8 +47 |
| alt1, ranked on outside coins only | +11.2 | 0.59 | -29 | 0.04 | +2 -4 +8 +44 |

t of the mean: 0.6 (final), 1.2 (alt1). alt1 outside the nine is one year, 2025.

## Largest position and worst coin-day (official size, 5-minute marks)
| | largest target | largest in-day | largest short | worst coin-day, in-day | at day's end |
|---|---|---|---|---|---|
| final | 3.2% | 5.5% (xrp 2023-07-13) | 4.8% (myx) | -3.6% (myx short 2025-09-08) | -3.5% |
| alt1 | 5.9% | 9.7% (xrp 2023-07-13) | 8.7% (cfx) | -5.8% (axs short 2022-11-13) | -2.4% |
| alt2 | 13.5% | 16.2% (xrp 2023-03-21) | - | -3.4% (ada long 2024-03-05) | -2.0% |

The report gives targets and day-end losses only; the in-day figures are up to 2.6 times larger.

## 5. Hindsight the look-ahead test cannot see
1. **alt1 is not a published rule applied plainly.** The single effects are published; the list of 18, equal weight per
   feature (8 of 18 are trend or distance from the high) and the book are this lab's.
2. alt1's weights matter. 60 random positive weightings, same signs: median Sharpe 0.70 (5% to 95%: 0.26 to 0.96) against
   0.80. Equal weight per GROUP: 0.60 (outside 0.35). With random signs 5% of draws beat it. Trend and highs carry it;
   the reversal pair loses badly alone (-1.8). (Fast account.)
3. **alt1's START.** It needs no training but is judged from 2022. From 2020-10 my account gives +27.9%/yr, Sharpe 1.36,
   weaker-half Calmar 1.26, because 2021 made +76%: mark d would pass. The report shows neither figure. This is NOT a reason
   to re-file: it was computed after the result, one boom year does it, and g still fails.
4. alt2 was chosen as the hand-in after its sweep (disclosed). 2024 is almost all of it (+119%), mostly longs in 2024 Q1;
   the short side makes +1.1%/yr.
5. alt2's blanking of the bad positioning rows (2022-02-18 to 05-10) is later knowledge, but it does not flatter: with
   the rows left in, Sharpe is 0.92 and the weaker half 0.35.
6. final was named before any result. File times support it (PREDECLARED 18:03, first sweep 18:10); it cannot be proved.

## 6. Marks on my own account (no engine code)
Growth, drop, Sharpe and halves agree with the lab to the second digit for all three.
- b: Calmar at double costs 0.23 of 0.32, 0.60 of 0.77, 0.74 of 0.83. Pass.
- c: 15 minutes late keeps 108%, 98%, 101%. Pass.
- d: fails for all three (table above).
- e: 3, 3 and 4 of 4 years grow; all still grow without the best year. Pass.
- g: alt1's largest order is 1.09% of the hour (1000lunc, 2022-12-11). Fail confirmed.
- f: real steps (30 to 80%). But for final the label (rank 0.63, vol-scaled 0.28 on average) and the training window
  matter more and are not in NEIGHBOURS, nor are alt1's weights.

## 7 and 8. Walk-forward and evidence (own code, stored curves; today's code reproduces the 6 curves I re-ran exactly)
| blind sweep | walk-forward Sharpe | growth/yr | drop | median variant since 2022 |
|---|---|---|---|---|
| wide, all coins (360) | 0.60 | +9.5 | -23 | 0.50 |
| same grid, seven majors (360) | 0.50 | +9.3 | -32 | -0.40 |
| same grid, outside the nine (360) | **-0.35** | -5.7 | -26 | 0.20 |
| universe B, seven majors (90) | 0.21 | +0.8 | -67 | 0.89 |

- The outside view counts under PROTOCOL item 20 (a). Averaging its top 5 or top 20 instead of one: -0.34, -0.19.
- The 0.60 is fragile: averaging the top 5 gives 0.12, the top 20 gives 0.15, picking by Calmar gives 0.14.
- **It does not confirm final.** Every pick is a 1-day, vol-scaled, top/bottom-fifth book. final's nearest grid
  neighbours ranked 223rd to 321st of 360 on the years before each pick.
- Find-then-confirm fails: first-half winner 1.15 -> 0.17 (all coins), 1.12 -> -0.30 (outside).
- The 360 variants amount to about 2 to 4 independent bets, over four years. Standard error of each figure: 0.5.
- Learning adds nothing: final on alt1 has beta 0.82 and +1.0%/yr left over, t = 0.1.
- alt1 correlates 0.68 with wide_xsection/alt1 and 0.37 with wide_xsection/final: not separate evidence.

## Report honesty
Honest. Numbers reproduce, failed marks and negative walk-forward are stated first. Missing: item 5.3 above, coin-order
dependence, in-day position and loss figures, and that the 0.60 walk-forward picks a different kind of book.

Procedure note (mine): one of my commands contained a stray `python -` with empty stdin, against the brief. It looped until
its 590-second limit ended it. No result was affected; it left a 1.3 GB console log in the harness's temp folder.
For two short stretches a majors-only script ran beside the judge.

Scripts and logs: scratch/audit_ml_combo/ (account code reused from scratch/audit_wide_xsection/acct.py).
