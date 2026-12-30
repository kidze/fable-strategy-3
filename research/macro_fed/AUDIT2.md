# Round-2 audit: macro_fed final.py (2026-12-26, research years only)

Scripts: scratch\audit2_macro_fed\ (build, c1..c5, acct = own account code). Nothing of the engineer's was changed.

## Verdict
Candidate. All seven marks pass and checks 1 to 4 hold. No unlisted change found, every setting equals the audited one.
The round-1 caveat stands: the score's inputs were picked from 30 after seeing results.

## 1. Differences from primary.py
- Liquidity rule at the end (allowed). An untradable coin's share stays idle: the divisor still counts it.
- Trend means, volatility days and risk are now overridable, same values 20/50/100, 30, 0.5 (allowed).
- Helpers copied in; only the three audited inputs kept (allowed). 0.125 hike tolerance, 10-day reverse-repo age limit,
  start 2020-09-25, floor 0 and look-backs 63/126 unchanged.
- With the liquidity rule switched off the weights equal primary's exactly (max difference 0.0).
- "One file freezes the rule" is true for the family's code only: it still calls lab.tools, lab.longhist and lab.data.

## 2. Liquidity rule
Own gate from the raw 5-minute bars, using only days ended by each decision: 0 non-zero targets in an untradable coin;
final equals primary masked by my gate, difference 0.0. A gate read one day later or earlier would change 8 cells each,
so the timing is really tested. 481 coin-days cut, 59 since 2022, all SOL.

## 3 and 4. Determinism, longer history
Two fresh processes with different hash seeds: identical bytes. Reversed coin order and a context without the two late
coins: difference 0.0. ctx.end is used only to cut. Look-ahead test with 54 cuts passes (difference 0.0); 44 more cuts
placed on the days the gate flips are also identical. Outside series have no age limit except reverse repo, so a pack that
stops early freezes the signal silently: check coverage before the sealed run.

## 5. Judge and marks
The re-run gives the engineer's file back number for number: abcdefg, 30.9%/yr, drop 16.3% on closes (Calmar 1.90 uses this
one) and 18.3% in-bar, Sharpe 1.74, weaker half 2.14; official x1.38: 43.8%/yr, since 2022 29.1%/yr.

My own account (own costs, funding and fills):
| Check | Result |
|---|---|
| base | 30.9%, Calmar 1.90, Sharpe 1.74 |
| b double cost | 29.8%, Calmar 1.77: pass |
| c 15 minutes / 1 hour / 24 hours late | 30.5% / 30.5% / 31.6%: pass |
| d halves | 27.1% (Calmar 2.21) and 34.7% (2.14): pass |
| e without 2021 | 24.2%/yr, 5 of 6 years grow: pass |
| g at x1.38 | 2,622 orders, all under 1% of the hour, largest 0.34%: pass |
| $2,000 account, minimum order $4.9 / 20 / 50 / 98 | 43.8 / 44.2 / 47.5 / 49.7%: pass |

Neighbours are real steps (25 to 50% away); 13 of 13 grow, middle Calmar 1.77. Not exposed, tested here: hike tolerance
0.0625 to 0.375 (Calmar 1.83 to 1.90) and liquidity floor 50/25 to 200/100 million (2.22 to 1.52; growth 36.1% to 24.7%).

## 6. Hindsight check, from 2022-01-01
primary 21.8%/yr, Calmar 1.34, Sharpe 1.36; final 20.9%, 1.29, 1.32. Final is slightly worse, never better: the whole gap is
SOL in 2023. The change did not smuggle in an improvement.

## Weak points to carry forward
- Without the score: 28.1%/yr, in-bar drop 34.7%, Calmar 0.81; since 2022 16.6%, Calmar 0.58; at its own official size 19.4%/yr.
  The score supplies most of the Calmar and it is the part chosen with hindsight.
- Since 2022, Calmar is 1.29 at size 1.0; longest time under water 754 days; 2022 lost 3.2%, 2025 made 9.6%.
- Official size 1.38 rests on one worst drop; the same rule without the score needs 0.69.
