# Referee: the claims in report/REPORT.md

26 December 2026. Own code in `scratch/referee_report_claims/` (a to d), from the raw result files, the curves and the lab's engine. Reviewed: the draft of commit `fad1457`.

**Verdict.** The figures are right. The main sentence (nothing here is proven to make 30% a year inside a 35% stop) is supported. Paper-trading the trend book at x1.0 is a defensible judgment, but the report must say that it is one: it overrides the lab's own rules in two places without telling the reader. Several explanations are also wrong.

**Recomputed, all agree:** found_trend +37.0% / 16.8%; the fixed pick +0.7% / 15.7%; mix +15.9% / 14.8%; mix_majors +26.8% / 21.1%; Bitcoin -44.9% / 57.9% (the report prints -44.8%); fourteen rules +1.2% on average, six mixes +7.5%; trend book at x1.0 +23.4% / 11.0%; size rule: share 0.234, row 0.20, half size. The fixed pick at half size, run and not estimated: +1.1% / 8.0% (report: about +0.6% / 7.7%).

## Must fix
1. **The recommendation was changed after the test and the top of the report does not say so.** By items 19 (c) and 21 (c) the fixed pick is NOT withdrawn: the rule still gives it, at half size, for paper and real money alike. The report puts the trend book on paper instead and says no to real money, then writes in section 1 "I am not swapping it afterwards".
2. **The lab's own size rule, applied to the trend book, gives x1.54 and not x1.0** (believed share 0.40; growth 11.8% a year against 10.8%; stop 56% against 15%). x1.0 is still arguable: on the middle path it wins, 10.3% against 7.7%.
3. **The unseen gain came from the short side, which earned almost nothing in the past.** At x1.0, unseen year: shorts alone +23.3%, longs alone +0.1%. Past: longs +31.8% a year, shorts +1.9%. So the year did not confirm the edge the past showed.
4. **"The one book here that earns when the coins fall" is false.** The wide trend book and both yardsticks did too. In the 26 past months in which Bitcoin fell, the trend book averaged +0.5% and grew in 9.
5. **"A size that keeps the stop far away"**: the report's own table has the stop hit in 23% (30% lasts) or 9% (50% lasts) of three-year runs.
6. **Section 2 is wrong on three points.** trend_slow did not have the best blind record (0.99, against 1.26 and 1.00); it came first through the kinder factor for published rules. The day rule is in BOTH mixes (+5.7 and +6.0 points). The gap is the trend book (+10.7) and the Fed-day rule (+8.8, eight events, which section 5 calls luck).
7. **"1% for the pick, 14% across the six mixes" mixes two measures.** By Sharpe: pick 4%, mixes 14%, rules nothing, trend book 72%. The last figure is left out exactly where sizing up is refused.

## Should fix
8. "Once in 700 years" needs tidy, independent days. Redrawn past days in blocks give 1 in 340 (20 days) or 1 in 85 (60 days); the protocol's own error of 1.2 gives 1 in 150.
9. "Mostly selection": true for coin-against-coin and crowd rules (middle variant 0.36 and -0.20). Not for trend and cycle rules, whose middle variant already had 1.2 to 1.3. Those had good years.
10. "Still too kind on average": the gap (4.4 against 1.2) is inside the noise (about 5 points). The stronger point is missing: plan figures did not rank the rules (rank correlation -0.2).
11. "Long or in cash lost a little", "market-neutral lost a little": leaves out +14.6% and +2.4%, and -39.5%.
12. The plain yardstick beat the tuned book for its risk (Sharpe 1.59 against 1.31). The four trend books are largely one bet, not four confirmations.
13. At x1.0 the smallest account is about 1,500 dollars and the largest about 460,000: they go up, not down to two thirds.
14. "Only if about two thirds lasts" is the test for the LARGE size. Half to standard pays from 25%.
15. The pre-registered test ("mix") was confirmed; the verdict does not mention it.
16. The path: up 2% after eight months; without its five best days the year is -4.5% at x1.0.

## Hold up
- Best of fourteen by luck: average +31%; 28% chance of +37% or more, 67% chance of a Sharpe this high.
- 30% a year needs a Sharpe of about 1.3, and even then the stop ends 22 to 39% of three-year runs.
- cycle_value: 0.0 difference in 4,987 decisions; the extra one repeats the target. mix_blind was marked down only for this.

## Fairness
Not too harsh on real money, not hiding. A little too sure in "a 10%-a-year edge" (it is a belief; the plan is 6.5%). No other book is better supported: "mix" has the cleaner test, but at half size it made +6.8%, +3.4% at double costs. x1.0 to x1.3 is the sensible range.
