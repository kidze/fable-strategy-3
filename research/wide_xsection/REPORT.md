# wide_xsection: market-neutral ranking books across the wide universe (research years only, to 2025-12-26)

## Verdict
Two entries pass the seven marks. The family's BLIND walk-forward is near zero (Sharpe 0.15), so under the lab's
plan rule the plan is about +1% a year, whatever the past says. On coins outside the lab's nine the books are
much weaker than on all coins. More coins did not help.

## What was done, in order
| step | variants | median Sharpe | best / walk-forward | verdict |
|---|---|---|---|---|
| 1. BLIND grid, fixed before any result (sweep `blind`) | 300 | 0.73 (82% grow) | WF Sharpe 0.15, +0.9%/yr | the figure that counts |
| 2. same grid on the 7 majors | 300 | 0.63 | WF 1.08 | diagnostic |
| 2. same grid on the 20 most traded (point in time) | 300 | 0.88 | WF 1.26 | diagnostic |
| 2. same grid on coins outside the lab's 9 | 300 | 0.36 | WF 0.28 | diagnostic, the honest one |
| 3. tranche length x no-trade band (after results) | 30 | 1.20 | WF 0.52 (not blind) | 3 to 7 days fine, 28 decays |

The blind grid: 18 published factor look-backs, every equal-weight pair and triple of the 7 factor composites and
all seven, daily or 7-day tranches, dollar or BTC-beta neutral. Rank weights / 30-day volatility, cap 5% a coin,
at least 5 coins a side. Walk-forward picks: 2022 carry1, 2023 carry+lowbeta+liq, 2024 and 2025 mom+carry+liq.
The picker chased 1-day carry after 2021, its outlier year, and carry then faded.

## Which factors survive (all coins, 7-day tranches, dollar neutral, fast daily account)
| factor | Sharpe | 1st / 2nd half | 2022..2025 | outside the 9 | majors | top 20 |
|---|---|---|---|---|---|---|
| funding carry | 1.39 | 2.12 / 0.66 | -9, +7, +17, +6 % | 0.56 | 0.96 | 1.70 |
| momentum 1-4 weeks | 0.75 | 0.63 / 0.87 | 0, +1, +1, +33 % | 0.17 | 1.14 | 0.88 |
| low beta | 0.61 | 1.00 / 0.29 | +27, -20, -9, +34 % | 0.03 | 1.12 | 0.91 |
| small traded dollars | 0.48 | 1.46 / -0.58 | +12, -4, +2, -12 % | 0.97 | 1.71 | 0.16 |
| low volatility | 0.37 | 0.29 / 0.44 | +39, -26, +15, +31 % | 0.05 | -0.49 | 0.48 |
| small recent jumps (MAX) | 0.07 | -0.28 / 0.37 | +9, -17, +11, +15 % | -0.13 | -1.19 | 0.12 |
| reversal 1-3 days | -0.85 | -1.17 / -0.50 | all four negative | -0.58 | -1.18 | -1.01 |

Momentum and carry earned most before 2022. Reversal never earned (daily: Sharpe -1.7 after costs).
BTC-beta neutral beats dollar neutral clearly for the books holding low beta / low vol (all seven: 1.31 vs 0.92
on the fast account), little for momentum + carry.

## Entries (lab account and judge)
`final` = all seven factors in equal shares, BTC-beta neutral. No factor was picked. (The beta-neutral form was
chosen after seeing both forms; the dollar form's second half was 0.44.)
`alt1` = momentum + funding carry, equal weights, dollar neutral. Picked after seeing the factor table.

| | final | alt1 |
|---|---|---|
| marks | abcdefg | abcdefg |
| size 1: CAGR / in-bar drop / Sharpe | +10.9 / -8.4 / 1.47 | +14.7 / -10.7 / 1.44 |
| double costs: CAGR / Calmar | +10.4 / 1.29 | +13.0 / 1.04 |
| one hour late: CAGR | +11.6 | +15.2 |
| official size, growth | x3.45, +40.2%/yr | x2.21, +33.2%/yr |
| since 2022 at that size | +33.2%/yr | +16.2%/yr |
| years at that size 2020(q4)..2025 | 11, 68, 6, 15, 83, 40 % | 5, 136, -2, 8, 18, 45 % |
| Calmar 1st / 2nd half | 1.71 / 1.30 | 2.44 / 0.97 |
| neighbours (Sharpe range) | 12/12 grow, 1.36-1.67 | 12/12 grow, 1.00-1.59 |

Three ways (size 1, Sharpe; halves; since 2022):
| universe | final | alt1 |
|---|---|---|
| all tradable | 1.47; 1.72 / 1.29; 1.15 | 1.44; 1.96 / 0.97; 0.79 |
| lab's 7 majors (cap 25%, 2 a side) | 1.38; 1.87 / 0.77; 1.02 | 1.48; 1.39 / 1.64; 1.49 |
| OUTSIDE the lab's 9 | 0.79; 0.71 / 0.87; 0.79 | 0.51; 0.57 / 0.44; 0.09 |
Outside the 9 by year: final +6, +3, +1, +13, +6 % (2021..2025); alt1 +23, -7, -3, +0, +13 %.

Tradable coins (median of the year): 2020 7, 2021 46, 2022 49, 2023 42, 2024 61, 2025 57; outside the 9:
5, 39, 42, 35, 54, 48. Nothing is held until 10 coins qualify.

Daily correlation: final with alt1 0.28; final with the majors xsection / carry finals 0.07 / 0.00; alt1 0.39 / 0.37.

The names were swapped after both had been judged once: momentum + carry was `final` first. All seven took the
place because it picks no factor and has the more even halves, a choice made with the results in view.

## Plan figures
Blind walk-forward Sharpe 0.15 -> about +0.6%/yr (final) and +0.9%/yr (alt1) at the official size. This is the
binding reading of PROTOCOL item 7. Shown beside it, NOT the rule: past Sharpe x 0.25 -> +6% / +6%; x 0.45 ->
+15% / +13%.

## A change made after a judge run (disclosed)
The first versions failed mark g: exit orders of coins leaving the tradable list reached 1.4% of a quiet hour.
Added an execution rule to both entries: position <= 5% x min(1, 30-day median daily dollars / D).
D = 200M left one order at 1.03%; D = 250M passes (largest 0.76%). No signal changed.
alt1 before the rule: +15.1% at size 1, Sharpe 1.38, +38.5%/yr at its official size, marks abcdef-.

## Shorts, squeezes, delistings (cap fixed in advance: 5% of the account at size 1)
| | final | alt1 |
|---|---|---|
| largest single coin at official size | 11.4% (short 11.2%) | 10.6% (short 9.8%) |
| loss if that short doubled in a day | about -11% | about -10% |
| worst coin-day against a short, at official size | -6.1% (aia 2025-11-06) | -6.1% (xrp 2021-01-30) |
| worst coin-day against a long | -3.6% | -3.4% |
| BTC hedge leg, largest at official size | 117% of the account | 10% |
Gross at official size peaks at 2.5 (final) and 1.75 (alt1).
Delistings (fast account, size 1, last 30 days of coins later delisted, sum over 5 years): momentum+carry longs
lost 4.8% of the account and shorts made nothing (-0.1%); all-seven about zero on both sides. Carry buys the
collapsing coin whose funding turned negative: delistings hurt here, they did not help.
Short legs: coins outside the 9 made +3.8 to +5% of the account a year, the lab-9 shorts lost a little.

## Weak points
1. The blind walk-forward is near zero. The entries' Sharpe of 1.45 rests on knowing the whole window.
2. Outside the lab's nine: 0.79 and 0.51. Much of the result comes from the old large coins.
3. final: about 29% of its total profit (0.205 of 0.717) is the BTC hedge leg, long BTC against high-beta coins,
   in years when altcoins lagged BTC. That is a regime, not a market-neutral edge.
4. alt1: 2021 carries it (+136% of the official-size years); 2022-23 flat.
5. All coins did worse than the 20 most traded: thin and young coins dilute. Not used in any entry except through
   the execution rule above, which tilts the same way (so it may flatter a little).
6. 3 orders went into hours with no trades (icp halt 2022-06, aia 2025-12); the judge does not count them.
   Delisting payout at last close is kinder than a real forced settlement can be.
7. At the official size 'final' trades about 77 orders a week over some 50 coins with a small-account minimum.

## What I would test next
The books unchanged on another venue's coins or on 2026 onward paper (only blind test); carry split into price
and funding parts on coins outside the nine; an ensemble-of-everything pick (no winner taken) registered in
advance as the walk-forward statistic in the next lab, instead of one winner a year.

## Files
`strategies/wide_xsection/{_lib.py, final.py, alt1.py}`, `scratch/wide_xsection/` (prep.py builds the daily
arrays, then sweep_blind.py, sweep_breadth.py, sweep_turnover.py, report3.py), `research/wide_xsection/sweeps/`.
The fast daily account agreed with the lab's account within 0.04 Sharpe on the one variant compared.
