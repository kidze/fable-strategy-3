- **Can one person run it?** Yes, with one small always-on server. No rule needs speed under minutes. But the live bot is not written yet: seven rules, several data feeds, one netted account.
- **Smallest sensible account:** 5,000 dollars on Binance (2,000 is the tested floor). OKX, Bybit and Hyperliquid track from 1,000 or less.
- **Largest:** about 350,000 dollars on Binance (largest past order = 1% of that hour's volume). At today's thinner holiday volume, about 150,000.
- **Do not skip:** a second watcher, outside the bot, that applies the 35% stop and shouts when the bot goes silent. At official size a frozen book could lose 16% within one hour and 18% within three days.
- **NOT checked:** no order was sent and no live bot or test-system run exists; costs in fast markets and in spot books; funding and prices on other venues; the sealed year (not used anywhere here).
- **Read with the report:** this book made only +0.7% in the unseen year (see `REPORT.md`), and the size rule gives the half size (x1.24). The report's verdict is to drop it. This file says how the book would be run, not that it should be run.
- **Checked:** an independent check recomputed the figures below and they match (`research\_execution\CHECK_FINAL.md`). Its corrections to the build instructions (the real weights, the history each rule needs, the bad stretch of ratio data, timed exits, key permissions) are written into this file.

# How to run mix_plan_majors (execution spec, 2026-12-26)

This file is about running the book, not about whether it will make money. Every performance figure is from the
research years, 2020-10-01 to 2025-12-26, on a 5-minute account. Venue facts (minimums, steps, fees, spreads) are
today's, from `data\ext\venues\`. Past growth is not a forecast. The positioning rule holds nothing before 26 June
2022, so the first 21 months show six rules, not seven; growth is very uneven by year (2021 +281%, 2025 +30%).

Words used:
- **Perp** = perpetual future. It can be long or short. It pays or receives **funding** (a fee between longs and
  shorts, every 8 hours on Binance).
- **Gross** = all positions added up, long and short, as a multiple of the account. 1.7 = positions worth 170%.
- **Sizes**: half (x1.24), official (x2.47), large (x3.58). The multiplier is on the whole book.

## 1. What runs when

| Rule (share of risk) | WEIGHT in the book | What it does | Decides (UTC) | Spot or perp | Orders a week, alone |
|---|---|---|---|---|---|
| trend_slow (13.9%) | 0.1443 | slow trend, long or cash | daily 00:05 | spot, 7 coins | 5 |
| intraday_clock (14.4%) | 0.2037 | weekend hold of rising coins | Fri 16:00, 21:00; Sun 12:00, 21:00 | perp, long, 7 | 20 |
| cycle_clock (10.6%) | 0.0742 | halving calendar plus trend | daily 00:00 | spot BTC | 2 |
| positioning (13.6%) | 0.1617 | against the crowd, coin against coin | daily 01:00 | perp, long and short, 7 | 21 |
| volatility (19.7%) | 0.1107 | buys after crashes, holds a day | every hour | BTC spot, 6 perps | 17 |
| carry_funding (13.0%) | 0.1896 | funding and momentum, long and short | daily 01:00 | perp, 7 | 26 |
| intraday_momo (14.8%) | 0.1483 | day breakouts and sharp-fall rebounds | every 5 minutes | perp, long, 7 | 79 |
| **The netted book** | 1.0000 | all of the above in one account | every hour, plus whenever intraday_momo changes | both | **159** |

**The weight is what the bot multiplies each rule's targets by** (the `alloc` values in `books\mix_plan_majors.json`),
then by the size: half 1.2361, official 2.4723, large 3.5777. The share of risk is only a description. A bot that
used the shares of risk as weights would run a different, riskier book (worst past drop 32.7% instead of 25.0% at
the official size).

"Alone" = that rule run by itself at its weight times the official size. Netting cancels opposite orders, so the
book sends fewer than the sum (171).

**Data and where a bot gets it.** Signals must come from the same sources as the backtest, whatever venue trades.

| Rule | Data and history needed | Source |
|---|---|---|
| trend_slow | daily closes from late 2019 (the rule remembers its last order) | BTC: Bitstamp `/api/v2/ohlc/btcusd/?step=86400`. Others: Binance spot `/api/v3/klines` 1h, rolled into UTC days |
| intraday_clock | 1-hour closes, 10 days | Binance `/fapi/v1/klines` |
| cycle_clock | BTC daily from 2011; halving dates | Bitstamp as above; halvings from mempool.space `/api/block-height/<h>` (or typed in) |
| positioning | all-accounts long/short ratio, last snapshot of every hour, 190 days | Binance `/futures/data/globalLongShortAccountRatio`. History: `data.binance.vision/data/futures/um/daily/metrics/` |
| volatility | 1-hour closes, 3 days | Binance `/fapi/v1/klines` |
| carry_funding | daily bars that close at 01:00 (at least 100 days: with 90 the rule gives no target at all), funding (at least 20 days) | Binance `/fapi/v1/klines`, `/fapi/v1/fundingRate` |
| intraday_momo | 5-minute bars, 120 days (the rule builds its daily closes from them; with 14 days it stays flat, 95 days was the least that matched) | Binance `/fapi/v1/klines` |
| every rule except cycle_clock | liquidity rule: 30-day median of daily perp dollars (in at 100 million, out under 50) | Binance `/fapi/v1/klines` 1d |

- The ratio API keeps only about 30 days (from my knowledge of Binance's documents, not checked today). Load the
  history from the archive once, then store every hour yourself.
- positioning at 01:00 uses yesterday's 24 hourly snapshots (the one stamped :55 of each hour).
- **A bad stretch of ratio data:** the lab's data pack marks 27 October to 15 November 2026 as re-stamped by
  Binance, and the rule blanks marked hours. That stretch is inside the 190 days a bot needs today. Blank it the
  same way, or live targets will differ from the lab's (the size of the difference was not measured).
- Before any money: feed the bot exactly this history and check that its targets equal the backtest's, row by row.
- Orders: Binance `POST /fapi/v1/order` (perp), `POST /api/v3/order` (spot), `POST /sapi/v1/asset/transfer` (move
  cash between the two wallets). Spot and transfer names are from my knowledge, not checked today.

**The netting rules the bot must copy** (`lab\book.py`):
1. Keep each rule's latest target. A rule that says nothing keeps its old target.
2. Add them with their WEIGHTS (the table above, not the shares of risk), times the size. Positions are sized on
   the money in both wallets together (futures plus spot).
3. If one rule holds a coin in spot and another is short its perp, cut both by the overlap.
4. Cap gross at 3 (never reached in the research years at any of the three sizes).
5. At every hour and every intraday_momo change, trade each coin to its total if the gap is 0.5% of the account or
   more. A full close always goes. Do not re-trim every 5 minutes: that was not tested.
6. Send each order 5 minutes after the decision, as the backtest does. The book is also trimmed at 00:05 each day,
   with trend_slow.
7. Day one was not tested: taking the full position at once and letting it build as the rules decide are both
   untried. The backtest starts flat and lets the rules build.

## 2. The book at three sizes

| | Half | Official | Large |
|---|---|---|---|
| Past growth a year | +51% | +124% | +209% |
| Worst past drop, in-bar / on 5-minute closes | 12.6% / 11.4% | 25.0% / 22.7% | 35.0% / 32.0% |
| Orders a week | 103 | 159 | 190 |
| Moments a week when orders go out (up to 11 at once) | 48 | 69 | 81 |
| Traded a year, times the account | 58 | 130 | 194 |
| Gross, average / largest | 0.31 / 0.86 | 0.62 / 1.74 | 0.89 / 2.55 |
| Largest single-coin long (BTC) | 0.32 | 0.65 | 0.94 |
| Largest single-coin short (XRP) | 0.13 | 0.27 | 0.39 |
| Largest total short | 0.25 | 0.50 | 0.72 |
| Largest spot holding, all coins | 0.25 | 0.49 | 0.71 |
| Typical order / largest order, share of account | 0.8% / 14% | 1.0% / 28% | 1.2% / 40% |
| Loan needed for spot? | no | no | no |

"In-bar" = longs marked at each bar's low and shorts at its high. Spot never went above the account's own money.

## 3. Smallest account

**Binance, official size**, replayed with today's quantity steps and minimum orders (BTC perp: 98 dollars).

| Account | Growth lost a year, points | Drift from the unrounded book, a year | Orders a week sent | BTC position off target (1 time in 100) |
|---|---|---|---|---|
| 2,000 | 1.4 | 1.0% | 135 | 3.6% of account |
| 5,000 | 0.0 | 0.4% | 149 | 1.4% |
| 10,000 | 0.0 | 0.2% | 155 | 0.7% |
| 25,000 | 0.1 | 0.1% | 158 | 0.5% |

- The book makes +124% a year here, so 1.4 points is small. Rounding alone measured 0.0. The run
  of the minimum order alone did not apply the minimum (a fault in the study's code, found later by the trend
  book's sheet), so only the combined figure, 1.4, counts. Read differences of about 1 point as noise.
- At 1,000 it is no longer clean: 3.5 points lost, drift 1.9%. At half size 1,000 loses 1.0 point, drift 1.7%.
- Why 5,000 and not 2,000: a drawdown shrinks the account, and if BTC's price doubles the smallest step of a BTC
  order doubles in dollars (a 5,000 account would then lose about 1 point a year to rounding instead of 0).

**Other venues, official size** (points of growth lost a year / drift):

| Account | Binance | OKX | Bybit | Hyperliquid |
|---|---|---|---|---|
| 2,000 | 1.4 / 1.0% | 0 / 0.2% | 0 / 0.5% | 0 / 0.2% |
| 5,000 | 0 / 0.4% | 0 / 0.2% | 0 / 0.3% | 0 / 0.1% |
| 10,000 | 0 / 0.2% | 0 / 0.1% | 0 / 0.2% | 0 / 0.1% |
| 25,000 | 0 / 0.1% | 0 / 0.1% | 0 / 0.1% | 0 / 0.0% |
| Smallest that tracks (under 2 points and 2% drift) | **2,000** | **500** (lowest tested) | **1,000** | **1,000** |

A result where rounding happened to help is shown as 0. Other venues are judged on order sizes only. Their prices, funding and volume were not replayed.

**Spot by venue.** Binance, OKX and Bybit list spot for all seven coins. Hyperliquid lists no ADA, DOGE or BNB spot,
and its XRP spot pair showed no volume. It quotes in USDC.

**Running the spot rules on perps instead** (Binance funding, official size):

| Which spot goes to perp | Funding paid, % of account a year | Growth a year | Change, points |
|---|---|---|---|
| none (as designed) | 0 | +123.7% | 0 |
| ADA, DOGE, BNB (the Hyperliquid case) | about 0.2 | +123.8% | 0 (lower fee offsets funding) |
| all except BTC | about 0.7 | +122.5% | -1.2 |
| all seven | 2.6 on average; 0.0 to 6.9 by year, 2021 to 2025 | +119.1% | -4.6 |

## 4. Largest account (Binance, orders since 2022)

| Account at which... | Half | Official | Large |
|---|---|---|---|
| the largest order is 1% of that hour's volume | 660,000 | **360,000** | 250,000 |
| 95% of orders stay under 0.25% of the hour | 1,340,000 | 890,000 | 700,000 |
| same as line 1, using today's average hour | 290,000 | 155,000 | 107,000 |
| same as line 2, using today's average hour | 800,000 | 480,000 | 365,000 |

- The limit is ADA. The largest official-size order against volume: ADA perp, 2024-08-11 01:05.
- "Today" is a holiday Saturday snapshot, probably thinner than usual (not proven).
- Other venues, today's volume, official size (first line / second line): Bybit 36,000 / 74,000; OKX 39,000 /
  88,000; Hyperliquid 11,000 / 14,000.
- An order sent in one 5-minute bar is a much larger share of that bar than of the hour. Above these sizes, split
  orders; section 5 shows 15 minutes costs almost nothing for the whole book.

## 5. Being late

**Whole book, share of growth kept** (every order late by the same time):

| Size | 15 min | 1 hour | 4 hours | 24 hours |
|---|---|---|---|---|
| Half | 99% | 95% | 80% | not run |
| Official | 100% | 94% | 77% | 60% |
| Large | 100% | 93% | 73% | not run |

**Which rule suffers** (official size):

| Rule | Alone: 15 m / 1 h / 4 h | Only this rule late, inside the book: 15 m / 1 h / 4 h |
|---|---|---|
| intraday_momo | 90 / 78 / **50%** | 98 / 95 / **87%** |
| volatility | 107 / 87 / 65% | 101 / 98 / 95% |
| intraday_clock | 99 / 97 / 69% | 100 / 100 / 94% |
| carry_funding | 100 / 100 / 95% | 99 / 99 / 99% |
| positioning | 101 / 103 / 98% | 99 / 100 / 99% |
| trend_slow | 99 / 101 / 98% | 100 / 100 / 100% |
| cycle_clock | 100 / 102 / 102% | 100 / 100 / 101% |

**intraday_momo suffers most.** Above 100% is luck; read it as "no effect". The worst drop barely moves when late.
Ordering at once, instead of 5 minutes after the decision as the backtest does, gave +132% against +124%.

## 6. A frozen bot

Positions are left exactly as they were; funding is counted. Each figure is the worst moment in the research years
(lowest point on the way), as a loss of the account.

| Frozen for | Half | Official | Large |
|---|---|---|---|
| 1 hour, all positions | -7.8% | -16.2% | -23.9% |
| 4 hours, all positions | -8.6% | -17.2% | -24.8% |
| 24 hours, all positions | -8.9% | -18.1% | -25.9% |
| 72 hours, all positions | -9.0% | -18.2% | -26.2% |
| 24 hours, all positions, since 2022 | -7.3% | -14.8% | -21.2% |
| 24 hours, stuck shorts only | -7.8% | -15.3% | -21.7% |
| 72 hours, stuck shorts only | -9.5% | -18.7% | -26.5% |
| 72 hours, one single stuck short | -5.3% | -11.0% | -15.9% |
| 72 hours, all: 1 time in 100 | -4.8% | -9.6% | -13.8% |

- Worst cases at official size: one hour, the crash of 19 May 2021; three days, November 2022 (the FTX week);
  shorts, frozen at the bottom of the 10 October 2025 flash crash (ADA then rose 72% in three days).
- The all-time worst can happen inside one hour, and no watchdog is fast enough for that. Since 2022 the worst
  hour was 7% or less at official size, but the worst three days were still 18%: there a watchdog helps.
- A 23% drawdown plus an 18% freeze goes through the 35% line. So: alert after 15 minutes of silence; if the bot
  is not back within 1 hour, close the perps by hand in the exchange app.

## 7. Margin and liquidation

Cross margin (all futures money backs all futures positions). Spot is assumed paid in full and kept in the spot
wallet. **On cross margin, 5x or 10x does not change where liquidation is.** It only changes how much margin an
order must lock up.

| | Half | Official | Large |
|---|---|---|---|
| Largest perp positions, times equity (in-bar) | 0.68 | 1.42 | 2.11 |
| Most of the account tied up at 5x (spot + margin) | 37% | 71% | **107%** |
| Most tied up at 10x | 31% | 59% | 87% |
| Nearest to liquidation: further move needed, every perp against you at once | 113 to 117% | **36 to 40%** | **12 to 16%** |
| Same, if spot also counted as margin (rough, 5% haircut) | 140 to 144% | 64 to 69% | 41 to 45% |

- The nearest moment at every size: 10 October 2025, 21:50 UTC. This is after a further move of that size on top of
  that bar's worst prices.
- The range is for a maintenance margin of 5% down to 0.5%. Binance's real tiers are not in the venue pack.
- **Large size on 5x: not enough.** On 12-13 and 28-29 February 2024 it needed up to 107% of the account (242
  five-minute marks); Binance could have refused some orders then. Use 10x at the large size. Half and official fit in 5x.
- Exchange gaps, halts and forced deleveraging are not in these numbers.

## 8. The stop: 35% under the highest mark

**How the bot does it.** Run it in a separate process, ideally on a second machine.
1. Every 5 minutes: equity = futures balance with open profit + spot coins at market + spot cash.
2. Keep the highest mark on disk. Correct it for deposits and withdrawals.
3. At 65% of that mark: set HALT, cancel all orders (stop orders too), close every perp with reduce-only market
   orders, sell the spot, check that nothing is left, send one alert. No automatic restart.

In the research years the stop never fired at any size on 5-minute closes (worst 11.4%, 22.7%, 32.0%). At large
size the in-bar low touched 35.0%.

**What would have to be sold**, for an account whose peak was 100,000 (65,000 at the stop). Volume share = the
largest single coin's share of the next hour's Binance volume.

| If the stop had hit at... | Half: dollars / share | Official | Large |
|---|---|---|---|
| deepest drop, 19 May 2021 | 14,000 / 0.01% | 30,000 / 0.03% | 45,000 / 0.05% |
| second deepest, 30 Sep 2023 (quiet hour) | 39,000 / 0.23% | 79,000 / 0.46% | 115,000 / 0.66% |
| largest total position ever | 56,000 / 0.16% (Feb 2024) | 113,000 / under 0.01% (10 Oct 2025) | 166,000 / 0.01% (10 Oct 2025) |
| thinnest hour since 2022 for what was held | share 0.5% | share 1.1% | share 1.6% |

| Equity at exit up to which selling everything stays under 1% of the hour | Half | Official | Large |
|---|---|---|---|
| worst moment since 2022 | 120,000 | 60,000 | 42,000 |
| 99 moments in 100 | 275,000 | 138,000 | 96,000 |
| typical moment | 1,900,000 | 950,000 | 660,000 |

At official size the exit stays small against the market up to 60,000 at any past moment, and up to about 138,000 in
99 moments of 100. Above that, sell over 15 to 60 minutes (not tested against a stop in a falling market).

## 9. Costs: assumed against measured

Fee per fill (market order, lowest tier):

| | Lab assumed | Binance | OKX | Bybit | Hyperliquid |
|---|---|---|---|---|---|
| Perp | 0.050% | 0.050% | 0.050% | **0.055%** | 0.045% |
| Spot | 0.100% | 0.100% | 0.100% | 0.100% | 0.070% |

Slippage per fill (price lost against mid), for this book's own orders:

| Coin | Lab assumed | Binance, 100,000 account | Binance, 1,000,000 | OKX, 1,000,000 | Bybit, 1,000,000 | Hyperliquid, 1,000,000 |
|---|---|---|---|---|---|---|
| BTC | 0.010% | 0.000% | 0.000% | 0.000% | 0.000% | 0.001% |
| ETH | 0.010% | 0.000% | 0.000% | 0.000% | 0.001% | 0.003% |
| SOL | 0.015% | 0.008% | 0.008% | 0.008% | 0.008% | 0.003% |
| XRP | 0.020% | 0.006% | 0.008% | 0.008% | 0.009% | 0.005% |
| ADA | 0.040% | 0.039% | 0.040% | **0.050%** | **0.052%** | 0.031% |
| DOGE | 0.025% | 0.010% | 0.015% | 0.015% | 0.018% | 0.016% |
| BNB | 0.015% | 0.001% | 0.005% | **0.021%** | **0.016%** | **0.018%** |

Growth a year with each venue's own fees and measured slippage (Binance prices and funding throughout):

| Account | Lab | Binance | OKX | Bybit | Hyperliquid |
|---|---|---|---|---|---|
| 100,000 | +123.7% | +126.5% | +126.4% | +125.1% | +129.5% |
| 1,000,000 | +123.7% | +126.1% | +125.0% | +123.8% | +127.9% |

With all costs doubled: +105%. Tripled: +88%. No costs: +144%. Net funding over the whole book is about zero.

**Where the assumption is kind, or unproven:**
- Measured on one quiet holiday Saturday, over a few minutes. momo, volatility and the stop trade in fast markets,
  where spreads are wider. Never measured there.
- Spot books were never measured (spot is 10% of traded dollars; perp slippage was used).
- Bybit's fee is above the lab's. ADA on OKX and Bybit, and BNB on three venues, are dearer at 1,000,000.

## 10. To run it

1. Build the live data feeds; keep your own history (the ratio feed cannot be re-downloaded from the API for long).
2. Run the SAME rule code as the backtest. Check its targets against the backtest row by row before any money.
3. One-way mode, cross margin, 5x (10x for large). Key: trading and transfers between your own wallets, no
   withdrawal, fixed IP. On Binance the wallet transfer is probably a separate permission (not checked), so a
   trade-only key would fail at step 7. Give the watcher its own key.
4. Each cycle: read positions and equity from the exchange; net; reductions first, then increases; market orders.
5. Give every order an id. After a timeout, ask what happened before resending.
6. Stale or missing data: keep positions, open nothing new for that rule, alert. **Timed exits still go out**
   (volatility after 24 hours, intraday_momo at its time limit, the intraday_clock Sunday sale): they need no
   fresh data, and without them a one-day trade becomes an open-ended one.
7. Move cash between futures and spot wallets before a spot buy and after a spot sale.
8. Separate watcher: the 35% stop every 5 minutes, and an alarm after 15 minutes of silence.
9. Run on the exchange's test system first (`demo-fapi.binance.com` is for futures; spot orders and wallet
   transfers probably need another one, not checked), then watch several weekends.
10. Size: the lab's size rule, applied after the unseen year, gives the half size (x1.2361).

---
Method and code: `scratch\execution2\`. The book's targets rebuilt there match the freeze hash. Exchange facts not
in the venue pack (some endpoint names, the 30-day limit) were not re-checked: this work used no network.
