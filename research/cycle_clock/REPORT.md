# cycle_clock: the four-year cycle as a clock (research years only, before 2025-12-26 05:05 UTC)

## Verdict
WEAK. Three entries pass all seven marks, and clock + trend beats trend alone and clock alone in both halves. But the
clock rests on 2 out-of-sample bear markets (2018, 2022), and the idea of a four-year clock was picked knowing them.
Plan with +7 to +10% a year at a 25% drop (factor 0.25), not the +47 to +58% of the backtest.

## How much evidence there is
- Cycles = halving to halving: 2012-11, 2016-07, 2020-05, 2024-04. Only cycles COMPLETED before a date set its windows.
- First signal 2016-07-09. Calibration: 1 cycle for 2016-20, 2 for 2020-24, 3 (of which 1 with no alt data) after.
- Out of sample: 2 full cycles + 20 months. Effective observations of "when a bear market starts and ends": 2, maybe 3.
- Bitcoin only sets the clock. The alts have 1.5 cycles.

## Method
Data: long_bars (Bitstamp BTC daily from 2011, Binance spot for the others), halving times from the prices pack.
Clock kinds: phase-return template (smoothed average next-day return of past cycles at the same day since halving, in
days or in fraction of the cycle, centred or forward, aligned on the last or the estimated next halving), worst
contiguous stretch, top-day / bottom-day exit and re-entry, running-high age, 90-365 day blocks, calendar year of 4.
Trend: share of N-day means the close is above. Code: strategies/cycle_clock/_clock.py. Scripts: research/cycle_clock/s1..s7.

## Ideas in the order tried (long grid 2016-07 to end, base costs, size as tested; Calmar on daily marks)
| idea | variants | median CAGR / Calmar / Sharpe | best Calmar | walk-forward pick CAGR/Calmar/Sharpe | verdict |
|---|---|---|---|---|---|
| clock alone, BTC spot | 46 | +67% / 1.03 / 1.22 | 1.84 (calendar year) | +58% / 0.92 / 1.09 | better than holding (0.81), drop stays -63% |
| trend alone (yardstick) | 7 | +73% / 1.16 / 1.36 | 1.33 (150 day) | +31% / 0.46 / 0.82 | the thing to beat |
| clock x trend (and, average, or, half size) | 96 | +74% / 1.41 / 1.40 | 2.50 | +43% / 0.95 / 1.08 | drop -63% to about -40%; keep |
| month / quarter seasons | 12 | +52% / 0.65 / 0.99 | 0.83 | +24% / 0.32 / 0.67 | NOTHING: worse than holding |
| fake period / fake anchor placebo | 432 | +56% / 0.85 / 1.14 | - | - | see below |
| perp short while clock off | 20 | +78% / 1.92 / 1.49 | 2.93 | +63% / 1.76 / 1.40 | small gain only if trend is also down; "always short" bad |
| volatility sizing | 56 | +86% / 2.21 / 1.59 | 2.93 | +47% / 1.84 / 1.41 | small steady gain (Calmar 1.95 to 2.26) |
| alts on BTC's clock, lag -90..365 days | 66 | +99% / 1.81 / 1.50 | - | +137% / 3.07 / 1.98 | NO lag: -90..+30 alike, later is worse |

Family-wide walk-forward over 237 BTC variants (2018-2025): picking by past Sharpe gives +47%, drop -25% (daily marks),
Calmar 1.84, Sharpe 1.41 (it picks calendar-year x trend). Picking by past Calmar gives +30%, -81%, 0.37: the picker
matters a lot. Average of all variants: Calmar 1.22, Sharpe 1.26.

## Placebos
Same walk-forward calibration on fake "halvings" every 730..2191 days, 8 anchors (and-trend median Calmar):
730 0.91, 912 0.65, 1095 0.68, 1278 1.42, 1461 1.40, 1644 1.16, 1826 1.01, 2191 1.00. The real halving clocks beat
92-99% of the placebos on Calmar. Against 300 random flat blocks of a 1461-day period (no calibration), with trend:
median 0.89, 95th percentile 2.06; real clocks 1.54-2.14. So: better than chance-like, at about the 1-in-20 level at best,
and 1461-day fakes with other anchors do half as well. This does not remove the hindsight in choosing the idea.

## Clock alone, trend alone, combined (same sizing: template clock 45/90/135, trend 20/50/100, volatility target)
| book | long grid CAGR / in-bar drop / Calmar / Sharpe | 2020-10 window CAGR / drop / Calmar / Sharpe | halves Calmar |
|---|---|---|---|
| BTC clock only | +91% / -60% / 1.61 / 1.48 | +99% / -46% / 2.17 / 1.58 | 2.29, 1.36 |
| BTC trend only | +78% / -57% / 1.44 / 1.50 | +54% / -59% / 0.95 / 1.23 | 4.13, 0.32 |
| BTC combined (primary) | +74% / -34% / 2.26 / 1.56 | +70% / -34% / 2.05 / 1.52 | 4.07, 1.08 |
| 7 coins clock only | +114% / -73% / 1.66 / 1.56 | +147% / -48% / 3.08 / 1.82 | 2.07, 2.16 |
| 7 coins trend only | +103% / -52% / 1.98 / 1.73 | +84% / -53% / 1.59 / 1.63 | 5.44, 0.80 |
| 7 coins combined (alt1) | +93% / -37% / 2.74 / 1.78 | +100% / -34% / 2.92 / 1.94 | 4.00, 1.78 |
By year: the clock cost money in 2017 (left in September: primary +169% vs trend +503%) and earned it back in 2018
(-2% vs -23%) and 2022 (-11% vs -44%).

## Entries (files in strategies/cycle_clock/; marks from python -m lab.marks)
| | primary | alt1 | alt2 |
|---|---|---|---|
| what | BTC spot, clock x trend x vol | 7 majors spot, BTC's clock x own trend | primary + half-size perp short, clock off and trend down |
| base CAGR / drop / Calmar / Sharpe | 73.8 / -32.7 / 2.26 / 1.56 | 92.8 / -33.9 / 2.74 / 1.78 | 83.0 / -32.7 / 2.54 / 1.63 |
| double cost CAGR / Calmar | 69.4 / 2.03 | 87.6 / 2.51 | 77.8 / 2.27 |
| one day late CAGR | 80.9 | 102.8 | 88.0 |
| orders a week | 2.3 | 9.0 | 3.5 |
| marks | abcdefg | abcdefg | abcdefg |
| neighbours growing / middle Calmar | 100% / 2.07 | 100% / 2.72 | 100% / 2.46 |
| 2020-10 window Calmar / Sharpe | 2.05 / 1.52 | 2.92 / 1.94 | 2.26 / 1.59 |
| at 25% drop: size, past CAGR (long / 2020-10) | 0.71: 50.5 / 47.3 | 0.66: 58.0 / 65.1 | 0.71: 56.3 / 51.4 |
| plan x0.25 (long / 2020-10) | +7.3 / +7.0 | +8.9 / +10.1 | +8.1 / +7.6 |
| plan x0.45 | +17.5 / +16.5 | +20.3 / +22.7 | +19.3 / +17.9 |
alt1 without any one coin: Calmar 2.0-2.8 (long), without SOL and DOGE 2.21. BTC+ETH only: 1.88, drop -58%.

## Why it could keep working
- Supply: miner issuance halves on a known date (weaker each time: the new-coin flow is now small against the market).
- Behaviour: a four-year leverage and attention cycle; holders who bought late are forced out over about a year.
  Also tied to the US election / liquidity cycle, which has the same length (cannot be told apart here).
- The trend leg is the classical part and works without the clock; the size rule caps risk in wild months.

## What would break it (weak points)
- 2 observations. One cycle of a different shape (top not about 1.5 years after the halving, or no deep bear) and the
  clock sits out a bull market or stays long through a bear. Cycle 3 already made a new high BEFORE the next halving.
- The clock is a well-known story since 2019; spot ETFs and large holders may have changed the cycle.
- Hindsight: the idea, the 4-year length, and the design choices were made knowing 2018, 2022 and 2025.
- Survivorship in alt1: the seven coins are today's majors; SOL, DOGE, BNB became major by rising.
- top/bottom clocks needed a definition chosen with hindsight (top sought in the first 2/3 of a cycle); the entries use
  only the template clock, which needs no tops.
- Long-grid stats mix a 2016-19 market that no longer exists; second-half Calmar (1.08 primary) is the fairer number.
- The sweeps' best figures are picked; entries use widths averaged and settings from the middle of the sweep.

## What the clock says from here (a calendar, computed from completed cycles only; not used in any choice)
Off from the research end until 2026-10-19, on from 2026-10-30 to 2027-06-24, then on/off flicker in early July 2027.
A book run over the sealed year is therefore in cash (spot) for most of it; a flat result there is what the rule intends.

## Next tests
1. Clock as a SIZE tilt on the found_trend family's best book (multi-coin, long and short), judged on the same window.
2. The same clock on other four-year series (rates, liquidity, elections) to see whether halving adds anything.
3. Paper only: the clock can only be proven by the next turn (mid 2027).
4. Freeze one rule for the clock flicker (hysteresis) before any live use.
