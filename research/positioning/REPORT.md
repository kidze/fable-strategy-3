# Family positioning: who holds what (crowd and flow data)

Research scope only (nothing after 2025-12-26 05:05 UTC). Costs v2, fills 5 minutes after the decision,
funding paid. Decisions daily at 01:00 UTC; metrics known 10 minutes after their hour, klines and premium
1 minute, COT on its release, ETF next day noon, stablecoins two days later.

WINDOWS. Long/short ratios and open interest: from 2021-12 for six of the seven coins, so those books run
2022-01-01 to H (first positions spring 2022; suspect rows of 2022-02-18..05-09 blanked). This is SHORTER than
the lab's usual window: one falling year, three others. Taker flow and premium: 2020-10-01 to H (usual window).

## Entries

| entry | what | base CAGR / drop / Calmar / Sharpe | double cost | 1h late | marks |
|---|---|---|---|---|---|
| final.py | fade the all-account crowd, coin against coin, market-neutral, 2022- | +41.1 / -19.9 / 2.07 / 1.74 | +34.7 / -22.2 / 1.57 / 1.52 | +42.7 / -19.5 / 2.19 / 1.80 | abcdefg |
| alt1.py | follow taker buy share + perp premium, each coin long/short, 2020-10- | +25.7 / -22.4 / 1.14 / 1.21 | +20.8 / -23.6 / 0.88 / 1.02 | +23.3 / -24.2 / 0.96 / 1.11 | abcdefg |

Official size (25% worst in-bar drop): final x1.19 = +49.8%/yr (Sharpe 1.74); alt1 x1.11 = +28.7%/yr
(Sharpe 1.21; since 2022 +22.3%/yr). Daily correlation of the two: 0.22.
PLAN (PROTOCOL section 9: the lower of the walk-forward pick and Sharpe x factor, at the official size):
final +17.9%/yr (factor 0.45, published crowd-positioning rule; walk-forward side +53%);
alt1 +4.4%/yr (factor 0.25 because the premium direction was settled here; walk-forward side +28%).

## Ideas, in the order tried (each beside its PRICE TWIN: the same formula on price)

Sharpe figures are the median of all variants of the stated direction (not the best cell).

| idea | variants per book | crowd / twin | walk-forward Sharpe | verdict |
|---|---|---|---|---|
| taker share, follow (7 coins / BTC / XS) | 30 | 0.23/0.24, 0.62/0.04, 0.31/0.96 | 0.21, 0.53, -0.34 | weak alone; BTC and time-series only |
| premium, follow (7 / BTC / XS) | 30 | 0.64/0.24, -0.14/0.04, -0.82/0.96 | 0.42, -0.09, -0.47 | time-series only |
| all-account ratio level, FADE (7 / BTC / XS) | 24 | 1.13/-0.41, 0.59/-0.35, 1.66/-1.50 | 1.10, 0.58, 1.70 | STRONG, all variants positive on 7 and XS |
| top-account ratio level, fade | 24 | 0.85/-0.41, 0.87/-0.35, 1.00/-1.50 | 0.63, 0.51, 1.03 | a weaker copy of the all-account ratio |
| top-position ratio level | 24 | 0.20 follow, 0.33 XS fade | -0.63, -0.81, 0.54 | nothing reliable |
| all-account ratio change, fade | 30 | 0.99/-0.63, XS 1.03/-2.14 | 0.33, 1.06 | same effect, weaker than the level |
| open-interest change (7 / BTC / XS) | 30 | negative both ways | -0.44, -0.60, -1.06 | NOTHING |
| price move times OI growth | 30 | 0.29/1.13 (worse than price alone) | 0.63, -0.07, -0.06 | NOTHING beyond price |
| Coinbase premium, follow | 30 | 0.34/-0.11, BTC 0.40/0.04 | -0.36, -0.08 | too weak |
| Korea premium | 30 | about zero both ways | -0.71, -0.36 | NOTHING |
| USDT+USDC supply growth | 30 | 0.36/-0.11, BTC 0.00 | -0.44, -0.53 | NOTHING |
| CFTC asset managers / leveraged funds | 30 | -0.39..+0.57, twin often better | -0.40..+0.33 | NOTHING |
| spot ETF flows (2024-03 on) | 30 | negative | no full year before a pick | NOTHING (too short) |
| raw ratio LEVEL faded (no z-score) | 1 | -0.08; average net -51% of account, R2 0.86 on market | - | a short position |
| flow ensemble (taker/premium mix x window set x direction) | 30 | follow 0.82, fade -1.12 | 1.09 (picks 50/50 every year) | the basis of alt1 |

Ledger: 75 sweeps, about 2,050 variants, all with curves (research/positioning/sweeps). The walk-forward of the
ratio sweeps covers 2024-2025 ONLY (they need one full year of past data and start in 2022).

## Two claims from the owner's earlier work, tested

1. "Fading the crowd on majors is mostly a short position." TRUE for the raw level (retail is nearly always net long:
   fading the level is 51% net short and 86% explained by the market). FALSE for the z-scored ratio: average net
   0.00 (XS by construction, -0.02 time-series); in the time-series book the LONG side made the money.
2. "The top-trader ratio adds nothing." CONFIRMED. Regressed on the all-account book: top accounts alpha t -0.3
   (time-series) / -1.2 (XS), top positions -1.2 / +1.0; mixing either in lowers the XS Sharpe (1.74 to 1.63 and
   1.28); "crowd minus top positions" is worse (0.77).

## final.py: the evidence

Rule: per coin, z-score of the log all-account long/short ratio, averaged over smoothing 1/3/7 days and history
30/90/180 days (an average, not a pick); rank the seven; long the least-long crowd, short the most-long;
gross 1; hold the mean of the last 3 daily books.
- Price twin (same formula on log price): Sharpe -1.26; mirrored (i.e. momentum) +0.99, correlation with the
  entry 0.49. The entry keeps an alpha t-stat of +2.9 beyond that mirror and +2.7 beyond 19 price books
  (momentum 1-90 days, twin, BTC, equal weight). Crowd z with price's z regressed out per coin still Sharpe 1.76.
  HONEST: the walk-forward pick among the price-momentum twins (2024-25) is 1.53 against 1.70 for the crowd.
- Beyond funding carry and momentum rank books: alpha t +2.7. Daily correlation with the lab's finals: xsection
  0.35, carry_funding 0.27, intraday_momo 0.18, others 0.11 or less; alpha beyond all of them t +2.1 (hold 1).
- Placebo through the same book: another coin's ratio (six rotations) Sharpe -1.56..+0.04; the coin's own ratio
  90/180/270/365 days stale +0.65, +0.33, -0.26, -0.69.
- Years at official size: 2022 +37, 2023 +23, 2024 +76, 2025 +69. Halves Calmar 1.24 / 3.25. Without the best
  year +35%/yr. Every coin contributed; leaving any one out keeps Sharpe 1.58..1.94 (hold 1 version).
- Decision hour 01/05/09/13/17/21 UTC: Sharpe 1.61..1.75. Ratio one day older: about 1.4-1.5 (neighbours).
- Neighbours: 8/8 grow, middle Calmar 2.06. $2,000 account: keeps about all (Binance minimums 94%).
- Nine coins (adding HYPE, FARTCOIN) from 2025-03: Sharpe 2.00 against 2.27 for the seven (short, not evidence).
- On HYPE and FARTCOIN ALONE (time-series form, 2025 only): -0.50 and +0.68 (twins -0.15, +0.16). Inconclusive.
- BTC alone 2020-10..2021-12, a stretch no multi-coin sweep used: Sharpe 0.48; 2022-25: 0.65.
- DISCLOSED CHANGE: the first judged version held one daily book (+51.2 / -18.8 / 2.73 / 1.92) and failed mark g
  only: 3 ADA orders of about 5,400 above 1% of the hour (worst 1.76%, 24 December 2022). Averaging 3 daily books
  fixes it (worst 0.91%, a narrow pass) and LOWERS the score. hold 1..7: Sharpe 1.92, 1.81, 1.74, 1.74, 1.75, 1.65.
- Stress: largest single-coin weight at official size 0.30 (long or short): that short doubling in a day costs 30%
  of the account, more than the 25% the size is built on.

## alt1.py: follow the flow

Rule: z of the N-day mean (N 1/3/7/14) of the taker-buy share and of the premium index, against 30/90/180 days,
all averaged; position = that score, at most 1/7 of the account per coin.
- Price twin (same formula on returns): Sharpe 0.08. Alpha beyond funding-follow and momentum books: t +3.6.
- Halves Sharpe 1.18 / 1.24; years 2020 -5, 2021 +67, 2022 +4, 2023 +10, 2024 +50, 2025 +21 (size 1).
- Long side Sharpe 1.46, short side 0.13 (net exposure 0.00 on average). Leave one coin out: 0.93..1.32 (DOGE).
- Decision hour: Sharpe 0.87..1.36; 01:00 is on the good side of that (middle about 1.07). Expect the middle.
- Neither half is strong alone (taker 0.42, premium 0.63 on the seven); premium on BTC alone LOSES. The sum is
  what works, and "follow the premium" was chosen after seeing that "fade" loses. Treat as weaker than final.

## Why it should keep working

final: account-count ratios measure where the many small accounts stand. They buy what falls and sell what
rises for their coin; whoever takes the other side is paid for carrying the trend they lean against. Retail
behaviour of this kind has been stable for years in other markets. What would break it: Binance changing how
the ratio is built or ending it, the figure becoming gamed (many tiny accounts), or enough money trading it
that the adjustment happens within hours (it now takes days: a day-old figure still works).
alt1: large buyers take liquidity over several days and the perpetual trades rich while demand is unmet.

## Weak points

- About 3.6 years of positions for final, on seven of today's survivors. Only a ranking of 7, so single-coin risk.
- The metrics are a re-uploaded archive, not first prints (the audit found 0.04% of values changed against an
  older copy; publication delay of old rows cannot be verified). A live log of the API should be compared.
- The all-account ratio was preferred to the two top-trader ratios with the whole window in view (it is also the
  plain "crowd" figure); ensemble windows were fixed round numbers, but sweeps of the same data existed first.
- Price momentum across the same seven coins did well in the same years; about half the entry moves with it.
- Turnover: final about 70 times the account a year; costs take about 12% of the price profit (size 1), and
  double costs lower growth from +41 to +35%.

## What I would test next

1. BREADTH, the decisive test: the same metrics archive exists for every Binance perpetual since 2021-12
   (data.binance.vision .../metrics/<SYMBOL>/). Download it for the wide universe and run final.py's rule,
   unchanged, on coins it has never seen, delisted ones included. The wide store has no ratios today.
2. Record the live ratio from the REST API daily and compare with the archive (first prints).
3. The same rule on another exchange's account ratio (Bybit, OKX) as an independent measurement.
4. A taker-flow transfer test on wide-universe klines (taker columns are not in the wide store).
