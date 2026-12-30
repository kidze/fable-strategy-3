# AUDIT of wide_xsection (independent; research years only, to 2025-12-26)

## Verdict
Both entries are candidates by the letter: seven marks reproduced, look-ahead test passed, checks 3 and 4 hold.
Neither is a published rule applied plainly; both are choices made after results. The blind walk-forward Sharpe is
**0.15**, so the plan is about +0.6%/yr (final) and +0.9%/yr (alt1). The researcher says so too.
The figure to quote for final outside the lab's nine is 0.79, but that book also holds BTC: its altcoins alone make 0.49.

## 1. Judge
Re-run: every field of both marks files equals the researcher's (same judge hash). Look-ahead passed.

| | final | alt1 |
|---|---|---|
| CAGR / in-bar drop / Sharpe, size 1 | +10.9 / -8.4 / 1.47 | +14.7 / -10.7 / 1.44 |
| official size, growth, since 2022 | x3.45, +40.2, +33.2 | x2.21, +33.2, +16.2 |
| Calmar 1st / 2nd half | 1.71 / 1.30 | 2.44 / 0.97 |
| without best year (2021) | +8.5 | +7.2 |

## 2 to 4. Code, universe, determinism
- Factor signs, day-end timing, fill 5 minutes later and funding known at settlement: right. No outside series used.
- My own 100/50 million gate equals the lab's on every coin-day (97,710 tradable). Targets on untradable coins: 0.
  Targets after a coin's last price: 0. Targets are rewritten every day, so none stands between gate checks.
- Two fresh processes: identical bytes. Shuffled coin order: largest difference 4e-16.
- Contexts cut at 2022-05-12, 2022-11-13, 2025-02-20: same coin list, weights identical (difference 0).
- 41 coins end before H. `bnx_presplit` never gets a carry score.
- Orders into hours without trades: final 2 (icp 2022-06-12, aia 2025-12-13), alt1 3 (the same and aia 2025-12-12),
  at most 1.9% of the account. FOR_RESEARCHERS trap 1 says such an order fails mark g; the judge leaves it out.
  Lab issue; money effect small (icp reopened lower, the position was short).

## Outside the lab's nine (lab window; my account has the same total profit)
| | final | alt1 |
|---|---|---|
| CAGR / Sharpe | +5.6 / 0.79 | +4.4 / 0.51 |
| since 2022, Sharpe | 0.79 | 0.09 |
| rough t-value over 5.2 years | 1.8 | 1.2 |

- final's row includes a BTC position worth 36% of its profit (0.120 of 0.329). Without it: +3.3%/yr, Sharpe 0.49,
  second half 0.25, 2023 negative. The report gives the BTC share for the full book only.
- With an equal-weight basket of tradable coins as the hedge instead of BTC: outside nine 0.55 (since 2022 0.45).

## Largest position and worst coin-day (official size, my 5-minute account)
| | final | alt1 |
|---|---|---|
| largest coin, in-day | 14.5% (trx long, 2024-12-03) | 13.4% (xrp short, 2021-01-30) |
| largest short | 11.0% | 13.4% |
| worst altcoin day, in-day | -6.5% (aia short, 2025-11-06) | -6.0% (xrp short, 2021-01-30) |
| BTC leg: largest, worst day | 118%, -9.6% (2021-05-19) | 11%, -0.8% at day's end |

The report's 11.4% and 10.6% are target sizes at the decision; prices moved them higher within the day.

## 5. Hindsight the look-ahead test cannot see
1. **Beta-neutral form of final.** Over the 150 pairs of the blind grid, beta minus dollar neutral is worth -0.04 Sharpe
   in the first half and +0.58 in the second. Nobody could have chosen it on first-half evidence. Dollar neutral, the
   same book has Sharpe 0.99, second half 0.50, 2023 -7.6%, drop -15.2% instead of -7.8%.
2. **It is partly one episode**: altcoins falling behind BTC. The mean BTC long grows from 5% (2021) to 19% (2025) at size 1,
   and BTC is 29% of the profit. With the basket hedge the second half falls from 1.27 to 0.91.
3. **alt1's two factors** are the two best of seven in the all-coin table, taken after seeing it.
4. final and alt1 swapped names after both were judged.
5. The liquidity-scaled cap came after a failed mark g. It adds 0.16 Sharpe to final and 0.07 to alt1. For final this is
   more than "may flatter slightly".

Not fragile to one factor: leaving any one out of final gives Sharpe 1.27 to 1.92 (outside nine 0.52 to 1.05).

## 6. Marks checked on my own account (written from the protocol; no engine code)
Total profit equals the lab's to three digits (0.717 and 1.051). My CAGR is slightly higher because my window starts at
the first position.
- b: Calmar at double costs 1.34 of 1.45 (final), 1.09 of 1.45 (alt1). Pass.
- c: 15 minutes late keeps 105% and 100% of growth. Pass.
- d: weaker-half Calmar 1.30 and 0.97. Pass.
- e: 6 of 6 and 5 of 6 years grow; without 2021 +8.9 and +7.5. Pass.
- g: largest order 0.66% and 0.76% of the hour. Pass, apart from the halted hours above.
- f: neighbours are real steps (25 to 50%) of the numeric settings. They do not move what matters most: beta or dollar
  neutral, and which factors. Mark f says nothing about those.

## 7 and 8. Walk-forward and evidence
| sweep | my walk-forward Sharpe | counts? |
|---|---|---|
| blind, all coins (300) | **0.15** (+0.9%/yr; -6, -3, +7, +7% in 2022..2025) | yes, the lowest |
| same grid, outside nine | 0.28 | diagnostic |
| same grid, majors / top 20 | 1.08 / 1.25 | diagnostic |
| turnover (30) | 0.55 | no, built on known books |

- The picks (carry1; carry+lowbeta+liq; mom+carry+liq twice) never include either entry. Ranked on the years before each
  pick, final's book was 54th to 92nd of 300 and alt1's 33rd to 54th.
- Average of all tried: Sharpe 0.61 (median 0.73). The entries' books: 1.31 and 1.42 on the same account.
- Find-then-confirm fails: first-half winner 2.86 -> 0.37 in the second half; the first half's top tenth gets 0.61, the
  same as all 300 (0.60). Rank correlation of the halves 0.33 (0.22 outside nine).
- The 300 variants amount to about 5 independent bets, over 5.2 years with one large altcoin cycle.
- The 0.15 is itself noisy (four years, standard error about 0.5). Equal weight in all 300 made 0.73 since 2022.
  That was computed afterwards, so it is context and not a plan figure.
- That the grid was fixed before any result rests on the researcher's word and the ledger order (its first entry).

## Report honesty
Honest: weak points, name swap, late cap and near-zero walk-forward are all disclosed, and its numbers reproduce.
Corrections: the summary marks alt1 `published_rule_applied_plainly: true`, which should be false; the BTC share of the
outside-nine row is missing; the beta-neutral gain being second-half only is not stated.

Scripts and logs: scratch/audit_wide_xsection/.
