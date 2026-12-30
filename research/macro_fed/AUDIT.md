# Independent audit: macro_fed (2026-12-26, research years only)

Scripts: scratch\audit_macro_fed\a1..a4.py. Nothing of the researcher's was changed.

## Verdict
All three entries reproduce, use no future data, do what their text says and pass all seven marks, so all
three are formal candidates. The gate itself is a hindsight choice whose benefit rests on one episode
(March 2022 to June 2023). `primary` is the only one worth carrying on; read its +61.6%/yr as mostly
"long-only majors trend, with 2022 avoided".

## 1. Numbers
- Judge re-run: the base accounts are identical to the stored ones, marks abcdefg for all three.
  primary 42.5%/yr, in-bar drop -18.3%, Calmar 2.61, Sharpe 2.06 (x1.38: 61.6%, since 2022 30.3%);
  alt1 30.1%, -28.0%, 1.10, 1.29 (x0.88: 26.7%, since 2022 11.1%);
  alt2 61.2%, -25.2%, 2.53, 2.02 (x0.99: 60.3%, since 2022 19.4%).
- Own daily account (own costs and funding code): primary 42.7%, Sharpe 2.04; alt1 30.5%, 1.29. Agrees.
- Longest time under water: primary 730 days, alt1 752, alt2 990.

## 2. Code and publication times
- Score rebuilt from the raw series with a separate as-of join: difference 0.0 for all three entries.
- All five series are read through ctx.ext_on. Lag from period to use: funds rate, Fed balance sheet,
  Treasury account and reverse repo at least 2 days; M2 38 to 59 days. Balance sheet (from 2011-07) and
  Treasury account are first prints; M2 is a first print with the year-ago value of the same release.
- Direction, timing and coins match the descriptions. primary takes its signal from spot candles and
  trades perpetuals; the file does not say so in its description, the effect is small.

## 3. Hindsight the look-ahead test cannot see
- The three inputs were chosen after seeing 30 (disclosed). Among all 4,060 triples of the 30 inputs on
  primary's base, this one beats 99.4% on Calmar and 99.8% on Sharpe. The average triple has Sharpe 1.55,
  the same as no gate at all (1.55).
- Before 2022 this triple ranked 619th of 4,060 on primary's base, 542nd on alt1's, 192nd on BTC: nobody
  would have picked it then. The best triple up to 2021 made Sharpe 0.94 from 2022 on, against 0.84
  ungated and 1.33 for this one. Earlier rank says almost nothing about later rank (correlation -0.01 to 0.27).
- One episode: with the gate active only from 2022-03-09 to 2023-06-27, primary's Sharpe is 1.84; with it
  active everywhere except then, 1.67; no gate 1.55. By year the score added growth only in 2022 (+15%)
  and 2025 (+5%) and cost a little in the other four. Since 2023-07: Sharpe 1.75 gated, 1.56 ungated,
  with slightly less growth (37% against 40%).
- The long-only base was also picked after seeing that shorts hurt (sweep s4, disclosed).

## 4. Marks checked by hand
- b, c, d, e recomputed in my own account for primary and alt1: pass (primary: double cost 41.4%, 15 minutes
  late 42.1%, halves' Calmar 4.21 and 2.46, still grows without 2021).
- f: the files' NEIGHBOURS leave out the trend settings. With means, volatility days, risk, hike threshold
  and look-backs moved as well (15 neighbours each) all grow; middle Calmar 2.40 / 1.09 / 2.49. Pass.
- g: passes under the fixed reading (99.5 / 99.3 / 100% of orders under 1%, largest since 2022 0.44%). Single
  orders reached 7% (primary) and 40% (alt1) of the hour in the thin early months. A $2,000 account works with
  minimum orders of $5, $20, $50 and $100: growth stays at or above the official figure in every case.

## 5. Evidence for the gate
- For: no time-shifted copy of the score out of 696 did as well on the two majors books (0.1% on BTC); the
  score also helped on majors in 2018 to 2020-09 (Sharpe 1.06 to 1.26); the walk-forward of single gates
  (s8) picked M2 growth every year and made Sharpe 1.43 from 2022 against about 0.86 ungated.
- Against: on BTC from 2012, the surface with most rate cycles, Sharpe goes 1.89 to 2.02 (90% range of the
  gain -0.06 to +0.32), growth falls from 83% to 61%, and the score cost heavily in 2013, 2017 and 2019.
- Walk-forwards of s3 and s6 are not evidence: fed_liq was already in the menu because it had looked best.
- Independent tightening spells since 2012: about three (2016, 2017 to early 2019, 2022-23); inside the
  perps window one.

## 6. Honesty of the report
The summary's figures match the ledger and the judge, and it states the main weaknesses itself (one regime,
inputs chosen afterwards, little gain on BTC). Missing: research\macro_fed\REPORT.md did not exist when this
audit ran, though the guide requires it; the summary I was given was cut off in its weak points; the time
under water is not mentioned in what I could read.
