# wide_transfer: the majors' audited finals, unchanged, on every liquid coin
A measurement, not a search. Twins are never finalists. Research years only (2020-10 to 2025-12).
## Forced choices, written BEFORE any result
1. Coins: "all" = every coin of the wide store `tradable` allows that day; "majors" = the lab's 7;
   "outside" = all but the lab's 9. BTC stays readable as xsection's market factor in "outside".
2. N: in "all"/"outside" the number tradable at the decision time replaces the fixed 7 (or the final's "coins
   with a view" count, trend_slow and macro_fed). "majors" keeps the final's divisor and must equal the final.
3. trend_slow, macro_fed: the 7 keep long daily data; others use wide daily perpetual closes. trend_slow keeps
   spot for the 7; others are perpetuals (no spot in the store), so they pay funding.
4. "Market" averages (volatility's crash signal and equal shares, carry's average volatility) run over the
   day's tradable coins.
5. bnx_presplit (no funding record) left out of found_trend, xsection, carry_funding.
6. Outside the 7: no order in an hour with no traded dollars.
7. Caps: each final's own, none added (the rank books have none). One extra reading
   for the rank books, fixed then: at most 0.10 per coin ("cap10"). volatility, clock, momentum: long only.
8. intraday_momo: per-coin risk 0.0066 (and its cap) x 7/N.
9. Account rules unchanged (no order under 0.5%); a 6-dollar minimum shown beside it as a diagnostic.
## Proof of equality
All 8 twins restricted to the 7 reproduce their final weight for weight (same rows, same columns, no NaN
mismatch, max difference 0.0; momentum: 20,190 rows).
## What carried over (the answer)
| rule | Sharpe majors | Sharpe outside | ratio | corr of daily returns | outside, official size %/yr | since 2022 |
|---|---|---|---|---|---|---|
| intraday_momo | 2.49 | 1.77 | 0.71 | 0.69 | +26.5 | +15.2 |
| xsection | 1.89 | 1.29 | 0.68 | 0.14 | +23.8 | +6.5 |
| intraday_clock | 1.72 | 1.14 | 0.66 | 0.68 | +14.6 | +9.8 |
| carry_funding | 1.61 | 1.06 | 0.66 | 0.17 | +17.8 | +5.8 |
| volatility | 1.19 | 1.03 | 0.87 | 0.85 | +19.3 | +9.6 |
| macro_fed | 1.85 | 0.87 | 0.47 | 0.76 | +16.4 | +8.8 |
| found_trend | 1.83 | 0.84 | 0.46 | 0.68 | +24.8 | +19.5 |
| trend_slow | 1.72 | 0.62 | 0.36 | 0.73 | +9.2 | +2.2 |
* Every sign carries over. The size does not: outside Sharpe is 0.36 to 0.87 of the majors' (median 0.66).
* The strongest evidence is xsection and carry: nearly uncorrelated with their majors versions, so close to a
  second experiment. Both lost in 2022 outside (-8.5, -5.8) where the majors made +18.5.
* The directional books share the market with their majors versions (0.68-0.85): weaker evidence.
* Slow trend transfers worst. Funding on perpetuals explains only ~3 points of its gap.
* Equal-risk average of the 8 daily series (a description, scaled with full-sample volatility, not a book):
  Sharpe 3.00 majors, 2.35 all, 1.78 outside. Outside by year: 2.70, 3.02, -0.60, 2.72, 1.81, 0.03.
  On coins no rule was built on, 2022 lost and 2025 was flat.
## The judge (universe "all"; momentum not run, about an hour of work per pass there)
| twin | marks | official size | CAGR there | since 2022 | note |
|---|---|---|---|---|---|
| trend_slow | abcdefg | x1.39 | +22.0 | +4.3 | |
| found_trend | abcdefg | x2.46 | +44.6 | +26.6 | |
| macro_fed | abcdefg | x1.83 | +32.0 | +13.6 | |
| xsection | abcdef- | x1.33 | +34.9 | +14.0 | one coin's order 1.01% of its hour (limit 1%) |
| carry_funding | abcdef- | x1.39 | +17.2 | +12.3 | same, 1.09% |
| volatility | abcdefg | x0.53 | +17.9 | +10.3 | |
| intraday_clock | abc-efg | x0.78 | +17.0 | +11.3 | second half Calmar 0.18 |
| intraday_momo | not judged | x1.14 | +37.4 | +20.1 | look-ahead: cuts 2022-03, 2023-11, 2025-07 identical, not the full test |
Coins tradable a day (mean; min-max), all: 2020 7 (5-10), 2021 46 (10-69), 2022 48 (33-61), 2023 42 (32-57),
2024 66 (49-100), 2025 63 (43-98). Outside the 9: 5, 39, 41, 35, 59, 54. Majors: 2.4, 6.7, 7, 7, 7, 7.
## Weak points
* Same calendar years as the rules were chosen in: fresh coins, not fresh time. It says nothing about decay.
* Costs outside the 9 are an assumed 5 + 5 bps a side, probably kind for small coins (2x cost column shown).
* The universe admits a coin after a surge in its dollar volume; "outside" is therefore mostly coins that are
  hot. That may explain weak trend results, but it was not tested.
* "all" is not majors plus outside: 1/N gives each major about 1/50.
* Single-coin risk: rank books put up to 26% (all) / 30% (outside) of the account short one coin at official
  size; a double in a day would cost that. Worst actual coin-day -8.2% (yfi, 2020-11-06, N small); cap10 -5.3%.
* Worst coin-day is approximated (standing target x hourly closes, no drift, no in-hour extreme).
* Momentum on 7/N sizing sends many small members; the 0.5% minimum barely changed it (+25.1 vs +25.6).
## Next tests worth making
* The outside books after T only (the single blind period).
* Momentum's full look-ahead and judge run overnight.
* Rank books with a measured cost per small coin instead of 5 bps.
## Tables (also scratch/wide_transfer/tables.md)
Capped reading (cap10), size 1 all / outside: xsection +26.2 (Sharpe 1.65) / +17.6 (1.17); carry +12.6 (1.42) / +8.6 (1.05). Official size: xsection +40.4 / +19.8, carry +20.2 / +17.6.
### Size 1: growth %/yr, in-bar drop, Calmar, Sharpe, halves (Sharpe), drag %/yr
| twin | universe | CAGR | drop | Calmar | Sharpe | Sharpe 1st/2nd | cost drag | funding drag | 2x cost | 6$ min CAGR/Sh |
|---|---|---|---|---|---|---|---|---|---|---|
| trend_slow | all | +17.5 | -16.7 | 1.10 | 1.14 | 1.38 / 0.83 | +0.4 | +2.3 | +17.2 | +16.2 / 1.03 |
| trend_slow | majors | +39.6 | -24.0 | 1.66 | 1.72 | 2.05 / 1.43 | +1.0 | +0.0 | +38.6 | +39.7 / 1.72 |
| trend_slow | outside | +8.3 | -19.1 | 0.46 | 0.62 | 0.68 / 0.56 | +0.3 | +2.9 | +8.0 | +7.3 / 0.55 |
| found_trend | all | +16.4 | -11.4 | 1.58 | 1.28 | 1.31 / 1.27 | +0.9 | +2.8 | +15.4 | +17.5 / 1.37 |
| found_trend | majors | +34.2 | -16.1 | 2.54 | 1.83 | 1.91 / 1.79 | +3.2 | +3.8 | +31.1 | +34.2 / 1.83 |
| found_trend | outside | +9.7 | -13.5 | 0.77 | 0.84 | 0.69 / 1.05 | +0.9 | +2.2 | +8.8 | +11.0 / 0.95 |
| macro_fed | all | +17.6 | -13.9 | 1.30 | 1.33 | 1.63 / 0.99 | +0.6 | +4.0 | +16.9 | +16.1 / 1.23 |
| macro_fed | majors | +33.3 | -18.3 | 2.05 | 1.85 | 2.07 / 1.74 | +1.2 | +4.9 | +32.2 | +33.1 / 1.84 |
| macro_fed | outside | +10.3 | -14.7 | 0.72 | 0.87 | 0.97 / 0.76 | +0.6 | +3.0 | +9.7 | +9.2 / 0.79 |
| xsection | all | +26.6 | -19.1 | 1.45 | 1.60 | 1.82 / 1.36 | +4.1 | -13.2 | +22.2 | +22.9 / 1.39 |
| xsection | majors | +38.7 | -15.1 | 2.67 | 1.89 | 1.85 / 2.08 | +5.2 | -5.0 | +33.6 | +38.3 / 1.88 |
| xsection | outside | +21.5 | -24.3 | 0.99 | 1.29 | 1.53 / 1.04 | +4.5 | -13.2 | +17.2 | +18.5 / 1.13 |
| carry_funding | all | +12.9 | -18.1 | 0.72 | 1.38 | 1.26 / 1.59 | +1.7 | -4.9 | +11.1 | +11.7 / 1.23 |
| carry_funding | majors | +27.0 | -17.5 | 1.72 | 1.61 | 1.31 / 1.86 | +3.2 | -4.1 | +23.9 | +27.2 / 1.61 |
| carry_funding | outside | +8.7 | -13.0 | 0.85 | 1.06 | 1.14 / 0.99 | +1.7 | -5.2 | +6.9 | +7.6 / 0.92 |
| volatility | all | +32.7 | -49.6 | 0.70 | 0.96 | 0.97 / 1.12 | +5.6 | -1.2 | +27.3 | +31.7 / 0.90 |
| volatility | majors | +33.0 | -43.2 | 0.83 | 1.19 | 1.13 / 1.85 | +2.8 | -0.6 | +30.3 | +33.0 / 1.19 |
| volatility | outside | +38.5 | -50.7 | 0.81 | 1.03 | 1.10 / 1.07 | +6.9 | -1.3 | +32.0 | +36.4 / 0.96 |
| intraday_clock | all | +22.4 | -34.9 | 0.65 | 1.26 | 1.97 / 0.46 | +5.6 | +2.4 | +17.1 | +22.2 / 1.22 |
| intraday_clock | majors | +27.3 | -18.3 | 1.50 | 1.72 | 2.19 / 1.13 | +4.4 | +2.4 | +23.1 | +27.3 / 1.72 |
| intraday_clock | outside | +21.3 | -36.9 | 0.58 | 1.14 | 1.77 / 0.40 | +5.8 | +2.3 | +15.7 | +20.9 / 1.10 |
| intraday_momo | all | +32.7 | -22.0 | 1.87 | 2.12 | 2.18 / 2.08 | +8.8 | +1.7 | +24.5 | +32.1 / 1.99 |
| intraday_momo | majors | +61.5 | -24.9 | 2.82 | 2.49 | 2.19 / 2.77 | +16.8 | +3.4 | +46.3 | +61.6 / 2.49 |
| intraday_momo | outside | +25.6 | -24.2 | 1.33 | 1.77 | 1.80 / 1.77 | +8.1 | +1.2 | +18.0 | +25.1 / 1.67 |
### Official size (25% worst drop) and single-coin risk at that size
| twin | universe | size | CAGR | Sharpe | since 2022 | worst coin-day | worst short coin-day | largest weight / short | by-coin P&L: worst coin |
|---|---|---|---|---|---|---|---|---|---|
| trend_slow | all | x1.39 | +22.0 | 1.03 | +4.3 | -1.5 btc 2020-11-26 | +0.0 btc | +27.6 / -0.0 | ldo -0.02x start |
| trend_slow | majors | x1.04 | +41.2 | 1.72 | +19.2 | -1.8 bnb 2022-11-09 | +0.0 btc | +14.8 / -0.0 | eth:spot +0.46x start |
| trend_slow | outside | x1.23 | +9.2 | 0.57 | +2.2 | -1.6 ltc 2020-11-26 | +0.0 0g | +23.8 / -0.0 | ldo -0.02x start |
| found_trend | all | x2.46 | +44.6 | 1.36 | +26.6 | -2.7 btc 2020-11-07 | -1.7 yfi | *private* | ordi -0.02x start |
| found_trend | majors | x1.54 | +55.4 | 1.83 | +41.9 | -2.5 bnb 2023-11-21 | -1.1 ada | *private* | eth +0.39x start |
| found_trend | outside | x2.36 | +24.8 | 0.93 | +19.5 | -2.8 yfi 2020-11-06 | -2.8 yfi | *private* | link -0.02x start |
| macro_fed | all | x1.83 | +32.0 | 1.29 | +13.6 | -1.8 btc 2020-11-07 | +0.0 btc | +36.5 / -0.0 | aave -0.02x start |
| macro_fed | majors | x1.38 | +47.5 | 1.85 | +30.3 | -2.0 sol 2021-05-19 | +0.0 btc | +23.0 / -0.0 | ada +0.33x start |
| macro_fed | outside | x1.68 | +16.4 | 0.84 | +8.8 | -1.8 ltc 2020-11-26 | +0.0 0g | +29.7 / -0.0 | aave -0.02x start |
| xsection | all | x1.33 | +34.9 | 1.55 | +14.0 | -8.2 yfi 2020-11-06 | -8.2 yfi | +43.0 / +26.0 | ltc -0.11x start |
| xsection | majors | x1.76 | +74.5 | 1.90 | +51.1 | -11.0 xrp 2021-01-30 | -11.0 xrp | +55.6 / +52.0 | xrp -0.01x start |
| xsection | outside | x1.07 | +23.8 | 1.33 | +6.5 | -5.0 sushi 2021-01-21 | -3.6 ltc | +35.1 / +29.5 | link -0.13x start |
| carry_funding | all | x1.39 | +17.2 | 1.32 | +12.3 | -6.4 yfi 2020-11-06 | -6.4 yfi | +51.3 / +22.1 | eth -0.08x start |
| carry_funding | majors | x1.46 | +40.8 | 1.61 | +42.7 | -11.4 xrp 2023-07-13 | -11.4 xrp | +67.2 / +67.2 | doge -0.24x start |
| carry_funding | outside | x1.99 | +17.8 | 1.08 | +5.8 | -3.8 sushi 2021-01-21 | -3.1 link | +29.0 / +22.4 | xlm -0.08x start |
| volatility | all | x0.53 | +17.9 | 1.07 | +10.3 | -2.1 xrp 2020-12-23 | +0.0 btc | +8.8 / -0.0 | coai -0.07x start |
| volatility | majors | x0.56 | +18.4 | 1.19 | +10.9 | -4.0 sol 2022-11-09 | +0.0 btc | +8.0 / -0.0 | btc:spot +0.15x start |
| volatility | outside | x0.51 | +19.3 | 1.08 | +9.6 | -2.1 luna 2022-05-12 | +0.0 0g | +16.9 / -0.0 | coai -0.10x start |
| intraday_clock | all | x0.78 | +17.0 | 1.28 | +11.3 | -1.0 yfi 2020-10-10 | +0.0 btc | +15.6 / -0.0 | moodeng -0.03x start |
| intraday_clock | majors | x1.41 | +39.7 | 1.72 | +31.4 | -5.2 bnb 2021-02-20 | +0.0 btc | +20.2 / -0.0 | btc +0.07x start |
| intraday_clock | outside | x0.71 | +14.6 | 1.14 | +9.8 | -1.4 yfi 2020-10-10 | +0.0 0g | +23.7 / -0.0 | crv -0.04x start |
| intraday_momo | all | x1.14 | +37.4 | 2.08 | +20.1 | -1.4 eth 2020-11-02 | +0.0 btc | +42.1 / -0.0 | chz -0.04x start |
| intraday_momo | majors | x1.00 | +61.6 | 2.49 | +43.3 | -5.6 bnb 2022-11-09 | +0.0 btc | +48.5 / -0.0 | btc +0.44x start |
| intraday_momo | outside | x1.03 | +26.5 | 1.77 | +15.2 | -1.7 link 2020-11-22 | +0.0 0g | +33.6 / -0.0 | chz -0.04x start |
### By calendar year at size 1, % (2020 = Oct-Dec)
| twin | universe | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| trend_slow | all | +23.7 | +57.6 | -5.4 | +20.6 | +8.8 | -3.7 |
| trend_slow | majors | +17.3 | +147.1 | -4.5 | +26.0 | +73.4 | -5.2 |
| trend_slow | outside | +6.7 | +30.2 | -6.5 | +17.7 | +5.1 | -5.4 |
| found_trend | all | +13.2 | +39.1 | -5.0 | +31.0 | +16.4 | -2.9 |
| found_trend | majors | +12.3 | +61.9 | +10.8 | +36.8 | +63.5 | +3.7 |
| found_trend | outside | -1.4 | +25.4 | -6.4 | +29.8 | +14.9 | -5.8 |
| macro_fed | all | +19.1 | +46.7 | -0.8 | +19.1 | +17.2 | -3.7 |
| macro_fed | majors | +17.2 | +75.5 | -3.2 | +27.5 | +62.0 | +9.6 |
| macro_fed | outside | +2.3 | +31.9 | -1.3 | +19.8 | +13.0 | -7.1 |
| xsection | all | +5.3 | +108.2 | -3.2 | +23.1 | +6.2 | +23.6 |
| xsection | majors | +0.0 | +110.1 | +18.5 | +44.2 | +44.2 | +7.0 |
| xsection | outside | +17.7 | +89.7 | -8.5 | +13.4 | +0.9 | +18.7 |
| carry_funding | all | -0.5 | +32.1 | -1.3 | +17.6 | +8.1 | +14.3 |
| carry_funding | majors | +0.0 | +31.0 | +18.5 | +41.4 | +45.4 | +9.7 |
| carry_funding | outside | +6.0 | +24.8 | -5.8 | +7.7 | +3.6 | +11.2 |
| volatility | all | +16.8 | +103.4 | -4.6 | +17.8 | +55.9 | +5.8 |
| volatility | majors | -0.1 | +122.5 | +9.1 | +6.4 | +36.9 | +26.0 |
| volatility | outside | +32.3 | +116.3 | -5.1 | +23.3 | +63.2 | +0.8 |
| intraday_clock | all | +8.9 | +47.4 | +27.6 | +41.9 | +32.5 | -25.1 |
| intraday_clock | majors | +4.1 | +55.0 | +32.2 | +28.3 | +36.6 | -5.4 |
| intraday_clock | outside | +9.3 | +42.5 | +25.5 | +46.4 | +32.3 | -27.4 |
| intraday_momo | all | +17.0 | +92.7 | -8.7 | +41.5 | +35.9 | +11.2 |
| intraday_momo | majors | +8.4 | +170.5 | -2.5 | +42.5 | +143.8 | +23.7 |
| intraday_momo | outside | +12.4 | +70.4 | -11.3 | +40.9 | +27.5 | +8.2 |
