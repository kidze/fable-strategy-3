# macro_fed report

Note: the round-1 report was never written (the audit of 2026-12-26 says the same). Round-1 findings are in
AUDIT.md, the entry files and results/ledger.jsonl. This file starts with round 2.

## Round 2: final entry

File: `strategies/macro_fed/final.py` (one self-contained file). Research years only (before 2025-12-26 05:05 UTC).
Window 2020-10-01 to 2025-12-26. Figures are at size 1.0 unless "official size" is written (worst in-bar drop 25%).

**The rule.** Each of the seven majors: long-only trend on the perpetual (daily close against its 20, 50 and
100 day mean, sized by 30 day volatility), times a 0 to 1 score (Fed not raising, net liquidity up, M2 growth
up, each over 63 and 126 days), and nothing in a coin that is not liquid (lab rule 100 / 50 million dollars a
day). Every number is the audited one. The score was not touched.

### The judge (lab.marks)

All seven marks pass (abcdefg). Look-ahead test passes.

| Mark | Result |
|---|---|
| b double costs | +29.8%/yr, Calmar 1.77 (base 1.90) |
| c orders late | 15 minutes late keeps 99% of growth; 1 hour late keeps 99% |
| d halves | +27.1%/yr (Calmar 2.21) and +34.7%/yr (Calmar 2.14) |
| e years | 5 of 6 years grow (2020 is three months); without 2021 still +24.2%/yr |
| f neighbours | 13 of 13 grow; middle Calmar 1.77 (pick 1.90) |
| g order size | all orders under 1% of the hour; largest 0.34%; $2,000 account keeps the growth |

Official size x1.38: +43.8%/yr, in-bar drop -24.9%, Calmar 2.01, Sharpe 1.73, since 2022 +29.1%/yr.
Longest time under water 754 days.

Mark g's $2,000 account uses the smallest minimum order of four venues ($4.9). On Binance alone (about $98
for BTC) the small account trades differently: it showed +49.7%/yr. That is noise from skipped orders, not a gain.

### Past and plan

Past: +43.8%/yr at the official size. Plan by the Sharpe route of PROTOCOL section 9 (rough, my conversion with
22% yearly volatility): about +16%/yr if this is read as a classical trend rule, about +7%/yr if the score makes
it a rule invented here. Given the audit (score picked from 30, gain mostly one episode) the low end is the
safer one. No clean walk-forward exists for this score, so that route is not computed.

### By calendar year (size 1.0)

| Book | 2020 (3 mo) | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|
| audited entry (primary) | +37.9% | +111.9% | -3.2% | +27.5% | +62.0% | +9.6% |
| final | +17.3% | +63.6% | -3.2% | +24.2% | +62.0% | +9.6% |
| final without the score (score = 1) | +18.3% | +67.2% | -16.1% | +23.7% | +70.1% | +4.7% |
| audited entry without the score | +41.8% | +116.9% | -16.1% | +30.2% | +70.1% | +4.7% |

| Book (whole window) | Growth/yr | Worst in-bar drop | Calmar | Sharpe | Weaker half Calmar | At its own official size |
|---|---|---|---|---|---|---|
| audited entry | +42.5% | -18.3% | 2.61 | 2.06 | 2.22 | x1.38: +61.6%/yr |
| final | +30.9% | -18.3% | 1.90 | 1.74 | 2.14 | x1.38: +43.8%/yr |
| final without the score | +28.1% | -34.7% | 0.81 | 1.24 | 0.71 | x0.69: +19.4%/yr |

**What the score adds with the liquidity rule on:** little growth at the same size (+2.8 points a year) but it
about halves the worst drop (-34.7% to -18.3%). It helped in 2022 and 2025 (and by half a point in 2023) and cost
in 2020, 2021 and 2024. This is the part the audit calls hindsight: the three inputs were picked after seeing 30.

### What each allowed change did on its own

| Change | Growth/yr | Worst in-bar drop | Calmar | Sharpe |
|---|---|---|---|---|
| 1. liquidity rule | 42.5% to 30.9% (-11.6 points) | -18.3% to -18.3% | 2.61 to 1.90 | 2.06 to 1.74 |
| 2. settings exposed for the judge | none | none | none | none |
| 3. deterministic output | none | none | none | none |
| 4. one self-contained file, primary only | none | none | none | none |

Checked: with the liquidity rule switched off, final.py gives the audited entry's weights exactly (largest
difference 0.0). Two runs give the same weights, and a context that ends earlier gives the same earlier rows.

The liquidity rule acts almost only on the first months: SOL is tradable from 2021-04-29, XRP from
2020-11-26, ADA 2021-01-06, BNB 2021-01-08, DOGE 2021-02-12. BTC and ETH always. The money of a coin that is
not tradable stays idle (sharing it out would have been a new rule).

Settings exposed: inputs, look-backs, floor (as audited) and now also the trend means, volatility days and risk
(audited values; the neighbour steps were set once, before the judge ran). The Fed's "not raised" tolerance
(0.125) stays a constant.

### From 2022-01-01 on (size 1.0)

| Book | Growth/yr | Calmar | Sharpe |
|---|---|---|---|
| audited entry | +21.8% | 1.34 | 1.36 |
| final | +20.9% | 1.29 | 1.32 |
| final without the score | +16.6% | 0.58 | 0.82 |

The gap is 0.9 points, all of it SOL in 2023: SOL fell under the floor three times (2022-12-11 to 2023-01-20,
2023-06-04 to 07-20, 2023-09-18 to 10-29). The lab's SOL volume before 2026-05 is the spot market's, which is
smaller than the perpetual's.

### Survivorship check: only the coins already large in 2019-2020 (BTC ETH XRP ADA BNB)

| Version | Growth/yr | Worst in-bar drop | Calmar | Sharpe | Since 2022 |
|---|---|---|---|---|---|
| final, seven coins | +30.9% | -18.3% | 1.90 | 1.74 | +20.9% |
| five coins, money shared among five | +31.8% | -19.4% | 1.64 | 1.66 | +19.7% |
| five coins, same size per coin (SOL and DOGE left out) | +22.6% | -14.3% | 1.58 | 1.67 | +14.1% |

The result does not rest on SOL or DOGE. Note that the official size of the first five-coin version is x1.31
(+42.6%/yr).

### First day the book holds anything

2020-10-01, the first day of the window: 3.2% of the account in BTC, carried from the decision of 2020-09-25.

### Weak points that stay

* The score's three inputs and look-backs were chosen after seeing results; the gain over no score is mostly
  2022-23. The window has about one tightening spell.
* Average money at work is small (17% of the account at size 1.0), so the official size is above 1.
* Before the one run on the sealed year: check that the price and macro packs reach 2026-12-26. A pack that
  stops early would be carried forward silently and freeze the signal (not looked at here: it is sealed).

Scripts: scratch/macro_fed/r2_measure.py (numbers in r2_measure.json), r2_first.py.
