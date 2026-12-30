# ml_combo: a learned combination, strictly walk-forward (research years only)

## Verdict: nothing to stake money on
Learning added nothing beyond an equal-weight mean of the same features. No entry passes all seven marks (all three
fail d: the first half is about flat). The blind walk-forwards are thin (all coins 0.60, majors-only view 0.50,
coins outside the 9 -0.34, universe B 0.21 Sharpe). Under the strict plan rule (lowest blind figure) the plan is ZERO.

## What was fixed first
`PREDECLARED.md`: features, signs of the no-learning twin, cap 5% of the account a coin (size 1), the blind grid, and
the primary entry, all written before any result. One thing was not named in advance: which universe-B entry to hand
in. alt2 mirrors the primary (ridge + forest, h=7, long and short); long-flat looked slightly better and was not taken.

## Ideas in the order tried
| idea | variants | average (Sharpe 2022-25) | best / walk-forward | verdict |
|---|---|---|---|---|
| 1 blind grid, wide universe, learned | 360 | median 0.50, 86% grow | WF +9.6%/yr, DD -23%, Sharpe 0.60 | weak |
| 1b same, majors-only view | 360 | median -0.40, 27% grow | WF Sharpe 0.50 | no |
| 1c same, outside the lab's 9 | 360 | median 0.20, 64% grow | WF -5.6%/yr, Sharpe -0.34 | no |
| 2 no-learning twin | 6 | 0.71 to 0.84 | - | beats learning |
| 2b gradient boosting, lasso (comparison only) | 3 | 0.62 to 0.76 | - | no rescue |
| 3 blind grid, seven majors, rich features | 90 | median 0.89 | WF +0.8%/yr, DD -67%, Sharpe 0.21 | not pickable |

Grid 1 averages (Sharpe): forest .60 / ridge .36; horizon 1d .30, 7d .50, 28d .56; rank label .63 / vol-scaled .28;
expanding .54 / 730 days .37; tranches 1d .35, 5d .44, 14d .58.
Grid 3 averages: ridge 1.0 to 1.1, forest .42 to .61; horizons all about .84.

## Learning against no learning (same coins, same book, size 1, fast account)
| 2022-2025 | all coins | 7 majors | outside the 9 |
|---|---|---|---|
| ridge + forest (primary) Sharpe | 0.61 | -0.58 | 0.34 |
| ridge alone / forest alone | 0.60 / 0.63 | -0.70 / -0.39 | 0.32 / 0.38 |
| no learning | 0.80 | 0.69 | 0.48 |
Regressing the learned book on the twin: correlation 0.65, beta 0.82, left over +2.3% a year (t = 0.24).

Bars from 2022 on, lab account, size 1 (growth / in-bar drop / Sharpe): wide_trend_plain +12.3% / -26% / 0.62;
trend_plain +8.1% / -54% / 0.40; final +12.8% / -41% / 0.61; alt1 +16.6% / -22% / 0.90. Other families, same window:
wide_trend/final 0.68, wide_xsection/final 1.11 (the same no-learning idea done better). Daily correlation with
wide_xsection/final: final 0.55, alt1 0.37.

## Feature importance across the quarterly refits (2022 on)
Stable from one refit to the next (rank correlation 0.92) but drifting over four years (first against last: ridge
0.59, forest 0.78). Ridge leans on: age (+), 30-day volatility (-), rising dollar volume (-), BTC-state x 30-day
trend (+), beta (-); each kept its sign in every refit. Forest: volatility, age, 30-day largest day. Group shares
(ridge): liquidity .27, market .27, trend .16, risk .15, funding .09, highs .04, reversal .02. CSVs beside this file.

## Each feature group removed (Sharpe 2022-25)
Universe A, ridge + forest (full: all 0.61, outside 0.34); last column is the twin (full 0.80).
| removed | learned all | learned outside | twin all |
|---|---|---|---|
| reversal | 0.61 | 0.33 | 0.87 |
| trend | 0.69 | 0.43 | 0.47 |
| risk | 0.74 | 0.45 | 0.80 |
| highs | 0.66 | 0.39 | 0.78 |
| liquidity | 0.47 | 0.20 | 0.68 |
| funding | 0.64 | 0.41 | 0.93 |
| market | 0.55 | 0.28 | 0.87 |

Universe B (full: long-short 0.86, long-flat 0.93; twin 0.24 / 0.69), learned long-short / long-flat without:
price .67/.85, funding .88/.90, positioning .82/.86, on-chain .51/.75, macro .74/.75, market 1.06/1.08.
No group is decisive; on-chain and macro matter most, and they are one slow cycle seen once.

## Entries (judge lab.marks; look-ahead passed; ledger lines written from the judge's own look-ahead result)
| | final | alt1 | alt2 |
|---|---|---|---|
| idea | ridge + forest, wide, neutral | no learning, wide, neutral | ridge + forest, 7 majors, timing |
| marks | abc-efg | abc-ef- | abc-efg |
| base growth / drop (in-bar) | +12.8% / -40.4% (-40.6%) | +16.6% / -21.5% (-21.9%) | +28.9% / -35.0% (-35.4%) |
| base Calmar / Sharpe | 0.32 / 0.61 | 0.77 / 0.90 | 0.83 / 0.86 |
| double cost: growth / Calmar | +10.0% / 0.23 | +13.0% / 0.60 | +26.4% / 0.74 |
| one hour late: growth | +13.5% | +16.9% | +28.1% |
| halves, Calmar | -0.00 / 1.27 | 0.14 / 1.52 | 0.10 / 1.93 |
| 2022, 2023, 2024, 2025 | +35 -25 +10 +47 | +6 -1 +17 +50 | +2 +2 +119 +19 |
| official size, growth | x0.64, +9.9% | x1.18, +20.2% | x0.68, +20.6% |
| orders a week / turnover a year | 64 / 23x | 90 / 34x | 34 / 30x |
| neighbours growing / middle Calmar | 100% / 0.33 | 100% / 0.78 | 100% / 0.83 |
| plan Sharpe: min(all-coin WF .60, past x .25) | 0.17 | 0.23 | 0.21 (B WF) |
| plan under the lowest blind WF (-0.34) | 0 | 0 | 0 |

alt1 misses g by one order (1.09% of an hour's dollars since 2022). Not re-tuned. alt2: 2024 made almost all of it.
On a $2,000 account with Binance's minimums only, final makes nothing (alt1 +10.3%, alt2 +22.7%).

## Three views at the official size (lab account, from 2022)
| | growth | Sharpe | in-bar drop | 2022 | 2023 | 2024 | 2025 | worst coin day | largest position |
|---|---|---|---|---|---|---|---|---|---|
| final all | +9.8% | 0.68 | -25% | +20 | -14 | +8 | +31 | -3.4% | 3.2% |
| final majors | -9.2% | -0.55 | -45% | -6 | -16 | -20 | +8 | -8.8% | 16% |
| final outside 9 | +4.3% | 0.36 | -33% | +19 | -18 | 0 | +22 | -4.2% | 3.2% |
| alt1 all | +20.1% | 0.91 | -25% | +10 | 0 | +22 | +56 | -2.2% | 5.9% |
| alt1 majors | +14.2% | 0.69 | -24% | +11 | +5 | +22 | +19 | -6.4% | 30% |
| alt1 outside 9 | +11.3% | 0.59 | -28% | +1 | -4 | +8 | +47 | -2.6% | 5.9% |
| alt2 (majors) | +20.6% | 0.87 | -25% | +4 | +3 | +73 | +14 | -2.0% | 14% |
(The majors view uses a cap five times the wide one: with seven coins the book is concentrated.)
Coins tradable (min / median / max): 2020q4 5/7/10, 2021 10/46/69, 2022 33/49/61, 2023 32/42/57, 2024 49/61/100,
2025 43/57/98.

## Why learning probably failed here
About 4 years of out-of-sample days and 40 to 60 coins that move together: few independent bets. Training starts in
2020-21, one alt-coin boom; the models learn "young, volatile, busy coins" and those relations turn over (2023 -25%).
The published signs carry information from longer histories that a model fitted on two to five years cannot recover.

## Weak points
- The twin's signs and the feature list were chosen by an agent that knows the research years: factor 0.25.
- Universe B: positioning starts 2020-09 (BTC) and 2021-12 for some coins; the known-bad positioning windows are
  blanked by the pack's `suspect` flag, which is knowledge from later. Fear & Greed and BTC MVRV are one series for
  all coins. The first walk-forward year trains on about one year.
- Fast account against the lab's account: daily correlation 0.993 to 0.9999; Sharpe 0.61/0.61, 0.86/0.86, and 0.80
  against 0.90 for alt1 (the lab skips small orders, so the sweep figures are the stricter ones).
- Few seeds (one forest seed); no test of another refit schedule.

## What I would test next
Nothing with more model variety on these data. If anything: the no-learning mean inside wide_xsection's book (that
family already does it better), and learning only the WEIGHTS of a handful of published factor books, shrunk hard
towards equal weight, on new coins after 2026-12-26.

Files: strategies\ml_combo\{_lib,final,alt1,alt2}.py; scratch\ml_combo\s1..s6; research\ml_combo\*.json, sweeps\.
