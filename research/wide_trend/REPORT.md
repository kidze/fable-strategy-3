# wide_trend: time-series trend across the wide point-in-time universe (research years only)

Window 2020-10-01 to 2025-12-26. Perpetuals, `tradable(ctx.widen())` decides each day's coins, halted coins are left
alone, costs v2 (10 bps a side outside the measured table), real funding. Caps fixed before any result: 10% of the
account per coin (30% for BTC and ETH in the "core" share), coin risk 0.5, at size 1.

## Verdict
Trend does work on coins no rule was built on, but it is MUCH weaker there than on the majors: median Sharpe of the
384 blind variants was 1.03 on the 7 majors, 0.84 on all coins, 0.43 on the coins outside the lab's 9, and the
walk-forward on those outside coins alone was about zero (Sharpe 0.14). The entry I stake the family on is the
published rule applied plainly (1/3/12-month momentum, long and short). It does NOT beat the majors trend books in
the past; what it adds is breadth and a low correlation with them (0.43 to 0.49).

Tradable coins (min / median / max): 2020q4 5/7/10, 2021 10/46/69, 2022 33/49/61, 2023 32/42/57, 2024 49/61/100,
2025 43/57/98.

## Sweeps
Fast daily account against the lab's account on one plain wide book: growth 20.2% vs 19.8% a year, Sharpe 0.880 vs
0.866, daily correlation 0.9998, close-marked drop 23.1% vs 24.7% (the fast one is 1.6 points kinder).

| sweep (in order) | variants | median Calmar | share growing | walk-forward 2022-25: growth / Calmar / Sharpe |
|---|---|---|---|---|
| 1 BLIND grid, all coins | 384 | 0.60 | 100% | +12.3% / 0.49 / 0.62 |
| 1b same grid, 7 majors | 384 | 0.78 | 100% | +14.1% / 0.96 / 1.17 |
| 1c same grid, outside the 9 | 384 | 0.23 | 85% | +0.7% / 0.02 / 0.14 |
| 2 questions (NOT BLIND) | 100 | 0.92 | 93% | does not count |

Grid of sweep 1 (written before any result): signal {sign of return, close vs mean, Donchian, return/volatility} x
speeds {7/14/28d, 30d, 90d, 365d, 30/90/365d, nine lookbacks 5-360d} x long-flat / long-short x equal share /
BTC+ETH half x no gate / BTC 200d gate x book-volatility target off / on. Script: scratch/wide_trend/s1_blind.py.

Sweep 1 averages (Sharpe, all / majors / outside 9): sign of return .89/1.10/.45, Donchian .80/1.02/.41, return/vol
.85/1.18/.39, mean .75/.92/.39; speeds 30d .99/1.26/.62, weekly .94/1.26/.55, 12-month .58/.77/.00; long-flat
.94/1.28/.46 against long-short .71/.83/.36; BTC gate .78 against .87 without (all coins).
Walk-forward picks (all coins): weekly sign, long-flat, BTC+ETH core, book-vol on, in 2022, 2024, 2025 (2023 the
same with the BTC gate). Its stitched Sharpe 0.62 is half its full-window 1.36: 2021 made the rest.

## The entries (judge: lab.marks; all three pass marks abcdefg; look-ahead passed, in the ledger)

| | final | alt1 | alt2 |
|---|---|---|---|
| idea | published 1/3/12-month momentum, long AND short, equal risk, 40% book vol | the walk-forward pick: weekly momentum, long-flat, BTC+ETH half the risk | published Donchian ensemble (Zarattini et al. 2025), long-flat, 20% band |
| base: growth / drop (in-bar) | +26.6% / -28.8% (-29.8%) | +37.6% / -25.0% (-25.4%) | +13.0% / -22.0% (-22.1%) |
| base: Calmar / Sharpe | 0.92 / 0.88 | 1.50 / 1.36 | 0.59 / 0.91 |
| double cost: growth / Calmar | +21.9% / 0.71 | +34.2% / 1.29 | +12.7% / 0.57 |
| one hour late: growth | +25.3% | +37.8% | +13.1% |
| halves, Calmar | 0.89 / 1.10 | 2.05 / 1.01 | 0.80 / 0.65 |
| official size: scale, growth | x0.81, +21.7% | x0.97, +36.6% | x1.37, +17.5% |
| since 2022 at that size | +15.0% | +15.5% | +5.6% |
| orders a week / turnover a year (size 1) | 54 / 40x | 31 / 34x | 7 / 2.5x |
| neighbours growing / middle Calmar | 100% / 0.86 | 100% / 1.33 | 100% / 0.71 |
| $2,000 account: any venue / Binance only | +21.7% / +9.6% | +36.6% / +25.1% | +17.5% / +11.6% |
| plan Sharpe = min(0.62, past x factor) | 0.39 (x0.45) | 0.34 (x0.25) | 0.41 (x0.45) |
| plan growth a year at official size | about +7% | about +6% | about +6% |

If the outside-the-9 walk-forward (0.14) is taken as the family's lowest blind figure, every plan here is under +1%.

Why alt1 is not final although it was picked blind: 65% of its net profit is BTC and ETH and it correlates 0.72 to
0.74 with the majors books, so it is closer to a BTC/ETH weekly book than to a wide one. final earns 62% of its
profit outside the 9, grew in every calendar year, and rests on a rule fixed by other people. (The files were judged
once under swapped names before this choice; the ledger's sha tells which rule a line belongs to.)

## Three views at the official size (fast account; the files unchanged, universe masked)

| entry / coins | growth | Sharpe | drop | 2020q4 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| final all | +22.1% | .89 | -21% | +6 | +51 | +19 | +17 | +19 | +8 |
| final majors | +19.9% | .85 | -30% | +11 | +83 | +18 | -8 | +27 | -8 |
| final outside 9 | +16.1% | .70 | -23% | -4 | +35 | +18 | +19 | +11 | +8 |
| alt1 all | +36.6% | 1.38 | -23% | +46 | +98 | -15 | +52 | +37 | +1 |
| alt1 majors | +50.9% | 1.70 | -25% | +44 | +137 | -13 | +63 | +62 | +11 |
| alt1 outside 9 | +17.7% | .80 | -31% | +4 | +64 | -19 | +47 | +30 | -12 |
| alt2 all | +17.4% | .90 | -24% | +22 | +53 | -12 | +38 | +9 | -7 |
| alt2 majors | +40.8% | 1.36 | -29% | +24 | +110 | -13 | +49 | +82 | -3 |
| alt2 outside 9 | +8.3% | .52 | -21% | +5 | +33 | -12 | +35 | +0 | -9 |

Bars at the same 25% drop: trend_slow +41% (since 2022 +19%), found_trend +55% (+42%), macro_fed +48% (+30%), the
untuned wide baseline +19% (+12%). Daily correlation of final: 0.43 / 0.49 / 0.47 with these three, 0.80 with the
baseline (final is close kin of the baseline, with slower speeds and a book-volatility target).

## The six questions (size 1 unless said; sweep 2 is not blind)
1. Outside the majors: yes but weaker. Trend long-flat on outside coins had Sharpe 0.50 to 0.80, against 0.22 for
   holding them with volatility sizing and 0.19 for holding them in equal dollars.
2. Shorts: the short leg alone had Sharpe 0.23 (all), -0.23 (majors), 0.31 (outside) for the 1/3/12 rule, about 0
   for weekly, below 0 for Donchian. Funding on the short leg was about zero (within 1.2% a year). Long-short
   against long-flat for final's rule: all 0.88 vs 0.80, outside 0.68 vs 0.50, majors 0.85 vs 1.23. So shorts are a
   hedge that helps on the alts, not an earner. Squeeze: final's worst single-coin day at the judged size -4.3% of
   the account (all), -8.4% (majors only); largest position 8.1%, so a doubling against it costs 8%. alt1 has no
   shorts; its largest position is 29% (BTC), a small coin at most 9.7%.
3. Share: BTC+ETH core raised Sharpe (final's rule 0.88 to 1.14, weekly 1.09 to 1.37) because the others are
   weaker: that is hindsight about which coins trend. A floor on the divisor (1/max(n, 20 or 40)) only lowered
   it. Cap 5% / 10% / 20% changed little (0.86 / 0.88 / 0.93).
4. State gate: BTC 200d mean HURT the 1/3/12 rule (0.88 to 0.46), BTC 100d mixed. The Fed-and-liquidity score of
   macro_fed, used as is, helped all three rules on all views (outside 9: weekly 0.78 to 1.05, Donchian 0.69 to
   1.01, 1/3/12 0.68 to 0.75). Not put into an entry: that score was chosen with this window in view.
5. Costs: final's rule pays 4.2% a year in costs and 4.7% in funding at size 1 (turnover 40x). Relative bands
   barely move turnover because the account's 0.5% minimum order already is a band. Rebalancing every 3 days read
   1.18 against 0.88 daily and every 7 days 0.96: that spread is rebalance-day luck, not adopted.
6. Just being long (size 1): all coins in equal dollars Sharpe 0.30 and it LOST money; volatility-sized 0.44;
   outside coins only 0.19 and 0.22; BTC held 0.76 (+49.6% a year, drop -77%). Trend on the same coins is far
   better, so the books are not just alt beta. (Their growth at a 25% drop is not quoted: at that tiny size the
   0.5% minimum order distorts a many-coin hold.)

## Why it might keep working
Trend is paid by slow reaction to news and by forced flows (liquidations, leverage chasing) in a retail-heavy market;
it carries the risk of sharp reversals and long flat stretches, which keeps capital from removing it. Breadth helps
only modestly here because alts move together.

## Weak points
- The plan is small (about +7% a year at a 25% drop) and can be near zero on the strictest reading.
- On outside coins the blind walk-forward failed; picking the speed there did not carry over (12-month: nothing).
- 2021 is a large share of every result; alt1 and alt2 lost money on outside coins in 2022 and 2025.
- Universe starts with 5 to 10 coins in late 2020; the exchange's own listing choices are inside the universe.
- final needs many small positions: on Binance minimums a $2,000 account kept less than half of the growth.
- Sweeps were scored on daily closes; only the three entries saw the 5-minute account.

## Next tests
1. Forward-only test of the Fed-score gate on final (pre-register now; it is the one idea that helped everywhere).
2. Average final over rebalance days (three staggered thirds) to remove day luck; fix before looking.
3. The same plain rule on coins of another venue or on pre-2020 spot coins, delisted included.
4. A fixed 50/50 of final and alt1 in one account (correlation 0.34), declared before the sealed year is opened.
