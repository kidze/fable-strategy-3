# volatility family: volatility state as a dial (research years only, 2020-10-01 to H, costs v2)

## Short answer
- Volatility as a SIZE dial adds little: on BTC held and on the plain trend book it moves Calmar by about +0.1.
- Buying a capitulation (a day of forced selling) and holding one day is the one real find. It also sits
  well beside the trend book (daily correlation -0.15).
- Compression breakouts: the compression filter adds nothing. Selling strength in falling regimes: nothing.

## Ideas in the order tried
| idea | variants | average | best | verdict |
|---|---|---|---|---|
| BTC held x 1/vol (13 estimators, DVOL) | 15 | Calmar 0.42 | cc10 0.60 (constant 0.40) | small, slow windows help a little |
| 7 majors held x 1/vol | 15 | Calmar 0.70 | cc60 0.84 (constant 0.92) | no: high vol was also the up moves |
| trend book: per-coin vol estimator | 14 | 0.50 | range-based 20d 0.64, cc180 0.62 (base 0.49) | slow or range-based slightly better |
| trend book x market-vol state | 25 | 0.49 | 0.60 | cutting when QUIET helps; cutting on vol JUMPS hurts (0.36) |
| trend book x per-coin compression / jump | 11 | 0.41 | bb10 cut tight 0.60 | same direction |
| trend book x DVOL state (from 2021-05) | 12 | 0.10 | 0.23 (base 0.12) | nothing usable |
| DVOL dials on BTC+ETH held | 25 | 0.06 | DVOL above 7 days ago 0.64 | weak; one direction only |
| "DVOL rising" neighbourhood | 32 | 0.29 | 0.64 (mean of rising 0.43, price control 0.08) | curious, DD -60%, not an entry |
| compression breakouts (1d, 4h) | 60 | 0.67 | 4h/20d long, NO filter 1.68 | filter earns nothing; the plain 4h long breakout belongs to trend |
| sell strength in falling regime | 84 | Sharpe 0.08 | Calmar 0.59 | nothing |
| capitulation, sigma-scaled fall | 48+17 | 0.29 / 0.5 | 1.0 | weaker than fixed % falls |
| capitulation, fixed % fall (size, window, hold, clock, ladder) | 36+16+15+13+12 | 0.4 to 0.9 | 1.56 | holds; 24h window, 12-24h hold best |
| per-coin crash, buy that coin | 8 | 1.08 | 1.25 | holds, very even across thresholds |
| which coins to buy | 7 | 1.03 | 2 biggest fallers 1.73 | bigger fallers > smaller fallers, on both periods |
| gates (trend, vol state, funding, DVOL) | 26+15 | 0.65 | BTC over 150d mean 1.90 | not robust: MA200 / mom100 / market-index gates give 0.5-0.9 |
| entry d hours late | 6 | 0.88 | 0h 1.03 | the edge fades within hours (see weak points) |

Walk-forward picks (ledger, each year chosen from earlier years, scale 1.0): held_btc +15% Calmar 0.34;
trend_market_dials +4% / 0.08; trend_sizing +10% / 0.23; compression +4% / 0.17; sell_strength -1%;
capit_ladder +21% / 0.71; capit_abs +24% / 0.71; capit_percoin +33% / 0.77; capit_coins +26% / 0.91;
capit_thr_hold +14% / 0.54; capit_window +12% / 0.39. All wf periods start 2022, the weaker years.

## Event study (research/volatility/s4_events.py, events_capit.csv)
Mean 24h return of the majors after a 24h market fall larger than x, events at least 24h apart:
| fall | spot 2017-09..2020-09 (not used to choose) | perps 2020-10..H | unconditional |
|---|---|---|---|
| 7% | +0.8% (125 events, win 62%) | +2.2% (127, 62%) | 0.2-0.3% |
| 10% | +1.4% (63, 71%) | +3.3% (51, 69%) | |
| 13% | +3.2% (34, 76%) | +5.9% (27, 78%) | |

## Entries (all: look-ahead PASS; marks abcdef-, only g fails)
At scale 1.0 (lab.run): CAGR / drop / Calmar / Sharpe; double cost; one hour late.
- primary (crash buying, market + per-coin ladders): 42.8 / -39.9 / 1.07 / 1.35; 39.7 / 0.99; 38.5 / 0.99.
- alt1 (plain trend book + the same crash sleeve): 82.6 / -48.7 / 1.70 / 1.65; 73.3 / 1.41; 80.6 / 1.69.
- alt2 (market crash, 3 biggest fallers): 64.1 / -44.4 / 1.44 / 1.37; 59.6 / 1.34; 52.8 / 1.17.

At the official size (harsh drop 25%): primary size 0.56: +23%/yr, Sharpe 1.36 (2021 +94, 2022 +6, 2023 +4,
2024 +20, 2025 +15; 2022-25 +11%/yr, drop 13%). alt1 size 0.45: +36%/yr, Sharpe 1.70 (2022-25 +15%/yr,
drop 24%). alt2 size 0.52: +32%/yr, Sharpe 1.38 (2022-25 +14%/yr, drop 15%). Plain trend book: +12%/yr.
Plan (PROTOCOL 9, rough): primary +4 to +9%/yr alone, alt1 +6 to +13%, at official size.

Same entry code on spot hourly 2017-09..2020-09 (scale 1.0): primary +39%/yr, in-bar drop -45%, Calmar 1.03,
Sharpe 1.29 (one hour late 0.88); alt2 +62%/yr, -53%, 1.35, 1.37 (late 0.89). Every year positive on time.

Mark g: the failure is order size against the hourly volume of the SOL and DOGE perps in late 2020. At official
size the share of orders under 1% of the hour's volume is 98.97 / 99.26 / 98.7% (bar 99%); from 2021 at scale
1.0 it is 99.87 / 99.84 / 98.86%. The $2,000 account keeps 100 / 95 / 100% of growth (primary buys BTC on spot
because the BTC perp minimum order of $98 is larger than one ladder step).

## Why it should keep paying
A fall of 7-16% in a day in leveraged coins forces liquidations and margin selling; those orders do not care
about price. The buyer is paid for carrying the risk that the cascade continues. It is not arbitraged away
because it needs warehousing risk exactly when capital is short. Published kind of effect (short-term
reversal after liquidity shocks), but the thresholds here are ours.

## Weak points
- 2021 carries most of the growth (without the best year primary +19%/yr at scale 1.0; 2022, 2023 about flat).
- Time matters: the judge's 15-minute delay is harmless and one hour late is mild on perps, but on 2017-20 spot
  one hour late costs about 40% of growth. The bot must act within the hour.
- Fills during a cascade are worse than the measured quiet-market costs; 5x costs leave primary +31%/yr,
  Calmar 0.77, at scale 1.0.
- Idle 70-88% of the time; a tail event (exchange failure, a second leg of -30%) hits a full long book.
- Worst episode -11% (scale 1.0); worst drop May 2021 cascade chain.
- Thresholds are fixed percentages; if crypto's daily volatility keeps shrinking, signals become rare
  (the sigma-scaled version tested weaker, so it is not a ready replacement).
- I knew while choosing that the spot 2017-20 event study agreed; it is support, not a blind test.

## Next tests
1. Liquidation / open-interest drop (deriv pack) as a better trigger than price alone.
2. Coinbase premium or stablecoin flow during the fall (who is buying) as a confirm.
3. One account: trend finalist plus crash sleeve with shared gross cap; size of the sleeve 0.5 to 1.0.
4. 5-minute checking and limit-order entry below the market during cascades (real fill study first).
5. Hand the plain 4h/20-day long-only breakout (Calmar 1.68 here) to the trend family.

Code: research/volatility/common.py, capit.py, s1..s12. Sweeps and curves: research/volatility/sweeps/.

## Round 2: final entry

`strategies/volatility/final.py` = the audited primary plus the lab-wide liquidity rule. A coin that is not
tradable gets target 0 and its slot stays in cash (not handed to other coins; the market average and the equal
split are computed as before). Every setting keeps its value. One judge-only change: the `depth` neighbours
are 0.75 / 1.25 instead of 0.85 / 1.15 (GUIDE asks for real steps), fixed before the first score.

**Judge: look-ahead PASS, marks abcdefg, all seven pass.** Double cost +28.0%/yr, Calmar 0.70. 15 / 60 min
late keeps 110 / 86% of growth. Halves: +36.4% (Calmar 0.91), +25.1% (1.41). 5 of 6 calendar years grow
(2020, three months, -0.1%); without 2021 +98% in total. Neighbours: 8 of 8 grow, middle Calmar 0.78
(audited depth steps 0.85 / 1.15: Calmar 0.82 / 0.77). Orders under 1% of the hour's dollars: 100%, largest
since 2022 0.20%. A $2,000 account keeps 100% (99% on Binance minimums).

Tables below: 2020-10-01 to H, size 1.0 unless said.

| book | growth/yr | worst drop (in-bar) | Calmar | Sharpe | from 2022: growth / Calmar / Sharpe |
|---|---|---|---|---|---|
| audited (primary) | +42.8% | -39.9% (-43.2%) | 1.07 | 1.35 | +19.1% / 0.72 / 0.94 |
| final | +30.6% | -39.9% (-43.2%) | 0.77 | 1.13 | +18.8% / 0.71 / 0.93 |
| audited, official size 0.56 | +23.4% | -23.2% (-25.0%) | 1.01 | 1.36 | +10.9% / 0.71 / 0.95 |
| final, official size 0.56 | +17.1% | -23.2% (-25.0%) | 0.74 | 1.14 | +10.8% / 0.70 / 0.94 |

| year | 2020 (Oct-Dec) | 2021 | 2022 | 2023 | 2024 | 2025 (to 12-26) |
|---|---|---|---|---|---|---|
| audited | +4.4% | +208% | +9.1% | +6.4% | +36.9% | +26.0% |
| final | -0.1% | +104% | +8.5% | +6.1% | +36.9% | +26.0% |

What each allowed change did on its own:
| change | effect |
|---|---|
| 1 liquidity rule | growth 42.8 to 30.6%, in-bar drop unchanged, Calmar 1.07 to 0.77, Sharpe 1.35 to 1.13 |
| 2 settings exposed | none on the weights (only the depth neighbours of mark f, above) |
| 3 deterministic output | none: with the rule switched off, final equals primary weight for weight |
| 4 family notes (BTC on spot, no delay rule) | none |

The whole difference is late 2020 and 2021: XRP became tradable 2020-11-26, ADA 2021-01-06, BNB 2021-01-08,
DOGE 2021-02-12, SOL 2021-04-29, so their early crash days are gone. From 2022 the two books are 0.3 points
of growth apart (SOL was out for parts of 2022-23). The worst drop falls when all coins were in, so it does
not change. The primary failed mark g; final passes it.

First day the book holds anything: order decided 2020-10-02 09:00 UTC (BTC spot). Primary: 10-01 17:00 (BNB).

Survivorship check, only the five coins already large in 2019-20 (btc, eth, xrp, ada, bnb):
| version | growth/yr | worst drop | Calmar | Sharpe | from 2022: growth / Calmar / Sharpe |
|---|---|---|---|---|---|
| rule run on the five (1/5 slots) | +26.6% | -40.2% | 0.66 | 1.08 | +19.4% / 0.81 / 1.08 |
| final's targets, SOL and DOGE left in cash | +18.8% | -29.3% | 0.64 | 1.08 | +13.0% / 0.74 / 1.01 |

The effect does not depend on SOL and DOGE (Sharpe 1.13 to 1.08), though they add growth.

Delay and cost stresses of final (plain figures; no rule was added for them):
| case | size 1.0: growth / drop / Calmar / Sharpe | official size 0.56: growth / drop / Calmar / Sharpe |
|---|---|---|
| on time (5 min) | +30.6 / -39.9 / 0.77 / 1.13 | +17.1 / -23.2 / 0.74 / 1.14 |
| 15 min late | +33.6 / -39.5 / 0.85 / 1.19 | +18.6 / -23.4 / 0.80 / 1.19 |
| 30 min late | +31.4 / -39.1 / 0.80 / 1.15 | +17.5 / -22.6 / 0.77 / 1.15 |
| 60 min late | +26.4 / -38.8 / 0.68 / 1.00 | +15.0 / -22.3 / 0.67 / 1.01 |
| 3x cost | +25.4 / -40.1 / 0.63 / 0.98 | +14.5 / -23.5 / 0.62 / 0.98 |

Past +17.1%/yr at the official size; plan (PROTOCOL 9ii, Sharpe 1.14, yearly volatility 15%) about +3%/yr
(factor 0.25, rule invented here), +7% if counted as a published reversal effect (0.45). Looked-at years: the
round-1 weak points still stand (2021 heavy, cascade fills untested, delay costlier on 2017-20 spot).
Code: scratch/volatility/round2_measure.py (and .json); ledger sweep `round2_checks`.
