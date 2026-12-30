# wide_shock: independent audit (research years only, 2026-12-26)

Auditor's code: `scratch/audit_wide_shock/` (own.py = own liquidity rule, own signal, own 5-minute account; wf.py; probe.py;
det.py; clus.py). Nothing of the family was changed.

## Verdict
| entry | numbers reproduced | look-ahead | marks | liquidity / universe | candidate | worth |
|---|---|---|---|---|---|---|
| final | yes, identical file | pass (25 cuts + 6 of mine) | abcdefg | hold, one note (halted coin) | yes, formally | plan about +2% a year |
| alt1 | yes, identical file | pass (25 + 6) | abcdefg | hold | yes, formally | none: no event-level support, use nowhere |

Both are "chosen here" (factor 0.25), not a published rule applied plainly. The researcher's "weak" is right.

## What was checked
- Judge re-run: both JSON files equal the researcher's, field by field.
- Own account and own targets: final +44.6%, in-bar drop -44.7%, Sharpe 1.195 at size 1; +21.5% at x0.4665; alt1 +19.8%,
  0.763, +11.1%. Equal to the judge to the 4th digit. Marks b, c, d recomputed and confirmed (e from the years).
- Own weights equal the files' weights in every cell for all three universes. My liquidity rule differs from the lab's
  in 1 of 795,800 coin-days. No outside series is used.
- Two fresh processes give one hash; shuffled coin order gives identical weights; six contexts cut on crash dates give
  the same coin lists and the same weights.

## Liquidity rule and dead coins
No order was sent in an untradable coin. One standing target sits on one: AIA. The final bought it on 2025-12-11 12:05,
15 minutes before trading in it stopped for good; the coin leaves the tradable list on 12-13 and the target
(4.7% of the account) stands for 318 hours to the end of the window. It could not have been sold, so this is the halt trap
and not a coding fault, but the book carries 4.7% of the account at a stale price. If it were worth nothing, growth at the
judged size would be about +20.4% instead of +21.5%. The rule by design buys coins that are about to be halted or delisted.
LUNA's position is paid out at its last close. Targets of dead coins stay in the table after the data end; the account ignores them.

## Coins outside the nine (own account)
| | size 1: growth / Calmar / Sharpe | judged size: growth / Sharpe | since 2022 at that size |
|---|---|---|---|
| final | +39.6% / 0.91 / 1.12 | +19.6% / 1.16 | +8.9% |
| alt1 | +12.2% / 0.30 / 0.55 | +6.7% / 0.50 | +4.8% |

The researcher's Calmar for the final outside the nine is 1.06 (hourly account); on 5-minute marks it is 0.91.

## Position size and single-coin risk (judged size): understated in the report
- "Largest target 4.7%" is not the largest position. The cap is restored only at 00:00 UTC (or when the coin count
  changes): AIA grew to 17.4% of the account on 2025-11-06. alt1: MYX 18.3% on 2025-09-08.
- Worst single coin: final LUNA -6.9% of the account in 24 hours (-2.9% inside one UTC day); alt1 AIA -8.7% (-2.3%).
  "Up to about 4.7% per day held" is too kind. The researcher's own file held -7.8% and the report did not mention it.
- 19% of the final's profit at size 1 is funding received on crashed coins. The report says this only of alt1.

## Hindsight
1. **The final was swapped after a failed mark.** `final.py` was first the no-pick average of all 30 capitulation variants.
   Its judge run failed mark d (weaker half 0.296 against 0.30; `scratch/wide_shock/capit_average.marks.json` carries the
   file name `final.py`). At 18:18:52 that code went to scratch and the best variant of the 30 became `final.py`. The report shows the
   average, its failure and that the final was picked from it, but not that it had been the entry. The seven
   marks therefore reward the more fitted book over the more honest one. The average: +16.7% a year, Sharpe 0.83, +5.2% since 2022.
2. The 30% fall. Size-1 Sharpe by threshold: 15% 0.62, 20% 0.52, 22.5% 0.59, 25% 0.84, 27.5% 1.10, 30% 1.20, 32.5% 1.18, 35% 0.91,
   40% 0.70. So it is a hill from 27.5 to 32.5%, not a single point, but both real neighbours have Calmar 0.31 and 0.33,
   under half of the pick's 1.04. Mark f passes on the other settings (window, hold, cap, check clock).
3. alt1's long side was chosen after the sweep (stated). The 18 short twins lose.
4. Capitulation buying was already known to work on these years in this lab, so even the "blind" grid was blind only in its
   numbers. Sharpe ratios inside it are not from an unseen idea.

## How much evidence there is
Independent episodes (stretches with a position, gaps over 24 h), judged size, log growth:
| | episodes | mean | t | best 3 | total without the best 3 |
|---|---|---|---|---|---|
| final, all coins | 67 | +1.5% | 2.7 | 52% | +0.49 |
| final, outside the nine | 60 | +1.6% | 2.4 | 56% | +0.41 |
| final, outside, from 2022 | 51 | +0.7% | 1.5 | 91% | +0.03 |
| alt1, outside | 29 | +1.2% | 0.8 | 184% | -0.28 |

- From 2022 on, three episodes in the outside coins (2024-08-05, 2025-10-10, 2025-12-14) make nearly everything.
- Two coins listed in late 2025 (AIA, BEAT) carry 24% of the final's profit. Without them: +17.7% a year, since 2022 +5.4%
  instead of +9.9%. Without the best five days: +8%.
- Find on 2020-10..2022, confirm on 2023..2025: Sharpe 1.56 to 0.85, episode t 1.55 after 2022, and the equal-weight event mean
  turns to -0.4%. Not refuted, not confirmed. The -15% event (417 clusters, t 4.35, both periods; not recomputed here) is the family's
  best evidence, and it is not what the final trades. MYX is alt1: without it alt1 makes +7.5% a year.

## Walk-forward (own code, from the stored curves)
| sweep | blind | Sharpe | growth | picks 2022, 23, 24, 25 |
|---|---|---|---|---|
| blind_all_capfix | yes | **0.20** | +2.1% | coin 30% h12, coin 30% h24, coin 30% h24, squeeze long 15% h72 |
| blind_all (cap not held) | yes, faulty cap | 0.71 | +18.8% | coin 30% h12, then h24 three times |
| funding_as_exit, price twins | no curves | none | | |

The lowest blind figure is 0.20. In the correct sweep the final's exact variant is the pick in 2 of 4 years (2023, 2024). The 2025
pick was decided by 1.33 against 1.23, so 0.20 is fragile downwards and upwards; picking by Calmar gives 0.52. The file's
docstring does not mention the 2025 squeeze pick. Average of all 30 capitulation variants: 0.85 full, 0.32 since 2022.
Plan: Sharpe min(0.20, 1.20 x 0.25 = 0.30) = 0.20 at 17% volatility, about +2% a year. alt1: 0.19, about +2%.

## Honesty of the report
Honest in its verdict, weak points and failed ideas. Three omissions, all in the entry's favour: the swap of the final (Hindsight 1), the
real single-coin sizes and losses, and the funding share of the final.
