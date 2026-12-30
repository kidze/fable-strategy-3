# Can these books be run through exchange APIs? (execution spec, 2026-12-26)

Short answer: yes, all of them, by one person with a small server. None needs speed below minutes. The hard
parts are not order entry. They are (1) a bot that stops while it holds shorts, (2) data feeds with their own
publication rules, (3) keeping seven rules' targets right in one account.

This is about execution only. It says nothing about whether a rule will make money.

Checked independently the same day: corrections are listed in `CHECK.md` beside this file. A claim marked
**[unsourced]** or **[untested]** has nothing behind it in the pack, the pages read or a replay.

## 0. Basis and limits

- Books: `scratch\_main\books_trial\*.json` (the TRIAL freeze, made 07:39 UTC). Sizes can still change.
- Window: research years, 2020-10-01 to 2025-12-26, 5-minute account (`lab\engine.py`). Sealed year not opened.
- "Pack" = `data\ext\venues\` (live order books, 12 snapshots over about 4 minutes, Saturday 05:24 UTC).
- "Replay" = my scripts in `scratch\execution\` (`analyze.py`, `extra.py`, `cap_today.py`). With no rounding
  the replay equals the engine exactly (difference 0.0 on every book).
- `lab\marks.py` `small_run` does NOT round to the venue's step. It only raises the minimum order to the
  largest venue minimum / 2,000. Section 3 therefore uses my replay, not the judge's small-account figure.
- Exchange facts are today's. Old years are replayed with today's minimums and costs.

## 1. Venues

### 1a. What each offers (source: pack `venues.json`, plus the pages linked)

| | Binance USDT-M | Bybit linear | OKX swaps | Hyperliquid |
|---|---|---|---|---|
| Taker / maker, perps, bps (lowest tier) | 5 / 2 | 5.5 / 2 | 5 / 2 | 4.5 / 1.5 |
| Taker / maker, spot, bps | 10 / 10 | 10 / 10 | 10 / 8 | 7 / 4 |
| Funding every | 8 h (HYPE, FARTCOIN 4 h) | 8 h (FARTCOIN 4 h) | 8 h (FARTCOIN 4 h) | 1 h |
| Max leverage BTC/ETH/SOL/XRP/ADA/DOGE/BNB | 150/150/100/100/75/75/75 | 150/150/100/100/75/75/75 | 100/100/100/100/50/50/50 | 40/25/20/20/10/10/10 |
| Market order | `MARKET` | `Market` (IOC with slippage guard) | `market` | none: IOC limit through the book |
| Post-only | `GTX` | `PostOnly` | `post_only` | `Alo` |
| Immediate-or-cancel | `IOC` [1] | yes (in pack for market) | not in the pack | `Ioc` |
| Reduce-only | `reduceOnly` | `reduceOnly` | `reduceOnly` (net mode) | `r=true` |
| Stop-market | `STOP_MARKET` on `/fapi/v1/algoOrder` | trigger order | `order-algo` | trigger `isMarket` |
| One-way mode | `positionSide=BOTH` default [1] | `/v5/position/switch-mode`, mode 0 [2] | net mode | positions are net **[unsourced]** |
| Cross margin | yes (Multi-Assets mode is cross only [3]) | not in the pack | not in the pack | default [4] |
| Rate limits | 2,400 weight/min per IP; 300 orders/10 s, 1,200/min | 600 req/5 s per IP; 10 orders/s | 60 orders/2 s per instrument | 1,200 weight/min; 1 action per 1 USDC traded + 10,000 buffer |
| Penalty | 429 back off; 418 IP ban 2 min to 3 days | 403, wait 10 min | not in the pack | then 1 action per 10 s |
| Spot for the seven majors | yes | yes | yes | no ADA, DOGE, BNB; quote is USDC |

### 1b. Market data

| Need | Binance | Bybit | OKX | Hyperliquid |
|---|---|---|---|---|
| 5-min and 1-h candles | `/fapi/v1/klines`, max 1,500 rows, weight 1 to 10 [5] | `/v5/market/kline`, max 1,000 [6] | "Candlesticks" [7] (path not read) | `candleSnapshot`, only the latest 5,000 candles [8] |
| Funding, mark price | `/fapi/v1/premiumIndex`, weight 1 per coin, 10 for all [9] | mark-kline and funding-history endpoints [6] | "Get funding rate", "Get mark price" [7] | hourly, oracle price x rate [10] |

Take signals from the SAME sources as the backtest, whatever venue trades:

- Binance USDT-M perpetual data: found_trend, xsection, carry_funding, intraday_momo, intraday_clock,
  volatility, events, and the liquidity rule (perpetual dollar volume).
- NOT Binance perpetual: trend_slow, macro_fed, cycle_value, cycle_clock and base_btc_200d read long daily
  candles (`lab\longhist.py`): BTC from **Bitstamp** BTC/USD daily, the other six from Binance **spot**
  hourly bars rolled up to days. cycle_value also needs Coin Metrics, macro_fed also FRED/ALFRED.
  The mix needs all of these.

Trading elsewhere also changes the funding paid; that is not tested.
Hyperliquid's 5,000 candles are only 17 days of 5-minute bars.

### 1c. Smallest order in dollars (quantity step in coins), perps, pack prices

| Coin (price) | Binance | Bybit | OKX | Hyperliquid |
|---|---|---|---|---|
| BTC (48,959) | 97.9 (0.001) | 49.0 (0.001) | 4.9 (0.0001) | 10.3 (0.00001) |
| ETH (1,559) | 20.3 (0.001) | 15.6 (0.01) | 1.6 (0.001) | 10.1 (0.0001) |
| SOL (59.8) | 5.4 (0.01) | 6.0 (0.1) | 0.6 (0.01) | 10.2 (0.01) |
| XRP (0.80) | 5.0 (0.1) | 5.0 (0.1) | 0.8 (1) | 10.4 (1) |
| ADA (0.127) | 5.1 (1) | 5.1 (1) | 1.3 (10) | 10.1 (1) |
| DOGE (0.049) | 5.0 (1) | 5.0 (1) | 0.5 (10) | 10.0 (1) |
| BNB (462) | 9.2 (0.01) | 9.2 (0.01) | 4.6 (0.01) | 10.1 (0.001) |

Spot minimums are about 5 dollars on Binance and Bybit, under 1.3 on OKX, 10 on Hyperliquid (pack).
Binance exempts reduce-only orders from the minimum notional (error -4164, [11]); the replay does not use this.

## 2. Order flow per book at its trial size (replay)

"Moments" = times a week the account sends anything. Order sizes are shares of the account.

| Book (size x) | Perp/spot, coins | Decides every | Orders / moments per week | Order p50 / p90 / max % | Gross avg / max | Order hours UTC, days |
|---|---|---|---|---|---|---|
| found_trend 1.54 | perp, 7 | *private* | 51 / 19 | 1.3 / 4.5 / 29 | 0.34 / 1.67 | *private* |
| trend_slow 1.04 | spot, 7 | day | 9 / 4 | 1.2 / 2.5 / 13 | 0.23 / 0.91 | 00; all days |
| macro_fed 1.38 | perp, 7 | day | 10 / 4 | 2.4 / 8.4 / 20 | 0.24 / 1.34 | 00; fewer Sun, Mon |
| xsection 1.76 | perp, 7 | 4 h | 166 / 40 | 1.0 / 1.9 / 15 | 0.98 / 1.86 | 00,04,08,12,16,20 evenly |
| carry_funding 1.46 | perp, 7 | day | 39 / 7 | 2.1 / 5.3 / 21 | 0.86 / 2.28 | 01; all days |
| intraday_momo 1.00 | perp, 7 | 5 min | 114 / 64 | 1.7 / 5.6 / 21 | 0.14 / 2.16 | 12-16 most; fewer weekends |
| intraday_clock 1.41 | perp, 7 | Fri, Sun | 20 / 4 | 6.7 / 10.1 / 21 | 0.18 / 1.44 | Fri 16, 21; Sun 12, 21 |
| volatility 0.56 | BTC spot + 6 perps | 1 h | 17 / 7 | 1.4 / 2.7 / 8 | 0.03 / 0.59 | any hour (after crashes) |
| events 1.37 | perp, BTC ETH | FOMC days | 2 / 1 | 23 / 23 / 38 | 0.07 / 1.63 | 18-20; Wed, then Fri-Sun exits |
| cycle_value 0.61 | BTC spot | day | 2 / 2 | 0.8 / 1.6 / 5 | 0.28 / 0.50 | 00 |
| cycle_clock 0.70 | BTC spot | day | 2 / 2 | 15 / 35 / 105 | 0.40 / 1.05 | 00 |
| mix 2.52 | 7 perps + BTC spot | 5 min | 176 / 85 | 0.9 / 2.9 / 29 | 0.50 / 1.87 | 00, 08, 12, 16, 21 peaks |
| base_trend | 7 | - | 12 / - | - | - | baseline |
| base_btc_200d 0.22 | BTC spot | day | 1.3 / 1.3 | 0.8 / 22 / 22 | 0.14 / 0.25 | 00 |

No more than 8 orders go out at one moment. Leverage: no book passes 2.3x, so an exchange setting of 5x per
coin, cross, is enough.

### How late may an order be? Share of growth kept (%)

"Judge" = `results\marks\*.json` (at scale 1). The rest is my replay at the trial size, every order late.

| Book | Judge 15 m | Judge 1 h | 15 m | 1 h | 4 h | 24 h | Worst drop when 24 h late |
|---|---|---|---|---|---|---|---|
| found_trend | 101 | 97 | 102 | 97 | 93 | 85 | -32 |
| trend_slow | 100 | 102 | 99 | 102 | 100 | 105 | -26 |
| macro_fed | 99 | 99 | 99 | 99 | 102 | 101 | -26 |
| xsection | 99 | 103 | 99 | 102 | 96 | 76 | -29 |
| carry_funding | 100 | 99 | 101 | 99 | 96 | 80 | -30 |
| intraday_momo | 90 | 74 | 90 | 74 | 44 | 58 | -27 |
| intraday_clock | 99 | 97 | 99 | 97 | 66 | 11 | -43 |
| volatility | 109 | 86 | 108 | 87 | 64 | 13 | -27 |
| events | 103 | 95 | 103 | 95 | 73 | 57 | -19 |
| cycle_value | 100 | 100 | 100 | 100 | 99 | 100 | -25 |
| cycle_clock | 110 | 103 | 101 | 102 | 103 | 107 | -23 |
| mix | - | - | 100 | 90 | 71 | 54 | -24 |

Above 100 means lateness happened to help; read it as "no effect".

## 3. Small accounts (replay with step and minimum order)

The account is held at a fixed size for rounding (an account of that size today). Each cell:
growth kept % / share of order attempts rejected %. A rejected order is retried at the next decision.

| Book | Binance 2k | Binance 10k | Binance 100k | OKX 2k | OKX 10k | OKX 100k | Smallest account, Binance |
|---|---|---|---|---|---|---|---|
| found_trend | 100/30 | 100/4 | 100/0 | 100/0 | 100/0 | 100/0 | 1,000 |
| trend_slow | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| macro_fed | 101/25 | 100/2 | 100/0 | 100/0 | 100/0 | 100/0 | 1,000 |
| xsection | 100/22 | 100/4 | 100/0 | 100/0 | 100/0 | 100/0 | 2,000 |
| carry_funding | 101/12 | 100/1 | 100/0 | 100/0 | 100/0 | 100/0 | 2,000 |
| intraday_momo | 101/12 | 100/1 | 100/0 | 100/0 | 100/0 | 100/0 | 1,000 |
| intraday_clock | 100/3 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| volatility | 99/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| events | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| cycle_value | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| cycle_clock | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |
| mix | 100/58 | 100/14 | 100/0 | 100/0 | 100/0 | 100/0 | 2,000 |
| base_trend | 106/35 | 100/4 | 100/0 | 100/0 | 100/0 | 100/0 | 2,000 |
| base_btc_200d | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 100/0 | 500 or less |

- **No book is impossible at 2,000.** "Smallest account" = the smallest tested size (500 is the floor tested)
  from which the daily returns stay within 2% a year (tracking error) of the unrounded book and growth within 10%.
- At 2,000 on Binance the tracking error is about 1% a year (mix, xsection, carry); at 500 it is about 4%.
- The rejected mix orders at 2,000 are all BTC and ETH perpetual orders of up to 3.7% of the account (half are
  under 1.1%). The position is NOT always reached: after a decision BTC can sit up to 3.5% of the account away
  from its target (99th percentile; other coins 0.5-0.9%). Growth and tracking error barely move.
- OKX has the smallest minimums: every book is within 0.5% tracking error at 500.
- Hyperliquid (10-dollar minimum) is fine from 2,000-3,000, but trend_slow cannot run there as written
  (no ADA, DOGE, BNB spot).
- A coin's price doubling doubles its minimum, and a 25% drawdown shrinks the account: keep some margin
  over the figures above.

## 4. Costs

### 4a. Slippage per side, bps against mid, weighted by each book's own orders (fees not included)

| Book | Lab assumes | Binance 100k | Binance 1M | OKX 1M | Bybit 1M | Hyperliquid 1M |
|---|---|---|---|---|---|---|
| found_trend | 1.76 | 0.75 | 1.09 | 1.66 | 1.60 | 1.23 |
| trend_slow (spot, perp books used) | 1.73 | 0.69 | 0.85 | 1.25 | 1.19 | 0.97 |
| macro_fed | 1.77 | 0.77 | 1.47 | 2.43 | 2.23 | 1.69 |
| xsection | 1.98 | 1.00 | 1.10 | 1.36 | 1.38 | 1.02 |
| carry_funding | 1.92 | 0.93 | 1.40 | 2.15 | 2.08 | 1.56 |
| intraday_momo | 1.74 | 0.72 | 1.11 | 1.80 | 1.69 | 1.33 |
| intraday_clock | 1.88 | 0.89 | 1.91 | 3.00 | 2.85 | 2.12 |
| volatility | 2.02 | 1.04 | 1.20 | 1.58 | 1.62 | 1.19 |
| events | 1.00 | 0.02 | 0.17 | 0.07 | 0.54 | 0.29 |
| cycle_value / cycle_clock | 1.00 | 0.01 | 0.01-0.08 | 0.01 | 0.01-0.06 | 0.10-0.21 |
| mix | 1.73 | 0.72 | 0.84 | 1.15 | 1.16 | 0.91 |

Source: pack `cost_table.parquet` (1k to 250k, interpolated; above 250k extrapolated by square root: 68% of
cycle_clock's and 3.5% of events' traded dollars at 1M).

- **Too harsh:** BTC (1 assumed, 0.01 measured), ETH (1 vs 0.03-0.11), DOGE (2.5 vs 1.0 at 100k). On average
  the assumption is about 1 bps too high at 100k on Binance.
- **About right:** ADA (4 vs 3.9; its price step alone is 7.85 bps).
- **Too kind, or not known:** intraday_clock, macro_fed and carry_funding at 1M on OKX/Bybit, intraday_clock
  also on Hyperliquid at 1M (and ADA up to 5.7 on Binance, about 9 on OKX/Bybit, at 1M in intraday_clock); the books were measured on a quiet Saturday, while volatility, momo and events trade in fast markets;
  spot books were never measured; Bybit's taker fee is 5.5, not 5. A measurement over several weeks,
  including a sharp fall and an FOMC statement, is still missing.

### 4b. What costs and funding do to growth (% a year, replay)

| Book | Growth | If all costs were 0 | At double cost | Without funding | Turnover, x account a year | Maker fee saving, 3 bps* |
|---|---|---|---|---|---|---|
| found_trend | 55.4 | 61.4 | 49.7 | 62.3 | 62 | 1.8 |
| trend_slow | 41.2 | 42.3 | 40.1 | 41.2 | 7 | 0 (Binance spot fee: maker = taker) |
| macro_fed | 47.5 | 49.3 | 45.7 | 54.9 | 21 | 0.6 |
| xsection | 74.5 | 87.2 | 62.8 | 63.6 | 103 | 3.1 |
| carry_funding | 40.8 | 46.2 | 35.7 | 34.3 | 59 | 1.8 |
| intraday_momo | 61.6 | 78.4 | 46.3 | 65.0 | 152 | 4.6 |
| intraday_clock | 39.7 | 46.5 | 33.2 | 43.5 | 71 | 2.1 |
| volatility | 18.4 | 19.8 | 17.0 | 18.1 | 15 | 0.4 |
| events | 25.5 | 27.0 | 24.0 | 26.1 | 20 | 0.6 |
| cycle_value | 26.1 | 26.2 | 25.9 | 26.1 | 1 | 0 |
| cycle_clock | 47.3 | 50.4 | 44.2 | 47.3 | 22 | 0 (spot) |
| mix | 145.4 | 168.3 | 124.4 | 149.4 | 135 | about 4 |

\* **[untested]** Points of account a year: turnover x 3 bps, the Binance perpetual FEE difference (5 - 2) only,
if every order rests and fills. It is not an upper bound: a filled resting order would also not pay the
slippage the lab charges (1-4 bps). Against it, a resting order misses fills exactly when price runs away.
Funding: the long books pay it (found_trend 7 points, macro_fed 7); xsection (+11) and carry (+6) earn it.
These growth figures are past results on the research years, not a forecast.

## 5. Capacity: account size at which the largest order is 1% of an hour's traded dollars

| Book | Binance, hours since 2022 (largest order) | same, 99th-percentile order | Today's average hour: Binance | Bybit | OKX | Limiting coin |
|---|---|---|---|---|---|---|
| found_trend | 296k | 1.4M | 291k | 30k | 39k | BNB / ADA |
| trend_slow (spot) | 222k | 692k | 86k | 12k | 16k | ADA, DOGE spot |
| macro_fed | 290k | 778k | 243k | 45k | 57k | ADA |
| xsection | 530k | 2.3M | 395k | 98k | 95k | ADA |
| carry_funding | 220k (4k over all years: one thin DOGE hour) | 720k | 243k | 43k | 55k | DOGE / ADA |
| intraday_momo | 452k | 1.9M | 276k | 50k | 64k | BNB / ADA |
| intraday_clock | 131k | 373k | 301k | 75k | 72k | ADA |
| volatility | 880k | 2.6M | 586k | 110k | 141k | DOGE / ADA |
| events | 1.5M | 1.6M | 8.8M | 2.0M | 7.0M | ETH |
| cycle_value | 17M | 23M | 11M | 8M | 5M | BTC spot |
| cycle_clock | 263k | 425k | 495k | 369k | 243k | BTC spot |
| mix | 351k | 2.2M | 400k | 92k | 96k | ADA |

- "Today" = pack 24-hour volume / 24, a holiday Saturday snapshot: likely on the low side **[untested]**.
- An order sent in one 5-minute bar is a much bigger share of that bar than of the hour (about 12x on average).
- Above these sizes, split large orders over 15-60 minutes (section 2 says which books can afford it).
  On Binance, size is not a constraint under about 85k (the lowest figure is trend_slow today, 86k spot). On
  Bybit and OKX several books reach the 1% line between 12k and 100k.

## 6. Margin, liquidation and borrowing

Maintenance margin rates are not in the pack. Binance's tier table did not render
(formula only: notional x rate - amount, [12]). Hyperliquid: half of the initial margin at maximum
leverage [4], so 1.25% BTC to 5% ADA/DOGE/BNB. I ran 0.5%, 1%, 2.5% and 5% for every coin.

**Mix (size 2.52), replay at each bar's worst price:**

| | Value |
|---|---|
| Largest gross (marked at closes) | 1.87 |
| Largest perpetual notional / equity inside a bar | 1.61 |
| Largest spot holding | 0.31 |
| Worst day: 2022-11-10, close to close / low point against the prior close | -9.1% / -10.5% |
| Perp notional that day, at most | 0.68 |
| Move against ALL perps at once that would liquidate, worst day | over 120% |
| Same, closest moment in five years (spot kept in its own wallet) | 41% (5% maintenance) to 45% (0.5%) |
| Maintenance margin / collateral, highest | 2.2% at 1%, 11% at 5% |

So exchange liquidation was far away while the bot was running. Other books: closest moment 39% (carry, 5%
maintenance), 41% (momo), 48% (xsection). This is at 5-minute marks and says nothing about a gap in a halted
market or auto-deleveraging.

**Which account.** A plain account is enough: spot in the spot wallet, the rest (at least 69% of equity for
the mix) in the USDT futures wallet, cross margin. The bot must move USDT between the two wallets before a
spot buy and after a spot sale (the lab has one pool of cash). A unified account is optional: Binance Multi-Assets mode
takes BTC as futures collateral with a 5% haircut [3]; Portfolio Margin pools the Cross Margin, USDT-M and
COIN-M wallets, not the spot wallet [13] (a 100,000 USDT minimum is reported by a secondary source only;
not confirmed). Unified mode lets a futures
loss sell the spot, so it adds a path this backtest does not model.

**Borrowing.** Spot above 1.0x of the account needs a loan. The account engine does NOT charge for it; the
lab's final reports subtract 10% a year on the excess (PROTOCOL, Additions), and the growth figures in this
file do not. A live borrow rate is not in the pack and I could not read one. At trial sizes only
cycle_clock goes above (1.05x): simply cap spot at 1.0. At the 35% size (x1.45) trend_slow would too (target up to 1.16x, holding up to 1.21x).

## 7. Run-book

### 7a. Schedule and data

| Book | Decision time, UTC | Backtest fills at | Data to pull (history needed) |
|---|---|---|---|
| trend_slow | 00:05 | 00:10 | daily closes (BTC Bitstamp, others Binance spot), 300 days, and the band's last-order state (recompute from 2020-09) |
| found_trend | *(rule private)* | | |
| xsection | every 4 h :00 | :05 | 4-h and daily closes (90 days), funding (30 days) |
| carry_funding | 01:00 | 01:05 | daily bars that close at 01:00, funding (14 days), 60 days of closes |
| macro_fed | 00:05 | 00:10 | daily closes as trend_slow (100 days); FRED/ALFRED DFF, WALCL, WTREGEN, RRPONTSYD, M2SL (`data\ext\macro\MANIFEST.json`) |
| intraday_momo | the 5-min bar closes its rule emits (most at :00 and :30) | 5 min later | 5-min bars (14 sessions; 50-day mean and 90-day volatility from daily) |
| intraday_clock | Fri 16:00, 21:00; Sun 12:00, 21:00 | 5 min later | 1-h closes, 9 days (Sunday's orders use signals read on Friday with a 7-day look-back) |
| volatility | hourly :00 | :05 | 1-h closes, 2-3 days |
| events | 15, 30, 60 min after each FOMC statement; exits after 48-96 h | 5 min later | Fed calendar, 5-min closes |
| cycle_value | 00:05 | 00:10 | Coin Metrics community daily (MVRV, price, issuance), Bitstamp BTC daily; the full history (percentiles and ratchet run from 2010-08) |
| cycle_clock | 00:00 | 00:05 | Bitstamp BTC daily from 2011, halving dates |
| mix | every decision time of any of its seven parts (about 208 a week) | 5 min later | the union of its seven parts |
| all | every run | - | Binance perpetual 30-day median daily volume (liquidity rule; 100M in, 50M out, so it has a state) |

Publication times the backtest used: Coin Metrics day D counts from D+1 **12:00** UTC (or its later completion
stamp), although it normally completes D+1 01:30-05:00; FRED series count from the rules in the macro
MANIFEST (DFF, RRPONTSYD next business day 23:00; H.4.1 series Friday 00:00; M2SL the day after release).

API load is tiny: seven klines calls of under 100 rows plus one all-coin premium-index call is 17 weight
against 2,400 a minute (24 with up to 500 rows; history must be kept locally, not re-pulled each time).

### 7b. The loop (the same for every book)

1. After the bar closes (+10-30 s), fetch data. If the last bar is missing or stale, do nothing and alert.
   (Ordering right away fills up to 5 minutes EARLIER than the backtest: see 7e.)
2. Compute targets with the SAME strategy code as the backtest. Outside data only if published by then.
3. Single book: act only at the times the rule emits a row; a missing target means leave that coin alone.
   Mix: act only at a decision time of some part; keep each part's standing target (the liquidity rule is
   already inside each part), add them with their shares, net spot against a short perp (`lab\book.py`),
   cap gross at 3.
4. Read positions and equity FROM THE EXCHANGE (never from the bot's own ledger).
5. Difference = target x equity - position. Skip under 0.5% of equity (a full close always goes). Round
   to the step; skip under the venue minimum.
6. Send reductions first (reduce-only), then increases. Give each order a client id built from book, decision
   time and coin. Binance keeps that id unique only among OPEN orders [1], so also check before resending.
7. Timeout or 503 "unknown": QUERY the order, never resend blind [11][14].
8. Partial fill: re-read the position, send only the rest, at most 3 tries, then leave it to the next
   decision and alert. A clear failure (-1008, "Service Unavailable"): back off 0.2, 0.4, 0.8 s [14].
9. Compare positions with targets every 5 minutes for ALERTS only; send nothing between decision times except
   the retries of step 8 (re-trimming price drift every 5 minutes is a different book: see 7e). Write one line
   per action.

### 7c. Order type per book

| Books | Order | Why |
|---|---|---|
| intraday_momo, volatility | market (or IOC with a price limit) at once | momo loses a quarter of growth 1 h late; volatility trades in crashes |
| events, intraday_clock | market, within 15 min | few, large orders |
| found_trend, xsection, carry | post-only for 5-15 min, then market the rest (optional) | late-tolerant; fee saving untested |
| trend_slow, macro_fed, cycle_value, cycle_clock | same, up to 60 min | lateness barely matters |
| mix | market for momo/volatility/events changes, else as above | simplest safe start: market for everything, which is what was tested |

On Hyperliquid a "market" order is an IOC limit priced through the book.

### 7d. Stop, funding, outages, bans

- **35% stop** (NOT in any backtest; no book reached it at trial size with orders on time): every 5 minutes compare equity (futures
  wallet + open profit + spot) with its peak, corrected for deposits. At -35%: cancel orders, close all
  reduce-only, sell spot, halt, one alert. No automatic restart.
- **Funding times:** 00, 08, 16 UTC (majors, 8 h; hourly on Hyperliquid). Fills at :05 come after the
  settlement, as in the engine: do not move them before it. Read each coin's interval daily.
- **Maintenance:** check `/sapi/v1/system/status` (0 normal, 1 maintenance) [15]; maintenance calendars are
  not in the pack. Skip, alert, catch up when open.
- **API ban / server down:** positions stay, nothing adjusts. Stop all requests until the ban ends; close by
  hand in the exchange app if needed. Never poll fast enough to get banned; use one IP for one bot.
- A dead-man "cancel all" (Binance `countdownCancelAll` [16], Hyperliquid `scheduleCancel` [17]) cancels
  ORDERS, not positions. Whether Binance's also cancels conditional stops (they sit on the separate algo
  endpoint) is **[unsourced]**: test it before relying on either behaviour.
- Run a second, separate watcher that alerts if the bot has not reported for 15 minutes.
- Test first on the exchange's test system (Binance: `demo-fapi.binance.com` [14]).
- The API key: trading only, no withdrawal, fixed IP.

**What an outage does: worst loss if positions were simply left as they were** (standing targets, hourly
prices, research years; lab has no such test)

| Book | 24 h | 72 h | 72 h since 2022 | Worst 72-h case |
|---|---|---|---|---|
| xsection | -18% | **-74%** | -14% | short DOGE 0.18, Apr 2021, DOGE +382% |
| carry_funding | -15% | **-66%** | -20% | same |
| found_trend | -12% | -34% | -34% | SOL, Nov 2022 |
| intraday_clock | -15% | -33% | -33% | SOL, Nov 2022 |
| mix | -16% | -30% | -30% | SOL, Nov 2022 |
| events | -12% | -21% | -21% | short, Nov 2024 |
| volatility | -13% | -20% | -10% | SOL, May 2021 |
| intraday_momo | -23% | -18% | -18% | BNB, Nov 2022 |
| cycle_clock | -13% | -17% | -17% | BTC |
| macro_fed | -14% | -13% | -13% | ADA |
| trend_slow | -10% | -11% | -11% | BNB |
| cycle_value | -8% | -10% | -10% | BTC |

For books that hold shorts a resting stop-market reduce-only order on each short, far away (for example +40%),
limits this. It is a new rule, not tested; decide it before going live.

### 7e. Where following this run-book differs from the backtest (`lab\engine.py`)

| Difference | Effect (replay, research years, trial size) |
|---|---|
| Engine fills at the OPEN of the bar 5 minutes after the decision; the loop orders seconds after it | filling at the decision time instead: growth intraday_momo 61.6 to 67.6% a year (worst drop -24.9 to -26.7), mix 145.4 to 154.1, found_trend 55.4 to 57.4, volatility 18.4 to 19.9; the other books within 1.3 points |
| Engine trades only at decision rows. A bot that re-trims to target every 5 minutes does not | xsection 166 to 265 orders a week, 74.5 to 67.4% a year, worst drop -29; trend_slow 9 to 14 orders, 41.2 to 38.0; events 2 to 14 orders; mix 176 to 184, 145.4 to 148.0 |
| Engine always sends a full close, however small; step 5 would skip one under the venue minimum | dust stays behind **[untested]**; on Binance perpetuals send closes reduce-only (exempt from the minimum notional [11]); spot has no such exemption **[unsourced]** |
| Engine has no quantity step or venue minimum, only 0.5% of equity | covered by section 3 |
| Engine prices spot at the PERPETUAL's candles; spot and perpetual share one cash pool | basis not modelled; wallet transfers needed (section 6) |
| Engine counts a flip from long to short as one order; the loop sends a reduce-only close and then a new order | each part must pass the venue minimum **[untested]** |
| Engine has no 35% stop, no resting stops, no outages, no partial fills, no spot loan | not in any backtest |

## 8. Verdicts (execution only)

| Book | Verdict | Reason |
|---|---|---|
| found_trend | runnable as is | 97% of growth 1 h late, from 1,000 |
| trend_slow | runnable as is | daily, spot, lateness irrelevant; thin ADA/DOGE spot above about 100k; not on Hyperliquid |
| cycle_value | runnable as is | about 2 orders a week; alert if the Coin Metrics day is missing |
| cycle_clock | runnable as is | trivial; cap spot at 1.0x (largest order is the whole account) |
| macro_fed | runnable with care | orders are easy; five Fed series must be taken at their real publication times |
| xsection | runnable with care | 166 orders a week; shorts need an outage plan (-74% frozen 3 days in the worst case); from 2,000 |
| carry_funding | runnable with care | same short risk (-66%); from 2,000 |
| intraday_momo | runnable with care | needs a live 5-minute loop: 90% kept 15 min late, 74% 1 h, 44% 4 h |
| intraday_clock | runnable with care | must be alive on Friday and Sunday: 11% of growth and -43% drop if every order runs a day late |
| volatility | runnable with care | trades when markets and APIs are stressed; costs there are unmeasured; 13% kept a day late |
| events | runnable with care | rare, large (up to 1.6x gross) orders 15 min after FOMC; the calendar and statement time must be right |
| mix | runnable with care | from 2,000; 5-minute loop, seven rules in one account, netting; 90% kept 1 h late, 71% 4 h |
| baselines (trend, 200-day, hold) | runnable as is | low frequency |

No book is "not runnable". Before real money: run the bot on the test system, then compare its targets with
the backtest's row by row for some weeks.

## Pages read

[1] developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order
[2] bybit-exchange.github.io/docs/v5/position/position-mode
[3] binance.com/en/support/faq/29b45c485d664028b9ca1cdf90b24f6f and .../f80415bea8124f6494566f23c0bf9c38 (read as search excerpts)
[4] hyperliquid.gitbook.io/hyperliquid-docs/trading/margining
[5] developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Kline-Candlestick-Data (search excerpt)
[6] bybit-exchange.github.io/docs/v5/market/kline
[7] okx.com/docs-v5/en/ (table of contents only)
[8] hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint
[9] developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Mark-Price
[10] hyperliquid.gitbook.io/hyperliquid-docs/trading/funding
[11] developers.binance.com/docs/derivatives/usds-margined-futures/error-code
[12] binance.com/en/support/faq/360033162192
[13] binance.com/en/support/faq/937b8e81d03f475c8d7a0d42ec381510
[14] developers.binance.com/docs/derivatives/usds-margined-futures/general-info
[15] developers.binance.com/docs/wallet/others/system-status
[16] developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/Auto-Cancel-All-Open-Orders
[17] hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint
