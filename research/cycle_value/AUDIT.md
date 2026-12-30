# Independent audit: cycle_value (2026-12-26)

Research years only. Scripts: scratch/audit_cycle_value/a1..a3.py (own percentile, own ratchet, own daily account).

## Verdict
| entry | reproduced | look-ahead | marks (judge) | candidate | judge's official size (25% in-bar drop) |
|---|---|---|---|---|---|
| primary | yes, exactly | pass | abcdefg | yes | x0.61, +29.7%/yr |
| alt1 | yes, exactly | pass | abcdefg | yes, but see 4 | x0.51, +34.2%/yr |
| alt2 | yes, exactly | pass | abcdef- | NO (g fails in the current judge) | x0.47, +22.4%/yr |

My rebuild gives the same weights to the last digit (max difference 0.0) and the same CAGR, drop, Calmar, Sharpe.

## 1. alt2 and mark g
The report says "abcdefg"; the judge was changed since. It now checks order size at the official size and counts
2 "orders": the opening of the BTC and ETH positions at once on 2020-10-01, ETH 1.18% of the hour. alt2's daily
steps are all under 0.5% of the account, so the judge sees none of the real orders. In my account run the 513 real
orders since 2020-10 have a largest share of 0.05%. The failure is an artefact of the check, not a capacity problem.
It stays "not a candidate" until whoever owns lab/marks.py rules on it; I do not override the judge.

## 2. Code against description
- Direction, coins, timing match. Day close plus 5 minutes; on the long grid the fill is a whole day later.
- On-chain values enter through ctx.ext_on before any percentile. On-chain 7 / 30 days later: Calmar 1.39 / 1.35.
- cap_mvrv_cur and issuance show no revision against a March 2026 copy. Values before 2021-02 were back-computed.
- Wording error: the reason given ("paid for buying into falls") is not what the code does. It buys only when price is
  above its 50-day mean, i.e. after a rebound.

## 3. Marks checked by my own calculation
- b, c, d, e: same as the judge (primary: x2 cost +49.8%; one day late +50.1%; halves 1.65 / 1.33; 10 of 14 years up;
  +39.8% without 2017).
- f: 8/8, 12/12, 10/10 neighbours grow, middle Calmar 1.36 / 1.72 / 1.13. The steps are gentle: outside them
  (researcher's own table) one-day or 14-day slices drop 67% / 55%, wide levels 60%.
- g, $2,000 account: median order $17 / $31 / $14, smallest $10. Works at a $5 or $10 minimum. At $25 and $100
  minimums orders are bunched and the result is unchanged (primary +30.2% / +31.9%).

## 4. Does the evidence confirm the entries?
- Walk-forward picks do NOT confirm. ratchet_alone: Calmar 0.80, drop 63%, picks a single MVRV rule each year. The
  blend sweep picks plain trend (share 0) in 7 of 12 years and never the 50/50 mix. Trend-dial, cycle and ratchet sweeps pick 0.70 to 1.10
  against 1.08 for the yardsticks. Only the 25 hand-moved variants of the finished rule score higher (1.41).
- Median of the 288 ratchets: Calmar 0.89, against 1.38 for the entry (above 91% of them). Averaging explains part.
- Reading choice was not extreme: among all 35 triples of 7 readings with the same mechanics it ranks 9th on Calmar
  (median 1.20) and 7th from 2019 on (1.29 against 1.13).
- Control missing from the report: the same slices on the 50-day mean with NO valuation. At a 25% drop, growth is

| | 2012-06 on | 2019 on | 2020-10 on (daily grid) |
|---|---|---|---|
| primary | 31% | 29% | 27% |
| 50-day slices, no valuation | 21% | 18% | 21% |
| BTC trend, vol target 60% | 36% | 21% | 19% |
| constant BTC | 20% | 15% | 13% |

  So the reading does add something over its price-only twin, but over the long window plain BTC trend wins.
- alt1 is that trend plus the ratchet: +34.2% against about +36% for the trend alone, correlation 0.95 with primary.
  It is not a second idea.

## 5. How many bets
Primary's large moves: bought 2014-12 to 2015-07, 2019-02 to 05, 2020-05 to 07, 2022-08 to 2023-03; sold 2016-02 to 03,
2017-08 to 2018-04, 2019-08 to 11, 2021-05 to 08, 2023-06 to 07, 2024-05 to 06. That is about 3 cycles (the third unfinished), 4 buying phases.
- Replacing the timing by a constant weight in any ONE cycle cuts Calmar from 1.38 to 0.89-1.01.
- "Beats 100% of 300 placebos" is overstated: neighbouring shifts are nearly the same test (correlation 0.75 at 120
  days, 0.29 at 240), so there are roughly 15 to 20 separate draws. Growth beats only 44% of them (the report says so).

## 6. Hindsight the look-ahead test cannot see
1. MVRV, Puell and the 200-week multiple were published in 2018-19 because they had marked the 2011-2018 turns. The
   first half (to 2019-03) is therefore not evidence for them.
2. Percentiles need the 2010-2013 bubble. History from 2013: drop 58%, Calmar 0.68. From 2015: Calmar 0.59.
   From 2019 on the start hardly matters (Calmar 1.25-1.31).
3. The mechanics (slices, "rich then under the 50-day mean", 50-day filter) were kept after several earlier sweeps.
4. The last cycle never read "rich" on the 200-week multiple (2024-25 maximum 0.66); weight at H is still 0.41.
   A full fall from there has no stop.

## 7. Honesty of REPORT.md
Honest on the main points (cycles, hindsight, plan about +5%, trend better on the long window, ETH as replication).
To correct: alt2's marks; official sizes now 0.61 / 0.51 (were 0.64 / 0.54); the placebo strength; the "buying into
falls" reason; it should say that the walk-forward picks do not select these entries.
