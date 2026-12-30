# AUDIT of cycle_clock (independent; research years only)

Scripts: scratch/audit_cycle_clock/a1..a4.py. Nothing of the family's files was changed.

## Result
| entry | reproduced | look-ahead | marks | candidate |
|---|---|---|---|---|
| primary | yes, to the digit | pass | a-g pass | yes, on the marks only |
| alt1 | yes | pass | **g FAILS** (judge skipped the order-size half) | **no** |
| alt2 | yes | pass | a-g pass | yes on the marks, but the same bet as primary (daily correlation 0.96) |

Own clock and own daily money loop, no shared code: clock equal on all 3,457 days, primary's weights equal to 1e-16,
CAGR / drop / Calmar / Sharpe, halves and double cost equal for all three. So marks b, d, e are confirmed independently.
Marks b, c, d, e, f also hold on the 5-minute grid from 2020-10 (15 min late keeps 101-102% of growth).

## Problems
1. **alt1 fails mark g.** The judge prints no order-size check for long-grid files and passes g by default. The lab's own
   capacity() on the 5-minute grid from 2020-10, $100,000 account: 89.3% of orders under 1% of the hour's volume at size 1,
   92.9% at the official 0.66 size; 99% is needed. By year at 0.66: 54% (2020), 97, 96, 91, 95, 99.4% (2025).
   Worst orders: DOGE 137%, SOL 45% of the hour. Still 97.7% if spot volume were 30% of perp volume instead of the lab's 10%.
   primary 99.2% / 99.4% and alt2 99.4% / 99.6% pass. $2,000 accounts work for all three.
2. **Borrowed money on "long / cash" spot.** Size goes to 1.5x. Spot weight is above 1 on 19% of days for primary and alt2
   (30% of days in the market), 15% for alt1; no interest is charged and the report does not say it. Capped at 1.0:
   primary +60.9%, Calmar 2.01; alt1 +81.9%, 2.45; alt2 +69.3%, 2.29. Borrowing at 12%/yr costs under 2 points a year.
   At the official size it nearly vanishes (7.5% of days, max 1.06; alt1 none).
3. **The clock adds little that can be shown.** Same rule without it: Sharpe 1.50 against 1.56. Paired block bootstrap of the
   gain +0.06: 5-95% range -0.19 to +0.29 (90-day blocks), one third of the draws at or below zero. Seven coins: 1.73 vs 1.78.
   Its worth is a smaller drop, and that comes from one episode: ignore the clock in 2022 and primary's Calmar is 1.31,
   below trend alone (1.44). It cost 0.81 of log growth in 2017.
4. **The halving is not what works.** Primary's exact rule on fake 1461-day cycles started at 17 dates (every 91 days) gives Calmar
   1.73 to 2.11 (median 2.03, real 2.26). Any start date works: the rule is "do what BTC did four years ago". Against the
   same on/off pattern slid along the calendar (243 shifts) the real one beats 97% on Calmar, 91% on Sharpe.
5. Trend alone on BTC also passes the seven marks, so passing them is no evidence for the clock.

## Hindsight the look-ahead test cannot see
- The four-year period and the long/flat use of it: known from 2018 and 2022, the same two episodes that score it.
- The first signals (2016-20) rest on ONE past cycle; a trader in 2016 had no ground to use this template.
- Trend 20/50/100, 60% volatility target and 45/90/135-day widths are mid-table, not peaks (half 120 is better).
  Taking the template clock rather than the calendar-year one was a choice made after the sweep, against the best row.
- alt1's coin list is today's majors. Cost figures are 2026 order books applied back to 2016.
- alt2 before late 2019: a perp short that did not exist in the lab's data, with no funding. On 2020-10 onward (real funding) it holds.

## Report honesty
Verdict WEAK, the plan below the bar and the few cycles are stated openly; sweep averages and walk-forward picks match the
ledger. To correct:
- "clock + trend beats trend alone and clock alone in both halves" is FALSE by the report's own table: second half BTC
  1.08 vs clock alone 1.36, first half 4.07 vs trend alone 4.13; seven coins 1.78 vs 2.16 and 4.00 vs 5.44.
- "1461-day fakes with other anchors do half as well" is FALSE: 1.40 against 1.54-2.14 there, about 90% for the entry's rule.
- "beat 92-99% of the placebos": 88% for one of the eight (worst stretch, alone).
- 1.5x spot leverage is not mentioned.

Walk-forward picks do not confirm primary: clock alone 0.92 (average of all 0.93), clock x trend 0.95 (average 1.02); they
pick the calendar-year clock, never the template. Volatility sizing 1.84 (average 1.92) and the perp short 1.76 (2.02) are
nearer. alts_lag 3.07 starts in 2020, so it holds one bear market. Average of all variants is not far below the pick once
volatility sizing is on.

Independent bets: two bear markets (2018, 2022); in practice 2022 decides. Plan at 25% drop: +7 to +10%/yr, under the +12% bar.
