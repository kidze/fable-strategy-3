# Independent audit, round 2: intraday_clock/final.py (2026-12-26)

Research years only (to 2025-12-26 05:05 UTC). Code: scratch/audit2_intraday_clock/ (build, a1, a2, a3, cmp).
Neither strategy file was changed.

## Verdict
**NOT A CANDIDATE: fails mark g.** Marks a to f pass, and checks 1 to 4 all hold. The file is a faithful copy of the
audited entry plus the liquidity rule; the engineer's numbers are right and the failure was reported openly.
The mark g failure comes from SOL's volume in the lab being the spot market's (see 5), but by the written rule it is a failure.

## 1. Differences between primary.py and final.py
| difference | effect on targets | on the list |
|---|---|---|
| `W.where(tradable, 0.0)` at each decision time, 1/7 share not re-spread | the only effect | yes (1) |
| hours and lookbacks moved to PARAMS, NEIGHBOURS, `**overrides`; hour of week taken modulo 168 | none at the default values | yes (2) |
| META text and params (the unused "gross": 1.0 entry is gone) | none | yes (2) |

No unlisted change. All settings equal: Fri 16 / 21, Sun 12 / 21, 24 / 72 / 168 h, halves, 1/7, 200 warm-up hours.
Proof: primary's weights masked by my own liquidity table equal final's weights exactly (1,308 x 7, difference 0.0).

## 2. Liquidity rule
Rebuilt from the 5-minute volume with plain loops (30-day median, in at 100M, out under 50M, known at the day's end):
0 of 4,391 non-zero targets fall where a coin is not tradable; 0 cells differ from `lab.tools.tradable`. The row used is
the last midnight before the decision. Reading the next day's row instead would change 10 cells, so a late read would show.
Side effect confirmed: one Sunday opening that was not bought on Friday inside the window (SOL 2023-01-22; also ETH
2020-02-02 before it), and two Sunday noon full closes instead of half (SOL 2022-12-11 and 2023-06-04).

## 3. Determinism
Two fresh processes with different hash seeds: identical bytes. A context with the coins in reverse order: identical.

## 4. Longer history
No end date, no last-N rows, no whole-sample statistic, no file read. `lab.checks.lookahead`: passed, 25 cuts.
25 more cuts of mine on random decision rows: difference 0.

## 5. Judge, and my own replay (written without lab.engine)
The judge's file is identical to the engineer's except for its running time.
| | judge | my replay |
|---|---|---|
| base growth / drop / in-bar / Calmar / Sharpe | 23.2 / -18.2 / -18.3 / 1.28 / 1.55 | same |
| b double cost, growth / Calmar | 19.2 / 0.96 pass | same |
| c 15 min late, growth (share kept) | 23.0 (99%) pass | same |
| d halves, Calmar | 2.70 / 0.68 pass | same |
| g at 1.41x: orders, under 1%, largest since 2022 | 5,460, 99.96%, 1.09% **FAIL** | same, 2 orders above |

- The two orders: SOL 2022-11-25 21:05 (1.086%, $6.7k) and 2023-09-17 12:05 (1.013%, $3.5k). At 1.0x none is above 1%.
- Lab data issue. In the lab those hours show SOL trading $0.61M and $0.34M (spot). The real perpetual (deriv pack,
  perpkl_sol_1h) traded $5.7M and $5.3M. On real perpetual dollars the largest of all 641 SOL orders is 0.18%, and SOL's
  30-day median never fell below $187M a day from 2022, so the liquidity rule would not have removed it either.
  This is for the lab to decide for all books at once; it does not turn this result into a pass.

Mark f: 14 of 14 neighbours grow, middle Calmar 1.29. Steps are real for the lookbacks (a third to a half) and the early
hours (4 h); the two late hours move 3 h (14% of the clock figure). They cover the hours and lookbacks but not the
**weekday**, which matters most. My runs (growth % / Calmar): entry one day earlier 24.1 / 0.68; one day later
**-3.0 / -0.12**; exit one day earlier 15.2 / 1.78; one day later 25.3 / 0.76. Moving both entry hours together, or all
three lookbacks together, is harmless (18.1 to 23.9 / 1.10 to 1.65). So the money is made between Friday and Saturday
evening, and mark f does not test that choice.

## 6. Hindsight check on the change (from 2022-01-01, 1.0x)
| | growth | Calmar | Sharpe |
|---|---|---|---|
| audited primary | 21.8 | 1.20 | 1.56 |
| final | 18.7 | 1.03 | 1.45 |

Final is worse, not better. The gap is 49 SOL cells, all switched to zero, none added; 14 weeks hurt, 3 helped.
No sign that the change was fitted.

## Weak points that remain
- Lost 5.4% in 2025; Sharpe 1.98 in the first half, 1.03 in the second; 398 days under water.
- The window was found by a scan of 1,162 and 2023-25 was part of the choice (round-1 audit).
- The family walk-forward (18%) was not redone with the liquidity rule. The plan of about +6% a year is computed as the
  protocol says and is the lower of the two figures.
- Not re-checked here: the engineer's run without SOL and DOGE (13.7% a year).
