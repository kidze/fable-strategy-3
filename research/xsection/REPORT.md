# xsection — ranking the seven majors against each other (research years only, 2026-12-26)

Window 2020-10-01 to 2025-12-26. 5-minute account, fills 5 min late, fees + slippage + funding in every number.
Books are market neutral, 0.5 long / 0.5 short (gross 1) before scaling, unless said otherwise.

## Answer
Yes, there is something beyond BTC's own trend in the back-test: funding rank and strength rank.
Primary's daily correlation is -0.03 with BTC and +0.13 with the plain trend book; alpha over both 43%/yr (t 4.2).
But it is thin: 7 coins, picked in hindsight as today's majors; a one-winner-at-a-time walk-forward over all
724 single-signal variants makes +1.5%/yr; the average of all of them loses (-3%/yr). Plan far below past.

## Ideas in the order tried (all in results/ledger.jsonl; csv in research/xsection/sweeps/)
| idea | variants | share >0 | median Calmar | best Sharpe | own walk-forward cagr / Calmar (gross 1) | verdict |
|---|---|---|---|---|---|---|
| relative strength 1-90d, skip 0/1d | 192 | 0.79 | 0.30 | 1.37 | +15.8% / 0.48 | real at 7-60d, weak at 1-5d; skipping a day hurts |
| short-term reversal 4h-5d | 56 | 0.00 | -0.59 | -0.80 | -26% / -0.36 | dead: all lose |
| residual strength (BTC beta out) | 96 | 0.95 | 0.64 | 1.46 | +18.5% / 0.52 | held; slightly better than raw, 0.96 correlated with it |
| funding carry rank 1-60d | 48 | 0.98 | 1.01 | 1.37 | +19.4% / 0.79 | held; independent of price rank (corr 0.13-0.15) |
| relative dollar volume | 96 | 0.49 | -0.11 | 1.07 | +16% / 0.58 | only "long rising"; mostly momentum again; not used |
| low volatility / low beta | 40 | 0.47 | -0.14 | 1.00 | +2.6% / 0.05 | nothing |
| nearness to N-day high | 36 | 0.61 | 0.04 | 0.78 | +4% / 0.12 | nothing |
| 8 ratios as trend (ETH/BTC, SOL/ETH, alts/BTC ...) | 64 | 0.81 | 0.21 | 1.46 | +1.7% / 0.08 | worked to 2021, faded (half-2 median Sharpe 0.2) |
| 8 ratios mean-reverting | 96 | 0.01 | -0.32 | 0.14 | +1.3% / 0.04 | dead |
| mixes of carry + residual + raw, 4 leg builds, 4h/1d/3d | 72 | 1.00 | 1.51 | 2.11 | +43% / 2.23 | carry+residual best; vol-scaled ~ rank; beta-neutral worse |
| one rebalance a day at each 4h close | 36 | 1.00 | 1.56 | 1.93 | +25% / 2.52 | no hour matters (carry+resid Sharpe 1.75-1.93) |
| market tilt on the neutral book, with price-only twins | 32 | 0.97 | 2.45 | 2.48 | +48% / 2.79 | tilt adds market return; twin alone Sharpe 1.2-1.8 |

The mix sweep and the tilt sweep were designed AFTER seeing which parts worked: their walk-forwards are flattered.
Unpicked (equal mix of all) since 2022: carry sweep Sharpe 1.09, residual 0.96, raw strength 0.30, mixes 1.49.

## Walk-forward at family level (scaled to a 25% drop)
- one winner at a time over the 724 single-signal variants: +1.5%/yr, Sharpe 0.17 (it picks the 2021 alts/BTC ratio)
- same plus the 72 mixes: +44% to +46% (flattered, see above)
- each sweep's own walk-forward, 7 price/carry/volume sweeps in equal parts: +24%/yr, Sharpe 1.05
- carry walk-forward alone +19%, residual walk-forward alone +12%

## Entries (strategies/xsection/; all pass the look-ahead test)
| entry | run | CAGR | drop (in-bar) | Calmar | Sharpe | orders/wk |
|---|---|---|---|---|---|---|
| primary: carry + residual, neutral | base | +52.5% | 28.9 (29.8) | 1.82 | 1.92 | 125 |
| | double cost | +46.8% | 28.9 (29.9) | 1.62 | 1.76 | |
| | 1 h late | +52.2% | 29.8 (31.8) | 1.75 | 1.91 | |
| alt1: primary + long basket while BTC trends up | base | +121.3% | 29.7 (30.2) | 4.08 | 2.48 | 134 |
| | double cost | +112.0% | 29.8 (30.2) | 3.76 | 2.35 | |
| | 1 h late | +120.7% | 30.6 (31.8) | 3.95 | 2.47 | |
| alt2: residual strength alone | base | +52.3% | 30.3 (30.7) | 1.73 | 1.53 | 160 |
| | double cost | +43.0% | 30.3 (30.8) | 1.42 | 1.33 | |
| | 1 h late | +51.2% | 30.7 (32.2) | 1.66 | 1.53 | |

Years 2020(Q4)/21/22/23/24/25, %: primary +10/+221/+19/+44/+43/+7. alt1 +34/+918/+8/+113/+96/+6.
alt2 +51/+141/+22/+20/+53/+13. Halves Calmar: primary 2.66/3.16, alt1 6.6/3.37, alt2 2.36/1.86.

Official size (harsh drop 25%): primary x0.81 = +41% (20%: +32%, 35%: +65%); alt1 x0.81 = +92% (+67 / +156);
alt2 x0.79 = +40% (+32 / +61). 1-year block bootstrap at that size, 5th percentile of growth: +7%, +11%, -4%.

| plan, at official size | Sharpe x0.45 | Sharpe x0.25 | walk-forward cap | PLAN |
|---|---|---|---|---|
| primary (past +41%) | +16% | +8% | +24% | **+8 to +16%** |
| alt1 (past +92%) | +31% | +14% | +24% | **+14 to +24%** (mostly the tilt, i.e. BTC trend) |
| alt2 (past +40%) | +15% | +7% | +12% | **+7 to +12%** |
On the strictest walk-forward reading (one-winner chain) the plan would be about zero.

## Legs, coins, stress
- primary long leg alone +63%/yr (drop 36%), short leg alone -11%/yr (drop 60%). The shorts lose money; they
  still fell behind the equal basket, and they remove the market. alt2: +69% / -17%.
- Without the best coin: primary (no SOL) +47%, Sharpe 1.54; alt1 (no ADA) +117%, 2.31; alt2 (no DOGE) +44%, 1.50.
  Every leave-one-coin-out run of all three stays between Sharpe 1.25 and 2.61.
- Every lookback of the sweeps, none trimmed: primary +47% Calmar 1.76; alt1 +114% 4.15; alt2 +49% 1.68.
- From 2022 only: primary +27%, drop 10%, Sharpe 1.91; alt1 +48%, 19%, 1.90; alt2 +26%, 19%, 1.27.
- Orders 15 min / 4 h / 1 day late: primary +51 / +50 / +40%; alt2 +52 / +45 / +29%.
- Years no sweep used: daily spot 2018-01 to 2020-09, residual rank Sharpe 1.48 (double cost 1.24, 1 day late
  1.20, any one coin out 0.94-1.75); raw rank 1.35; lookbacks 3-90d all positive, 1d nothing. Perps with real
  funding 2020-02-15 to 09-30: primary +14% (drop 10%), alt1 +10%, alt2 +35%. Carry has no older test.
- Independent replay of primary on 4h closes without the engine: daily correlation 0.999, Sharpe 1.94 vs 1.92.
- $2,000 account (no order under 5%): primary +46% Calmar 1.63, 8 orders/wk. A 2% band: +54%, 31 orders/wk.
- Order vs that hour's traded dollars at $100k: 99th percentile 0.19%; 27 of 80,318 orders above 1% (max 3.9%),
  all SOL in late 2020, none since 2021.

## Why it might keep working, and what would break it
- Carry: dear funding marks a crowded long; the short collects the payment and the crowd's unwinding. Published
  and widely run, so expect it to shrink; 2025 already -4% for the carry walk-forward.
- Residual / relative strength: money rotates into what already leads over weeks, and reacts slowly. It is the
  classical cross-sectional momentum; it crashes when leaders reverse together.
- Tilt (alt1): plain trend timing of the market, long side only.

## Weak points
1. Universe chosen in 2026: these seven are majors partly BECAUSE they rose (SOL, DOGE, BNB). Ranking among
   survivors flatters momentum; not testable with the data here.
2. Lumpy: primary without its 10 best days makes +28% instead of +53%, without 20 best +19%. 2021 is most of the money.
3. Sharpe depends on where the day is cut: 00:00 UTC gives 1.92, 04:00 gives 1.49, others 1.80-1.90.
4. Short squeeze: DOGE moved +390% in a day (2021-01-29). The book was long 0.08 (+31%); short at the 0.33 maximum
   would have lost the account's year. No stop or per-coin guard is in the rule.
5. The entries were chosen after the sweeps (which parts, which lookback range, rank build, tilt size 0.5 was the
   best of 7 tilts; the tilted carry+residual variants' median Sharpe was about 2.1, against 2.48 for this one).
6. About 125-160 orders a week (31 with a 2% band); needs perps and shorting.
7. Lesson from earlier labs: small market-neutral books looked best in seen years and failed. Big coins here, but heed it.

## Test next
- Sealed year once, at the official sizes. Forward paper after T is the only blind test.
- Rank on Hyperliquid / OKX funding instead of Binance; does carry hold on another crowd's funding?
- A wider list of large coins with a point-in-time membership rule (by traded dollars then), to size the survivor bias.
- A per-coin weight cap / gap stress for the short leg, decided on tail grounds, not on return.
- Netting primary with the plain trend book in one account (correlation 0.13).

## Files
common.py, signals.py, sw1..sw5 (sweeps), an1..an5 (analysis), robustness.csv, sweeps/*.csv.
Re-run a sweep with XS_SAVE=1 to save curves to scratch without logging it again (an4.py needs them).

## Round 2: final entry (strategies/xsection/final.py; 2026-12-26, research years only)
**FAILS the seven marks: passes a-f, fails g (order size) by a hair. Nothing was changed to make it pass.**
Changes to primary, nothing else: lab liquidity rule (only tradable coins ranked; a dropped coin goes to zero at once; under 4 coins nothing);
ranked values rounded to 10 decimals, ties averaged; settings exposed (lookback sets stepped about 2/3x and 1.5x, holding 3 and 9, carry share 0.25 and 0.75).

| scale 1.0, 2020-10 to 2025-12-26 | growth/yr | worst in-bar drop | Calmar | Sharpe | growth/yr from 2022 |
|---|---|---|---|---|---|
| audited primary | +52.5% | 29.8% | 1.82 | 1.91 | +27.4% |
| + settings exposed only (both fixes off) | identical to primary, every weight | | | | |
| + averaged ties only (changes 21% of decisions) | +52.5% | 29.8% | 1.82 | 1.91 | +27.5% |
| + liquidity rule only | +34.4% | 15.4% | 2.32 | 1.75 | +21.3% |
| **final (all)** | **+34.3%** | **15.1%** | **2.37** | **1.75** | **+21.5%** |
| final, only btc eth xrp ada bnb (large already in 2019-20) | +35.7% | 15.6% | 2.43 | 1.77 | +25.2% |
| primary, same five coins | +38.6% | 15.6% | 2.64 | 1.84 | +24.8% |

The 4-coin minimum adds nothing of its own (the audited rank had it); first position 2021-01-06, never under 4 coins after that.

| year, % | 2020 (Q4) | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| audited primary | +9 | +219 | +19 | +45 | +44 | +7 |
| final | 0 (empty) | +116 | +20 | +18 | +44 | +7 |

From 2022 (Calmar / Sharpe): primary 2.74 / 1.91, final 1.87 / 1.60. **The 6-point gap is all SOL, all 2023**: the rule drops SOL 2022-12-11 to 01-21,
2023-06-04 to 07-21 and 09-18 to 10-30. Forcing SOL in from 2022 (diagnostic only) gives +27.5%, the audited figure. This lab's SOL volume is spot volume, so the gate is strict.

Judge: a pass; b double cost +29.5%, Calmar 1.85; c 15 min late keeps 99%; d half Calmars 2.95 / 2.30; e without 2021 +20%/yr;
f 10 of 10 neighbours grow (Calmar 1.86 to 2.99, middle 2.37); **g FAIL**: largest order since 2022 is 1.03% of that hour (limit: under 1%).
It is the rule's own full exit from SOL, Sunday 00:05, 2023-06-04 (the only other one: 1.01%, 2022-12-11); 99.996% of 44,831 orders are under 1%; the $2,000 account passes.

**Official size x1.76** (25% drop): +64.9%/yr, Sharpe 1.74; from 2022 +38.8%/yr, Calmar 2.00. Plan by Sharpe x0.45 / x0.25: **+9 to +22%**
(the strict one-winner walk-forward above still says about zero).
**Do not trust that size.** It is over twice primary's x0.81 (+41%) only because the drop halved, and primary's worst drop was one event: 29-30 Jan 2021,
giving back a DOGE squeeze it happened to be long (DOGE not tradable until 02-12 in final). The rule still has no squeeze guard, and at x1.76 one coin
reaches 0.56 of the account (gross up to 1.86): a short that size in a +180% day ends the account.

Lab notes: research/xsection/AUDIT.md does not exist (audit findings came with the task); XRP and DOGE show zero volume in one hour of 2024-10-28
(the judge skips those 2 orders). Files: scratch/xsection/r2_measure.py, r2_gap.py, r2_dd.py, r2_doge.py; results/marks/xsection.final.json.
