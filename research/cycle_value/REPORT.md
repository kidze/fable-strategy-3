# cycle_value: valuation and on-chain state as slow exposure dials (BTC, ETH)

Research years only (nothing after 2025-12-26 05:05). All sizes long-only spot, costs v2.

## Short answer
- Valuation as a DIAL on a trend book adds nothing (about 500 dial variants, all walk-forward picks below
  the plain BTC trend yardstick). Valuation ALONE as an on/off switch is poor.
- What does work: a slow RATCHET. Buy slices while cheap, sell slices after rich once price is under its
  50-day mean, otherwise hold. Three entries pass marks a-g. It rests on about 3-4 cycles.
- Past at 25% worst drop: +26 to +36%/yr. PLAN (PROTOCOL 9, x0.25 for a rule invented here): about +5%/yr
  (x0.45, if counted as a published kind: +10 to +12%).

## Ideas tried, in order (Calmar = long daily grid from 2012-06 unless said; "c" = 2020-10 window)
| idea | variants | average (median) | best / walk-forward | verdict |
|---|---|---|---|---|
| yardsticks: hold, 200d, 20-200d ensemble, vol target | 6 | Calmar 1.52 | ensemble vt60 1.78 / wf 1.08 | the bar |
| accumulate when cheap ALONE (8 readings, expanding + 4y) | 64 | 0.08 / 0.11 | wf -0.1 | reject |
| lighten when rich ALONE | 64 | 0.80 / 0.79 (hold 1.23) | wf 0.57 / 0.44 | reject: worse than holding |
| trend + cut when rich | 60 | 1.39 | wf 0.93 | no gain |
| trend + boost when cheap | 60 | 1.53 | wf 0.87 | no gain |
| trend + floor when cheap (with 20/50d confirm) | 180 | 1.61 | wf 0.70 | no gain |
| trend x (1 + k(0.5 - percentile)) | 40 | 1.21 | wf 0.96 | no gain |
| faster trend while reading is extreme | 90 | 1.62 | wf 0.90 | no gain (yardstick 1.66 on same sizing) |
| cycle trade: enter cheap, exit rich / 200d / rich then 50d | 720 | 1.03 (c 0.79) | wf 0.74 | alone weaker than trend long, better on c |
| BTC+ETH trend with dials and relative-value tilt | 66 | 1.04 | wf 1.04 | dials +-0.03, noise |
| BTC state as dial on 7-major perp trend book | 146 | 0.65 | wf 0.52 | reject: hurts; flipped dial does better |
| accumulate / lighten ratchet alone | 288 | 0.89 (c 1.13) | wf 0.80, Sharpe 1.15 | keep |
| ratchet floored on trend | 288 | 1.81 (c 0.87) | wf 1.10 | about the trend itself |
| ensemble ratchet blended with trend | 60 | 1.62 | wf 1.05, Sharpe 1.31 | keep (alt1) |

Readings tried: MVRV, price / realised price, price / 200d, price / 200-week, fall from high, Puell,
market cap / transfer count (detrended), Fear and Greed (7d). Fear and Greed and Mayer were the weakest.

Exploration (s0): expanding percentile at the lows 2015 / 2018 / 2022 was 0.00-0.14 for almost every reading;
at highs 0.9+ in 2013 and 2017, only 0.75-0.85 in 2024-25. Lows are flagged, tops are not.

## Controls (the important part)
- Readings shifted to wrong dates, 300 draws, ensemble MVRV + 200-week + Puell: real Sharpe 1.46 (placebo
  median 1.13, beats 100%), Calmar 1.37 (0.73, 100%), Sharpe 2019+ 1.42 (0.86, 100%), 2020-10 Calmar 1.16
  (0.47, 87%). Growth is NOT higher than placebo (beats 44%): the reading buys lower drawdown, not more return.
- Price-only twin (200-week + Mayer): Sharpe 1.18, beats 51% of its own placebos: not informative.
  On-chain pair (MVRV + Puell): Sharpe 1.50, beats 100%.
- Flipped (buy rich, sell after cheap): Calmar 0.24, c 0.03. Constant same average weight: 0.93, c 0.54.
- ETH (not used to build it), own MVRV + 200-week: Calmar 0.79, c 0.99 against constant 0.53, 0.56.
  ETH traded on BTC's state: 1.07, c 1.12.
- One setting moved at a time (25 variants): Calmar 0.59-1.51, c 0.84-1.47, c Sharpe 1.31-1.49, all positive.
  The weak ones are a late history start (2015: first half Sharpe -0.08, too little past for percentiles).

## Entries (strategies/cycle_value/, shared code _core.py)
18 ratchets averaged: readings (MVRV, 200-week, Puell) x levels (10/90, 20/80, 30/70) x slices (30, 90 days).
Decisions stamped 00:05; on the long grid they fill a whole day later.

| entry | window | CAGR | in-bar DD | Calmar | Sharpe | x2 cost | late | halves Calmar | marks |
|---|---|---|---|---|---|---|---|---|---|
| primary (BTC ratchet) | 2012-06 | +50.0% | -37.0% | 1.38 | 1.46 | +49.8% | +50.1% | 1.65 / 1.33 | abcdefg |
| primary, same targets | 2020-10 | +43.7% | -37.9% | 1.16 | 1.43 | | | | |
| alt1 (half trend, half ratchet) | 2012-06 | +72.2% | -42.5% | 1.72 | 1.74 | +70.5% | +71.1% | 3.08 / 1.20 | abcdefg |
| alt1, same targets | 2020-10 | +44.2% | -43.6% | 1.02 | 1.35 | | | | |
| alt2 (BTC + ETH ratchet) | 2018-09 | +48.8% | -49.2% | 1.14 | 1.32 | +48.5% | +48.7% | 1.93 / 1.05 | abcdefg |
| alt2, same targets | 2020-10 | +47.4% | -34.5% | 1.38 | 1.47 | | | | |

At the official size (25% worst in-bar drop):
| book | long window | 2020-10 window | from 2019-01 |
|---|---|---|---|
| primary | size 0.64, +30.9% | 0.62, +26.2% | +28.9% |
| alt1 | 0.54, +36.0% | 0.51, +22.1% | +25.5% |
| alt2 | 0.47, +22.4% (from 2018-09) | 0.68, +31.1% | +23.8% |
| BTC trend vt60 (yardstick) | 0.43, +35.6% | 0.41, +17.9% | +20.7% |
| BTC constant 41% | 0.46, +19.9% | 0.53, +12.4% | +14.5% |

Daily correlation since 2020-10: primary vs BTC held-constant 0.85, vs BTC trend 0.83, vs the 7-major
long/short trend book 0.10. alt1 is 0.97 with BTC trend (it is mostly trend). The three are one idea.
Orders 2-3 a week, all under 1% of the hour's volume at 99%; $2,000 account is enough.

## Why it could keep working
Holders' cost basis (realised price) and miners' revenue move with real money: far below them, sellers are
exhausted and forced; far above, many sit on large gains. The book carries the risk of buying into falls,
which most cannot. It is slow, needs no speed, and trades spot BTC.

## Weak points
- About 3-4 independent cycles; on the 2020-10 window essentially one (sold 2021, bought 2022).
- Hindsight: MVRV (2018), Puell and the 200-week multiple (2019) did not exist for the early years, and were
  popularised BECAUSE they had marked past turns. The mechanics were also chosen after seeing sweeps.
- Cycles are shrinking; a next low may not reach a low percentile (little buying), a next top may never be
  "rich" (no selling, then a full fall). There is no stop other than the rich-then-50d rule.
- On the long window at equal drop the plain BTC trend beats primary (+35.6% vs +30.9%); the ratchet's
  advantage is 2019 onward only.
- On-chain history is partly back-computed (before 2021-02); MVRV showed no revision against a 2026-03 copy.
- Longest time under water about 930 days.

## Next tests
1. The ratchet inside one account with the 7-major trend book (correlation 0.10): the mix is the likely use.
2. Forward record of the on-chain first prints (to measure revisions).
3. A price-and-trend-only ratchet with matched exposure as a permanent twin beside it.
4. Cash yield on the idle 59% (the lab counts zero).

## Lab notes
- Long-grid decisions stamped at the day close (00:00) fail the strengthened look-ahead test: the Bitstamp bar
  is available 00:05. strategies/_baselines/btc_200d_long.py now fails it for this reason (checked). The
  entries here stamp 00:05. The sweeps s0-s10 used 00:00 stamps (a 5-minute convention, not re-run).
- The lab changed during this work (06:04-06:16 UTC); the three entries were re-scored and re-judged after it,
  sweeps were not.

Scripts: research/cycle_value/s0..s11 (+ lib.py), curves in research/cycle_value/sweeps/.
