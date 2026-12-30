# Independent audit of family wide_trend (2026-12-26, research years only)

Entry files not changed (hashes checked before and after). Scripts and outputs: `scratch/audit_wide_trend/`
(`own.py` = my own liquidity rule, weights and 5-minute account; `a1`..`a4`, `wf.py`).

## Verdict
| entry | reproduced | look-ahead | marks | checks 3 and 4 | candidate |
|---|---|---|---|---|---|
| final | yes, identical file | pass (25 cuts + 6 of mine) | abcdefg | hold, one note (halts) | yes, thin |
| alt1 | yes, identical file | pass | abcdefg | hold | yes, but it is mostly a BTC/ETH weekly book |
| alt2 | yes, identical file | pass | abcdefg | hold | yes, weakest |

No leak and no bug found. The weakness is evidence, not code.

## What I rebuilt
- Liquidity rule from `traded_dollars`: 0 of 97,710 coin-days differ from `tradable`. Same list in six cut contexts.
- Weights from my own loops: largest gap to the files 6e-15. Same hashes in two processes; shuffled coin order: 1e-16.
- Own 5-minute account at size 1 (growth / drop / Sharpe): final +26.6% / -28.8% / 0.875, alt1 +37.6% / -25.0% / 1.363,
  alt2 +13.0% / -22.0% / 0.917. Equal to the judge. Marks b, c, d and e confirmed on it for all three entries, and the
  order-size half of g for final (99.98% under 1%, largest since 2022 0.56%).
- No written target on an untradable coin. Standing ones in final: icp 100 days (2022 halt), aia 14 (Dec 2025 halt),
  tomo 1; alt2: tomo 1. The coins were halted, no order could be sent, and closing them changes growth by 0.1 point.
- Delisted coins: 38 ended coins were held by final, paid out at their last close, +0.12 of 1.37 summed results.

## Coins outside the lab's 9 (the figure to quote; official size of the entry)
| | growth | Sharpe (5-95% range) | since 2022 | drop in-bar | growth resized to a 25% drop |
|---|---|---|---|---|---|
| final | +15.7% | 0.68 (0.03 to 1.30) | +13.4% | -27.5% | +14.7% |
| alt1 | +17.8% | 0.80 (-0.01 to 1.61) | +8.4% | -31.1% | +14.2% |
| alt2 | +8.6% | 0.53 (-0.19 to 1.22) | +2.3% | -24.4% | +8.6% |

Since 2022 the Sharpe of final (all coins) is 0.67 with a 5-95% range of -0.08 to 1.41: not proven above zero.

## Positions at the official size
- final: largest HELD position 12.0% (yfi short, 2020-11-07). The report says 8.1%: that is the largest target, and a
  short that goes wrong grows past its target. A doubling of the largest short would cost 12%, not 8%. Largest short at
  a daily decision since 2022: 8.6%. Worst single-coin day -3.4% at the day's end, -4.0% inside the day (yfi,
  2020-11-06); since 2022 -1.3%.
- alt1: largest 31.2% (BTC), worst coin-day -3.4%, -5.3% inside the day. alt2: 20.3% (BTC), -1.6%, -2.7%.

## Findings
1. **final sits on a local peak of its most important setting.** Mark f passes because 8 of its 10 neighbours move
   volatility windows, caps and size, which hardly matter. The two speed neighbours give Calmar 0.81 and 0.25 against
   0.92. The report quotes only the middle (0.86) and does not show the 0.25. Scaling all three speeds together by
   0.5 / 0.7 / 0.85 / 1.15 / 1.3 / 1.5 gives Calmar 0.36 / 0.54 / 0.60 / 0.75 / 0.32 / 0.12 and Sharpe 0.62 / 0.75 /
   0.77 / 0.81 / 0.55 / 0.33: every one below the entry. In trading days (21/63/252) the same published rule reads
   Sharpe 0.77, Calmar 0.57. A fair past Sharpe is about 0.65 to 0.75, not 0.88.
2. **The walk-forward does not pick final.** On the years before 2022 its variant ranked 254th of 384. The pick was
   alt1's rule (three of four years). final is a published rule chosen by the researcher after seeing both judged; the
   report says so. That swap lowers the past and raises the plan Sharpe (0.34 to 0.39) through the kinder factor.
3. **"Rebalance-day luck" is wrong as an explanation.** The researcher tried one phase. All three phases of every third
   day give Sharpe 1.02 to 1.19, and all seven weekly phases 0.90 to 1.25, all above the daily 0.88. Not adopting it is
   right (seen after the fact), but trading less often looks better in general, and a day late is better too (1.14).
4. **The profit is a few episodes.** Outside the 9, shorts earned in 2022 (+0.32) and 2025 (+0.20) and nothing in
   other years; longs earned in 2021, 2023 and 2024 and lost in 2022 and 2025. The LUNA weeks (1 to 19 May 2022) alone
   are 0.12 of 1.37. Without its five best coins final makes +14.8% (Sharpe 0.65).
5. **Breadth is smaller than the coin count.** The 384 variants are worth about 2.4 independent ones.
6. **alt1**: also a peak in speed (neighbours Calmar 0.54 and 0.77 against 1.50), correlation with BTC 0.64.
7. **alt2**: the paper is from 2025, so its rule was published after most of this window had been seen by its authors.
   The 0.45 factor is generous for it. Correlation with alt1 0.82: not a different idea by the lab's 0.7 line.
8. The hour of the daily decision does not matter much: final Sharpe 0.84 to 1.05 over six hours (00h is near the low
   end), outside the 9 0.66 to 0.92.

## Published or chosen here
final: published rule applied plainly (sign of 1/3/12-month returns, long and short, inverse volatility); the cap, the
40% book target and the choice of it among other published rules are the lab's. alt1: chosen here. alt2: published, with
the lab's universe, cap and risk.

## Walk-forward (one winner at a time, 2022 to 2025, my own computation; lab stitching in brackets)
| blind grid | Sharpe | growth | average variant 2022-25 |
|---|---|---|---|
| all coins | 0.62 (0.62) | +12.4% | 0.50 |
| 7 majors | 1.17 (1.17) | +14.1% | 0.67 |
| outside the 9 | 0.15 (0.14) | +0.9% | 0.25 |

All three use one grid fixed before the first result (script 17:29, first ledger line 17:30:45 local). "Questions" is
not blind and does not count. The LOWEST blind figure is 0.14, from the outside-9 view. The entries trade all coins, so
the like-for-like figure is 0.62; with it final's plan rests on 0.88 x 0.45 = 0.39 (about +7% a year). With 0.14, as
PROTOCOL item 7 is written, every plan here is under +1% a year. Which reading applies is the lead's decision, and it
should be the same one for every wide family. Picking by Calmar instead of Sharpe lowers the all-coins figure to 0.39.

## Honesty of the report
Honest on the main points: it says trend is weak outside the majors, that the blind pick failed there, that final does
not beat the majors books, and it discloses the swap. To correct: the 8.1% / "costs 8%" squeeze figure (12%), the missing
0.25 speed neighbour, and the "rebalance-day luck" sentence.
