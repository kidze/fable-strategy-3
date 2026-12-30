# intraday_clock: clock and calendar effects, seven majors, perps, 5-minute data

Research scope only (to 2025-12-26). Discovery = 2020-10..2022-12, confirmation = 2023-01..2025-12-25.
Costs v2 (mean round trip 13.9 bps) plus real funding. Scripts s1..s11 and common.py are in this folder;
tables are in scratch/intraday_clock/, sweeps in research/intraday_clock/sweeps/ and the ledger.

## Verdict
One thing survives costs: momentum carried into the weekend (buy on Friday what has been rising, sell on
Sunday). Hour-of-day, session, funding-settlement, daily-close and turn-of-month effects are either smaller
than the round trip or did not repeat after 2022.

## Ideas in the order tried
| # | idea | variants | what happened | verdict |
|---|------|----------|----------------|---------|
| 1 | why trend book better at 01:05 than 00:05 | 69 fill times, 12 day closes | see below | explained |
| 2 | event scan: hour, session, window, weekday, weekend, month, each also by previous move | 1162 | 129 with t>=2 in discovery, 92 also above cost; 70 kept sign, 29 above cost after 2022; median of the 92: 27 -> 6 bps | mostly mined noise |
| 3 | weekend rule, full account | 340 | 96% grow; median CAGR +26%, DD -30%, Calmar 0.87; 2023-25 median CAGR +12%, Calmar 0.46 | holds |
| 4 | same rule started on each weekday (placebo) | 168 | Friday median Calmar 1.48, others -0.01..0.54 | Friday stands out |
| 5 | extras: MA filter, vol sizing, minimum move | 7 | none better on both periods | not added |
| 6 | long daily history, 2012/2018 to 2025 | 42 | weak support, see weak points | caution |
| 7 | returns around settlements by funding size | 42 | pre-settlement drift died (+14 -> +0.5 bps) | killed |
| 8 | buy after expensive settlement, full account | 16 | best Calmar 0.28, most negative | killed |

## The 00:05 against 01:05 observation
- 00:05 is the WORST of the 69 fill times tried: CAGR 26.3% against a median of 30.5% (max 37.0%), so any
  other time looks better beside it. 00:15 already gives 29.1%.
- Price runs against the book's order right after the 00:00 close and comes back within 10-30 min:
  waiting to 00:15 saved +9.7 bps per unit traded in 2020-22 (t 3.3), only +1.0 in 2023-25 (t 0.9).
- It is specific to 00:00: the same book with days closing at other even hours saves 0.2 bps on average.
- The full 00:05 -> 01:05 difference is +1.6% of equity a year, t about 1; without the 20 best days it is
  negative. So: a small real part (crowd at the daily close, fading) and the rest noise.
- Advice: send daily-close orders 10-30 min after the close (free). Not a trade: 10 bps < 13.9 cost.
- Much larger, for the trend family: CAGR runs from 23% to 41% with the hour the day closes. Split the
  book over several close hours; never pick the best one.

## Effects, average move per occurrence in bps, traded direction (before -> after cost and funding)
| effect | 2020-22 | 2023-25 | verdict |
|---|---|---|---|
| long 21:00+2h (published US-evening effect) | +6.7 -> -7.1 | +9.6 -> -4.3 | below cost |
| long 22:00+1h | +1.4 -> -12.4 | +6.5 -> -7.3 | below cost |
| long 04:00+4h (Asia) | +22.3 -> +7.1 | +2.7 -> -11.8 | died |
| long 00:00+8h / 08:00+8h / 16:00+8h | +15 / +10 / +11 | +9 / -3 / +13 | about cost |
| 23:00+1h in the direction of the past day | +15.6 -> +0.8 | +0.8 -> -13.2 | died |
| 13:00+8h against the past day (US reversal) | +29.5 -> +16.8 | -3.7 -> -17.3 | died |
| 13:00+2h against the past day | +20.8 -> +7.0 | +10.0 -> -3.9 | real, too small |
| session in the direction of the previous 8 h session | +3 to +10, all below cost | -10 to +7, all below cost | nothing |
| long 1 h before / after settlement, all | +4.1 / +1.0 | -0.8 / +0.4 | nothing |
| long Mon / Wed / Thu 24 h | +16 / +37 / +78 | +11 / +56 / -15 | unstable |
| long last day of month 24 h | +158 -> +142 | -48 -> -64 | died (27 events) |
| long first 3 days of month | +288 -> +258 | +41 -> +22 | faded, t 0.4 |
| Monday after a weekend move (continuation, 24 h) | +22 (t 0.4) | +10 (t 0.3) | nothing |
| long Sat 00:00+24h | +76 -> +57 | +30 -> +15 | weak |
| long Fri 21:00+48h | +121 -> +97 | +61 -> +43 | holds |
| same, only after an up day | +222 -> +191 | +109 -> +90 | holds |
| same, only after a down day | +23 -> +7 | +4 -> -12 | nothing |

## The entries (scale 1.0, window 2020-10..2025-12-26; CAGR / worst drop / Calmar / Sharpe)
primary.py: coin's own up-share over 24/72/168 h, half bought Fri 16:00 and half 21:00, half sold Sun 12:00
and 21:00. alt1.py: the discovery study's exact rule, basket up over 24 h -> all seven Fri 21:00, sell Sun 21:00.
| | primary | alt1 |
|---|---|---|
| base | 37.3 / -18.2 / 2.05 / 1.87 | 36.9 / -22.8 / 1.62 / 1.51 |
| double cost | 32.5 / -20.1 / 1.62 / 1.67 | 31.8 / -22.8 / 1.40 / 1.34 |
| one hour late | 35.0 / -20.4 / 1.71 / 1.82 | 34.9 / -22.7 / 1.53 / 1.44 |
| 15 min late | 36.5 / -17.4 / 2.09 / 1.86 | 36.5 / -22.8 / 1.60 / 1.49 |
| 2020-10..2022 | 66.9 / -12.9 / 5.17 / 2.40 | 55.8 / -22.8 / 2.45 / 1.89 |
| 2023..2025 | 18.5 / -18.2 / 1.02 / 1.34 | 24.1 / -15.9 / 1.52 / 1.18 |
| halves by time (Calmar) | 5.03 / 0.78 | 2.41 / 1.32 |
| years 20..25 | 23 96 32 28 37 -5 | 24 72 27 26 33 15 |
| without best coin | 26.6, Calmar 1.41 (SOL) | 25.3, Calmar 1.33 (DOGE) |
| without best year | 20.8, Calmar 1.36 | 23.4, Calmar 1.61 |
| orders a week / time in market | 21 / 30% | 7 / 15% |
| daily corr. with plain trend book | 0.20 | 0.04 |
| size for 25% in-bar drop | 1.42x: CAGR 55 | 0.97x: CAGR 36 |
Correlation of the two is 0.77: one idea, not two. Both pass the look-ahead test.
Protocol marks b-f pass (54 neighbouring settings all grow, median Calmar 1.63). g: a $7-14k order was above
1% of the hour's volume in under 2% of cases since 2021, none in 2025. On a $2,000 account primary's smallest
slice is about $47, under Binance's BTC minimum; a 5%-of-account minimum order still gave 34.2% / -14.8%.
By the protocol's weaker-half Calmar, alt1 ranks above primary.

## Sweep and walk-forward (the number to plan with)
- weekend_rule (340): average of all variants 2022-25: CAGR 14.7%, DD -13%, Sharpe 1.31. Walk-forward pick:
  18.3% / -13.5% / Calmar 1.36 / Sharpe 1.18 (by Calmar: 18.0 / -11.5 / 1.57 / 1.25), 2025 = -4%.
- Long-only median Calmar 1.23 against 0.53 long-short: shorting the down weekends adds nothing.
- Past: 37% a year at 1.0x (55% at official size). Plan: the protocol's lower figure is the Sharpe haircut
  for a rule invented here, 1.87 x 0.25 = 0.47, about +9% a year at official size (alt1 about +6%). With the
  0.45 factor for momentum it would be about +20%. Walk-forward says 18% at 1.0x. I would plan with +9%.

## Why it could keep working
Weekend books are thinner, institutions and ETF flow are away, and the buyers left are leveraged retail who
chase what is already rising. Whoever sells to them or fades them carries the risk of a Sunday gap with
little depth, and wants to be paid. The position is flat five days a week, so it pays little funding.
It would break if weekend volume became like weekday volume, or if a weekend-long crowd got large enough
to show up as expensive Friday funding and Sunday-night selling.

## Weak points
- Found by scanning 1162 windows; the weekend cluster is what was left. Confirmation is one period, not blind.
- Fading: Sharpe 2.40 -> 1.34, and primary lost 5% in 2025.
- On the daily grid before the discovery window (2018-2020Q3, majors) the exact Friday-close-to-Monday trade
  had Sharpe 0.34 (BTC 2012-2020: 0.25). Thursday-close-to-Saturday was stronger (1.85). Friday and Saturday
  each carried momentum in all three eras, but the sharp Friday-evening version is a post-2020 finding.
- Altcoin effect: BTC and ETH alone give only 7-12% a year. SOL, DOGE and XRP make most of the money.
- In 2023-25 a Thursday start was as good as Friday (placebo Sharpe 1.39 against 1.19).
- A handful of weekends matters: without the 10 best, primary's total falls from +425% to +101%.
- The worst drop is small partly because the book is mostly flat; one weekend crash after an up week at
  1.42x is the tail that history (262 traded weekends, worst -6% at 1.0x) may understate.

## What I would test next
1. The same two rules on spot history of the next dozen large coins by point-in-time size (more events).
2. The weekend rule as a size overlay on the trend book (add Fri, remove Sun) in one account, so orders net.
3. Weekend volume share and Friday funding as a decay monitor, with a stop rule fixed in advance.
4. Day-close tranching for every daily book (trend family).

## Lab notes
- lab.run scores base, double cost and one hour late, but not the 15-minute-late figure that mark 7c needs.
- The engine has no per-coin exchange minimum (only 0.5% of the account).
- config.py changed during the run (costs v2); all my scripts and entries were re-run afterwards.

## Round 2: final entry (strategies/intraday_clock/final.py)
primary.py plus the lab-wide liquidity rule, settings exposed for the judge, nothing else (no setting changed).
Look-ahead test passes. **Verdict: FAILS mark g (order size); a to f pass.** Not tuned to pass.

At 1.0x, 2020-10..2025-12-26 (growth a year / worst in-bar drop / Calmar / Sharpe):
| book | whole window | from 2022 | 2020 (Q4) | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|
| audited primary | 37.3 / -18.3 / 2.05 / 1.87 | 21.8 / -18.3 / 1.20 / 1.56 | +23 | +95 | +32 | +28 | +37 | -5 |
| + settings exposed, fixed order (gate off) | identical targets | identical | | | | | | |
| + liquidity rule = final | 23.2 / -18.3 / 1.28 / 1.55 | 18.7 / -18.3 / 1.03 / 1.45 | +4 | +45 | +32 | +16 | +37 | -5 |
| final, btc eth xrp ada bnb only | 13.7 / -14.3 / 0.96 / 1.31 | 8.4 / -14.3 / 0.59 / 1.04 | +4 | +37 | +15 | +7 | +20 | -7 |

- The liquidity rule is the only change with any effect: -14 points of growth, same worst drop (it is in a later,
  fully liquid period). Most is 2020-21, when SOL, DOGE, BNB and ADA were still small.
- From 2022 the gap is 3.1 points and it is all SOL: off 2022-12-11..2023-01-20, 2023-06-04..07-20 and
  2023-09-18..10-29 (18 Fridays, 16 of which primary bought). This lab reads SOL's SPOT dollars before 2026-05,
  so real perpetual volume would probably have kept it in.
- Survivorship: without SOL and DOGE (share not re-spread) growth falls to 13.7%, and to 8.4% from 2022.
- First day held in the scored window: 2020-10-09 16:10 UTC (primary 10-02). First target on all data 2019-10-11.
- Quirk: the rule is applied at each decision time, so a coin that becomes liquid over a weekend can get a Sunday
  12:00 target it never bought on Friday. Once (SOL 2023-01-22, 6% of the account, 9 hours; -0.05 points a year).

Judge: double cost 19.2% (Calmar 0.96); 15 min late keeps 99% of growth, 1 h late 96%; halves Calmar 2.70 / 0.68;
without the best year 18.6%; all 14 neighbouring settings grow, middle Calmar 1.29; $2,000 account unaffected.
Mark g: 99.96% of 5,460 orders are under 1% of the hour, but two SOL orders since 2022 are above it (1.09% on
2022-11-25 21:05, 1.01% on 2023-09-17 12:05; about $6.7k and $3.5k against spot volume).

Official size 1.41x (25% in-bar drop): past **+33.5% a year** (primary at the same size 54.8%), from 2022 +26.8%
(31.4%), from 2023 +20.5%. **Plan about +6% a year** (Sharpe 1.55 x 0.25, invented rule), down from +9%.
The family walk-forward (18% at 1.0x) was made without the liquidity rule; it is the higher figure anyway.
