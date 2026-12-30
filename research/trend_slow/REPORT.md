# trend_slow: report

No round 1 report was ever saved in this folder (AUDIT.md says the same). Round 1 is covered by AUDIT.md and
the ledger. This file holds round 2 only.

## Round 2: final entry

`strategies/trend_slow/final.py` = the audited `primary` with no setting changed. Seven majors, spot long or
flat, one decision a day. Research years only (2020-10-01 to 2025-12-26). Scale 1.0 unless said.

### What changed
1. Liquidity rule: a coin's target is zero while `tradable` says no. The money it would have had stays idle
   (the divisor is still the number of coins with a view).
2. Settings exposed for the judge: same as `primary`.
3. Ties: the two comparisons are rounded to 10 decimals. A move of exactly 20% is now never "more than 20%".
   In `primary`, 77 of 8,511 band checks were exact ties and floating-point dust decided them.

A first version of `final.py` rounded the targets instead. That did not settle the ties (rounded targets still
differ from the band by dust), so it was replaced. It made 36.6% a year, Calmar 1.53, and also passed all
seven marks. Both versions are in the ledger.

### The judge: all seven marks pass
| | final |
|---|---|
| growth a year / worst drop (in bar) | +36.5% / -24.0% |
| Calmar / Sharpe | 1.52 / 1.62 |
| weaker half Calmar (halves: 2.35, 1.27) | 1.27 |
| double cost / 15 minutes late | +35.5% a year / keeps 99.9% of growth |
| neighbouring settings | 10 of 10 grow, middle Calmar 1.52 |
| years up / growth without the best year | 4 of 6 / +20.2% a year |
| orders under 1% of the hour's volume (official size) | all 2,375; largest 0.45% |
| official size (25% worst drop) | x1.04: +37.9% a year, +17.3% a year since 2022 |
| orders a week | 8.6 |

Past against plan: past is +37.9% a year at the official size. Plan is about +14% a year (past Sharpe 1.61
x 0.45 at 21% volatility). The family's walk-forward figure (+19.7%, from the audit, made without the
liquidity rule) is higher, so the lower one counts.

### By calendar year
| year | audited `primary` | `final` |
|---|---|---|
| 2020 (from October) | +40.4% | +17.3% |
| 2021 | +217.6% | +133.5% |
| 2022 | -4.5% | -4.5% |
| 2023 | +27.2% | +18.4% |
| 2024 | +73.0% | +73.3% |
| 2025 (to 26 December) | -5.2% | -5.2% |

### What each change did on its own
| book | growth | worst drop in bar | Calmar | Sharpe | since 2022: growth, Calmar, Sharpe |
|---|---|---|---|---|---|
| audited `primary` | +51.8% | -24.0% | 2.16 | 1.93 | +18.9%, 0.79, 1.03 |
| liquidity rule only | +36.7% | -24.0% | 1.53 | 1.62 | +17.0%, 0.71, 0.95 |
| tie rounding only | +51.6% | -24.0% | 2.15 | 1.93 | +18.7%, 0.78, 1.02 |
| settings exposed only | no change | | | | |
| `final` (both) | +36.5% | -24.0% | 1.52 | 1.62 | +16.8%, 0.70, 0.94 |

Nearly all of the fall is the liquidity rule, and nearly all of that is 2020-21: at the start only BTC and ETH
may be held. XRP joins 2020-11-26, ADA 2021-01-06, BNB 2021-01-08, DOGE 2021-02-12, SOL 2021-04-29. The
audited book's headline leaned on coins that were not yet liquid when it bought them.

### Since 2022: the gap is 2.1 points of growth
SOL is the only coin the rule switches off after 2021: 2022-12-11 to 2023-01-21, 2023-06-04 to 07-21 and
2023-09-18 to 10-30. It missed part of SOL's late-2023 rise (SOL tradable 70% of 2023). Applying SOL's gate
alone takes 18.9% to 17.0%; every other coin's gate alone changes nothing. Tie rounding takes another 0.2.
The lab counts SOL's spot volume here, which is smaller than the perpetual's, so this errs on the careful side.

### Survivorship check: coins already large in 2019-20
| book | growth | worst drop in bar | Calmar | Sharpe | since 2022: growth, Calmar, Sharpe |
|---|---|---|---|---|---|
| `final`, seven coins | +36.5% | -24.0% | 1.52 | 1.62 | +16.8%, 0.70, 0.94 |
| `final` on BTC, ETH, XRP, ADA, BNB | +35.5% | -25.8% | 1.38 | 1.47 | +14.8%, 0.57, 0.83 |
| seven-coin book, SOL and DOGE shares left idle | +25.2% | -19.3% | 1.31 | 1.47 | +11.0%, 0.57, 0.84 |

The five-coin book puts more money on each coin, which is why its growth stays close. The third row shows what
SOL and DOGE added at unchanged bet size: about 11 points a year (6 since 2022). The five coins are themselves
picked knowing they stayed large.

### First day in the market
The file's first target is stamped 2020-09-23 (a fixed date in the code, as in `primary`). The scoring window
opens on 2020-10-01 already holding BTC and ETH only (`primary`: BTC, ETH, XRP, ADA, BNB).

### Weak points
* Sharpe since 2022 is 0.94 and growth 17% a year; the full-window figures are flattered by 2021.
* The signal reads the long daily price pack, not the 5-minute grid. Whoever runs a later window should check
  that the pack reaches its end, or the book stops deciding and keeps its last holdings.

Scripts: `scratch/trend_slow/r2_measure.py` (tables; output `r2_measure.json`), `r2_ties.py` (tie count).
