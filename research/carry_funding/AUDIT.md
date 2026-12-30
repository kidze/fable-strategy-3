# Independent audit of carry_funding (2026-12-26, research years only)

Scripts: scratch/audit_carry_funding/ (own.py = own signals and own account; t1 to t6 = the checks).

## Verdict
| entry | reproduced | look-ahead | marks | candidate | comment |
|---|---|---|---|---|---|
| primary | yes | pass | abcdefg | YES | sound; overlaps another family's book, see below |
| alt1 | yes | pass | abcdefg | yes, by the marks only | walk-forward does not confirm it, flat for 18 months, rests on ADA and SOL; do not carry forward beside primary |
| alt2 | yes | pass | a-cdefg | NO (b) | an honest 3 to 5%/yr cash product; short leg reached 5.6x, not 1.9x |

## Reproduction
- Judge re-run: base figures and marks identical to the researcher's for all three.
- Own rebuild from raw 5-minute bars (weights agree to 0.005 or better, the maximum over 1,912 days):
  primary +35.5%, drop -15.7%, Calmar 2.26, Sharpe 1.76. alt1 +31.1%, -29.8%, 1.04, 1.16. alt2 +8.4%, -0.4%.
- Marks b, c, d, e recomputed on the rebuild; all match the judge to about 0.1 point.
  Primary: double cost +32.0% / 2.00; 15 min late 100% kept, 1 hour 97%; halves 2.50 / 2.21; without 2021 +29.0%.
  alt1: +25.6% / 0.86; 100%; halves 1.30 / 0.98; without 2021 +20.6%.
- Mark g: 99.2% (primary) and 99.1 to 99.2% (alt1) of orders under 1% of the hour, also at the official size.
  The breaches sit almost all in Oct-Dec 2020 (17% of that quarter's orders); from 2021 close to none.
- $2,000 account with today's real minimums and lot steps per coin: primary +54.2%, Calmar 2.43 at x1.46; fine.

## Code against text
- Direction, timing (01:00 UTC, 00:00 settlement included, fill 01:05), coins and weighting are as described.
- No outside series is used by any entry, so no publication-date risk.
- Funding rates tie often (34% of days on the 1-day look-back). The file averages tied ranks correctly.

## Hindsight and robustness
- Shuffling which coin gets which funding history (150 draws): alt1's Sharpe is never reached (95th percentile 0.59
  against 1.16), nor the primary's with its momentum half kept (1.38 against 1.75). Funding does carry information.
- 20 wider settings of the primary all grow, Calmar 0.85 to 2.84. Weak edges: 60-day funding (0.85), smoothing 10 days (0.93).
- Leaving out coins: primary Calmar 1.45 to 2.26 with one out, worst pair (SOL+ADA) 1.04. alt1: 0.45 without ADA,
  0.14 without SOL and ADA.
- The primary sits 6th of 96 by Calmar and 14th by Sharpe in its sweep: not the maximum, but the sweep was run after the
  half-and-half mix had already been seen to win on the whole window (xs_variants), so its walk-forward is not blind.
- The seven coins are today's survivors. No test here can remove that.

## Report honesty
Figures are honest and the main weak points are declared. Corrections:
1. "Mostly a level effect, a few persistent bets" is not supported. Constant average tilts with the same gross LOSE
   (-10%/yr, hindsight included); an expanding average of past weights makes +4%/yr; the changing part makes +32%/yr, Sharpe 1.23.
2. alt2's "short leg at 1.9x" is only the opening figure. Futures cash fell to 15% of the account (2021-01-03) and the
   leg reached 5.6x; above 3x for 2% of the time. The daily re-size with a cash transfer is essential.
3. Overlap understated ("compare before mixing"): xsection/primary is the same idea (half funding rank, half strength rank,
   the same seven coins), scored about 20 minutes earlier. Daily correlation 0.81 with this primary, 0.65 with alt1.
   Only one of the two can be a finalist; they are not two independent confirmations.
4. That family's own momentum sweep (192 variants) has a middle Calmar of 0.30, against 1.04 for the six look-back sets
   here, so the momentum half is flattered by the 14 to 60 day choice.
5. Before the window (2020-02 to 2020-09, fewer coins) alt1 lost 13%/yr annualised; the primary made +27%. Not in the report.

## Walk-forward and how much evidence there is
- Primary: +31.1%, Calmar 2.48 (picking by Calmar instead: +34.2%, 2.9). Confirms.
- alt1: +1.8%, drop -50%. Does not confirm. Restricted to the rank books, the entry's own type, it is +20.8%, drop -35%.
- alt2: +4.8%, about half its headline; most of the past came from 2021 (+25%).
- Averages against picks: primary sweep's middle Calmar 1.50 (1.83 at the same mix) against 2.26; alt1's 0.63 against 1.04.
- Evidence: 5.2 years, seven coins, two nearly independent signals (correlation 0.06). t-statistic 4.0 for primary, 2.6 for
  alt1, before any allowance for selection. The best four quarters gave 65% of primary's log growth and 95% of alt1's.
- Fading: last 12 months primary +10.3% (Sharpe 0.78), alt1 -1.0%; last 18 months +22.1% and +2.3%.

Plan figures (about +19%/yr primary at x1.46, +2% alt1, 3 to 5% alt2) are computed as the protocol asks and are reasonable.
