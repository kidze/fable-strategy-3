# wide_shock: extreme moves and crowded funding on the wide universe (research years only)

Window 2020-10-01 to 2025-12-26. Perpetuals, `tradable(ctx.widen())` decides each day's coins, costs v2, real funding.
Caps fixed before any result: long 10% of the account per coin, short 5%, gross 1.0 at size 1.
Tradable coins (min / median / max): 2020q4 5/7/10, 2021 10/46/69, 2022 33/49/61, 2023 32/42/57, 2024 49/61/100,
2025 43/57/98.

## Verdict: WEAK
One thing survives: buying forced selling. It works on 40 coins roughly as it did on seven, no better. The extra
coins add few independent events, because they crash on the same days. Funding extremes, shorting squeezes, new
arrivals and coins leaving give nothing that can be traded. Plan figure for every entry here: about +2% a year.

## How sweeps were made
Hourly copy of the lab account (same engine; fill price = the 5-minute open five minutes after the hour). Error on the
ensemble book against the lab's judge: growth 27.0% vs 27.1%, Sharpe 0.82 vs 0.83.
Sweep 1 (BLIND, 159 variants, grid written first; 63 price twins as controls) was run twice. The first run sent a
target only when it changed, so an untouched short could grow far past its 5% cap. The fix (live targets re-sent at
00:00 UTC) changed no setting. Both runs are in the ledger:

| run | walk-forward 2022-25: growth / Calmar / Sharpe | picks |
|---|---|---|
| blind_all (cap not held) | +18.9% / 0.72 / 0.71 | coin fall 30% each year |
| blind_all_capfix (THE ONE TO USE) | +2.1% / 0.07 / 0.20 | coin fall 30% for 2022-24, squeeze long for 2025 |

The difference is one year's pick (2025). Average of all 159 variants: Sharpe -0.06.

## Ideas, in the order tried (size 1; "found / confirmed" = best by Sharpe on 2020-10..2022, same rule on 2023..25)
| idea | variants | median Sharpe | share growing | walk-forward Sharpe inside the idea | found -> confirmed | verdict |
|---|---|---|---|---|---|---|
| capitulation buying | 30 | 0.73 | 90% | 0.52 | coin 30% h24: 1.56 -> 0.85 | holds |
| very negative funding, long | 36 | -0.15 | 6% | -0.92 | 0.73 -> -0.23 | nothing (twin -0.21) |
| very high funding, short | 27 | -0.44 | 4% | 0.13 | 0.88 -> -0.11 | nothing (twin -0.72) |
| squeeze, continuation / short | 36 | 0.00 | 50% | 0.54 | long 1.40 -> 0.87 | long weak, short loses |
| new arrivals, short | 18 | 0.18 | 56% | 0.36 | 1.06 -> 0.37 | no drift |
| coins near the floor, short | 12 | 0.29 | 67% | 0.09 | 0.77 -> 0.47 | too weak |
| funding as EXIT (not blind, 14) | 14 | 0.34 | 50% | not computed | | beats its price twin, not "no exit" |

## Event studies (independent clusters; forward move after the fill, 20 bps cost on falls)
| event | clusters | mean | t | to 2022: mean (t) | from 2023: mean (t) | best 3 share |
|---|---|---|---|---|---|---|
| coin -15% in 24h, next 24h | 417 | +2.1% | 4.35 | +3.0 (4.4) | +1.5 (2.2) | 22% |
| coin -20% | 245 | +2.7% | 3.21 | +4.9 (4.4) | +1.4 (1.3) | 26% |
| coin -30% | 81 | +2.9% | 1.25 | +10.6 (3.2) | -0.4 (-0.1) | 73% |
| market -7% | 227 | +0.8% | 1.97 | +0.9 (1.7) | +0.6 (1.1) | 23% |
| market -10% | 107 | +0.7% | 1.01 | +0.7 (0.7) | +0.8 (0.8) | 50% |
| jump +25% on 3x volume, next 3d against the market | 184 | +1.5% | 0.90 | +0.4 (0.3) | +2.3 (0.8) | over 100% |
| funding below -0.3%/day, next 3d against the market | 95 | -3.0% | -3.08 | -2.3 (-1.6) | -3.4 (-2.6) | |
| same number of worst past-day coins (twin) | 95 | -0.8% | -0.99 | +0.7 (0.5) | -1.7 (-1.9) | |
| funding above +0.3%/day, next 3d against the market | 37 | +4.8% | 0.66 | -1.9 (-3.2) | +7.7 (0.7) | over 100% |
| 30d before a coin drops below the floor (hindsight) | 53 | -18% | -7.6 | -18 (-5.4) | -19 (-5.5) | |
| 30d after it dropped | 54 | +0.5% | 0.19 | | | |
| 30d before a delisting (hindsight) | 30 | -14% | -1.8 | | | |
| first 30d after becoming tradable, against the market | 31 | -2.0% | -0.54 | | | |

Readings:
* Deeply negative funding is NOT a long signal: those coins go on to lag the market, more than their price twins (the
  long books broke even at best). Shorting them was not run as a book: a short pays that funding, about 0.9% or more
  over 3 days against the 3% lag, and the idea was only seen after the fact.
* Shorting a jump is not survivable: after +25% days a coin rose up to 150% more in one day and 473% in three.
* The fall before a coin leaves is real but only known afterwards; the point-in-time versions (sweep) earn little.

## Capitulation on forty coins against seven (question 1)
The audited volatility/final rule, unchanged (wide_transfer's measurement, size 1): all coins Sharpe 0.96, majors 1.19,
outside the nine 1.03; official-size growth +17.9 / +18.4 / +19.3% a year. So it holds, with no gain from breadth.
The plain average of all 30 capitulation variants (scratch/wide_shock/capit_average.py, my "no pick" book): +27.1%,
in-bar drop -50.7%, Sharpe 0.83 (majors 1.27), marks abc-efg (fails d), official x0.47 +16.7%, since 2022 +5.2%.
This average is what the final below was picked from.

## Entries (lab judge; both marks abcdefg)
| | final: coin down over 30% in 24h, hold 24h | alt1: squeeze continuation, long, mean of 18 |
|---|---|---|
| base: growth / drop (in-bar) | +44.6% / -43.0% (-44.7%) | +19.8% / -40.6% (-40.9%) |
| Calmar / Sharpe | 1.04 / 1.20 | 0.49 / 0.76 |
| double cost growth / 1h late | +42.9% / +36.3% | +17.6% / about +19% |
| official size: scale, growth, Sharpe | x0.47, +21.5%, 1.23 | x0.54, +11.1%, 0.74 |
| since 2022 at that size | +9.9% | +5.5% |
| plan Sharpe = min(0.20, past x 0.25) | 0.20 | 0.19 |
| plan growth at official size | about +2% a year | about +2% a year |

final, official size, by year (%): 2020q4 +2.5, 2021 +85, 2022 +2.3, 2023 +1.1, 2024 +9.3, 2025 +29.
final, three universes (Sharpe size 1; official growth uses x0.47 for all): all 1.19 (+21.5%); 7 majors 1.14
(+4.5%, only 12 events, one after 2022); outside the nine 1.11 (+19.6%).
Clusters (book, size 1): 65, mean +3.0%, t 2.35, best three 58%; to 2022: 21, +5.9% (t 2.1); from 2023: 44, +1.6% (t 1.2).
Longs only. Largest target at the judged size 4.7% of the account; worst day of the book -6.9%.

## Weak points (read before believing the final)
1. The 30% is a sharp peak. Neighbours: fall 22.5% Sharpe 0.59, 40% Sharpe 0.70; in the grid 10/15/20% gave
   0.12/0.62/0.52. It was the best of 30. Expect the family figure (Sharpe about 0.8), not 1.2.
2. Five days make most of it: without the best five days growth at size 1 falls from +44.5% to +8%.
3. Since 2023 an isolated -30% coin has no edge (equal-weight event mean -0.4%). The book earned on the days many
   coins fell together.
4. It keeps a collapsing coin and tops it up once a day back to the cap (May 2022). A coin going to zero costs up to
   about 4.7% of the account per day held, at the judged size.
5. Fills in a cascade are assumed at measured quiet-market costs (10 bps a side). At 5 times costs growth is +38%.
6. Order size: the largest order since 2022 was 0.86% of the hour's dollars (limit 1%): little room to grow.
7. alt1: no event-level support (t under 1, best three clusters over 100%); part of its profit is funding. I would
   not put money or paper on it.
8. The lab had already found capitulation buying on these years; testing it on more coins is not an unseen period.

## What I would test next
1. Capitulation triggered by forced flow (open-interest drop, liquidations) instead of price alone, on the majors
   where the deriv pack reaches.
2. A real fill study for the cascade hours (order-book or trade data), limit orders below the market.
3. The negative-funding lag as a FILTER: skip crash buys in coins paying more than 0.3% a day (not tested here; it
   would be a choice made after seeing these results, so it needs new data to judge it).

Code: strategies/wide_shock/_lib.py, final.py, alt1.py; scratch/wide_shock/s1_blind.py, fast.py, s2..s4.
