# AUDIT of trend_slow (independent, 2026-12-26)

Scripts: scratch/audit_trend_slow/ (a1 = own rule and own account, r1 to r4 = checks). Research years only.

## Verdict
No entry passes all seven marks as the lab computes them. `primary` is real and reproduces exactly; it misses
only mark g, and only because the judge assumes spot volume = 10% of perp volume. On measured Binance spot
volume it passes, narrowly (99.1% against 99% needed). Whether measured volume replaces the assumption is the
lab's decision; I did not override the mark. `alt2` is the same book (correlation 0.98), not a second idea.
`alt1` is called CANDIDATE by the judge only because market size is never tested on the long daily grid.

| | primary | alt2 | alt1 |
|---|---|---|---|
| growth / drop in bar / Calmar / Sharpe | +51.8% / -24.0% / 2.16 / 1.93 | +54.8% / -24.2% / 2.34 / 2.06 | +69.0% / -60.2% / 1.34 / 1.63 |
| size for a 25% drop, growth there | 1.04, +53% | 1.04, +56% | 0.25, +17% |
| 2022 to 2025 only (scale 1) | +18.9%, Sharpe 1.03, Calmar 0.84 | +19.3%, 1.06, 0.88 | not run |
| judge's marks | abcdef- | abcdef- | abcdefg (g hollow) |
| share of $100k orders under 1% of the hour: judge | 97.6% | 97.6% | not computed |
| same, measured spot volume, executed orders | 99.1% | 99.0% | 65% (Bitstamp day / 24, 2012 on) |

## What was checked
1. Judge re-run: all reported figures confirmed. Look-ahead test repeated with 57 cuts each: pass.
2. Code: does what it says. Own rule code gives identical targets (difference 0.0, same no-order pattern) for
   primary and alt2. Daily closes are cut at publication; decisions stamped 00:05. alt1 fills a day late, as stated.
   Detail: the 20% band compares target with last TARGET, not with the holding; positions drift between orders.
3. Marks b, d, e recomputed with an own account: identical (double cost +50.6%, Calmar 2.07; halves 4.02 / 1.41;
   4 of 6 years up; +27.7% without 2021). On real Binance spot prices filled at 01:00: +51.6%, Calmar 2.17.
4. Mark f with 21 own variants (single speeds, fast only, slow only, tranches 1 to 10, band 0 to 50%, gates):
   all grow, middle Calmar 2.14, lowest 1.60. Not a sharp setting.
5. Mark g. primary and alt2: 22 orders over 1% on measured volume, 21 DOGE and 1 SOL, all before 2020-12-13.
   $2,000 account: minimums of $5 to $100 all work (primary Calmar 2.1 to 2.5).
   alt1 on Bitstamp: 7% of orders pass in 2012-13, 10% in 2014-16. On Binance spot BTC all pass from 2018 on.
6. Is it trend, or just the coins rising? Same coins, same volatility scaling, always long: Calmar 1.14
   (+25% at a 25% drop). Constant average weights: 0.47. Trend votes shifted in time (100 shifts): median Calmar
   0.49, 95th percentile 1.25; 2% of shifts match the real one. The timing adds something real.

## Hindsight the look-ahead test cannot see
- Coin list. All seven: Sharpe 1.95. Without DOGE and SOL: 1.60, Calmar 1.65. BTC/ETH/XRP/ADA: 1.49. BTC: 1.23.
- Window opens on 2020-10-01, just before the largest run; first-half Calmar 4.0, second half 1.4.
- alt2's gate (100 days) was added after seeing sweep 8. Its daily gain over primary has t = 1.05 (second half 0.38).
- The settings themselves are broad and round; they are not where the hindsight sits.

## Honesty of the evidence
- All 675 five-minute-grid curves of the family: median Calmar 1.12, mean 1.20, against 2.16. Median of the
  seven-coin long/flat group (200): 1.93. The pick is near its own group; the gap to the rest is coins + no shorts.
- 2022 to 2025: median variant 0.56, primary 0.84.
- Walk-forward over the whole family, 2022 to 2025: +19.7%/yr, drop -20%, Calmar 0.98, Sharpe 1.07. It confirms the
  family (7 coins, long/flat, spot) at under half the headline Calmar. 0.45 x past Sharpe gives +19%/yr.
  The stated plan of +12 to +19% is fair; the past +53% is not a planning figure.
- Independent bets are few: about 3.6 effective coin bets; 26 exposure episodes, 8 winners, the top 3 make 96% of the
  sum; 6 months make 92% of it. Without the best 20 days growth is +22%. Alpha over BTC: t 3.85 in full, 1.71 for 2022-25.
- Under water 756 days (2021-11 to 2023-12), and 383 days and still 13% below its peak when the window ends.
- REPORT.md was not in the folder at audit time, so only the summary could be checked. Sweep 14 is in the ledger
  three times with the same result; sweep 11 has no curves, hence no walk-forward pick.
