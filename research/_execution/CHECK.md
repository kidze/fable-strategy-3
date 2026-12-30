# Independent check of SPEC.md (execution), 2026-12-26

Verdict: **sound after corrections.** Exchange facts and replay figures hold. The run-book did not: it named
the wrong signal source for four books and would have traded between decision times.
Scripts: `scratch\execution\check\` (`replay.py` own simulator, `timing.py`, `rejects.py`, `costs.py`,
`dump.py`, `misc.py`). `SPEC.before.md` there is the text before these edits. Research years only.

## What was recomputed and agrees

- Pack facts: fees, funding intervals, max leverage, order types, rate limits, price table, step and minimum
  for seven coins on four venues, spot listings: all match `data\ext\venues\venues.json`.
- Own simulator without rounding equals the engine (relative difference under 1e-14) for intraday_momo,
  xsection, mix.
- Orders a week 114.2 / 165.5 / 175.9; largest gross 2.16 / 1.86 / 1.87: as in the spec.
- Binance rounded accounts (growth kept % / rejected %):

| Book | 2,000 (mine) | 2,000 (spec) | 10,000 (mine) | 10,000 (spec) |
|---|---|---|---|---|
| intraday_momo | 100.5 / 11.8 | 101 / 12 | 99.9 / 0.8 | 100 / 1 |
| xsection | 99.5 / 22.5 | 100 / 22 | 100.1 / 3.8 | 100 / 4 |
| mix | 99.7 / 57.9 | 100 / 58 | 99.9 / 13.8 | 100 / 14 |

  Tracking error at 2,000: 0.75 / 0.99 / 1.04% a year. "Smallest account" 1,000 / 2,000 / 2,000 confirmed.
  Both replays round at TODAY's prices against a fixed account size (a convention, not history).
- Costs, ADA, DOGE (and BTC), from `cost_table.parquet` with the books' own orders (mix, momo, xsection,
  clock): the spec's order-weighted bps and coin figures reproduce (ADA 3.93 at 100k on Binance, DOGE 1.02,
  BTC 0.01).
- Sections 2, 4b, 5 "today" columns, 6 and the outage table match the engineer's own result files; those
  files' script was read, and its outage and margin figures were not rebuilt independently.

## Corrections made in SPEC.md

| # | Where | Was | Now | Evidence |
|---|---|---|---|---|
| 1 | 1b | all signals from Binance public data, "the backtest used it" | trend_slow, macro_fed, cycle_value, cycle_clock, base_btc_200d use Bitstamp BTC daily and Binance SPOT for the rest | `lab\longhist.py` (`_btc`, `_spot_daily`); those strategy files call `long_bars` |
| 2 | 7b step 9 | reconcile against targets every 5 minutes (with step 5 this sends orders) | alerts only; no orders between decision times | `timing.py`: xsection re-trimmed every 5 min: 265 vs 166 orders a week, 67.4 vs 74.5% a year, worst drop -29; trend_slow 38.0 vs 41.2 |
| 3 | 7b step 3 | mix applies the liquidity rule after netting; no statement of when the mix acts | rule sits inside each part; act only at a part's decision time | `lab\book.py` `combine`; `tradable` inside the strategy files |
| 4 | 7a | one "wake" column mixing decision and fill times; wake times 00:05 for cycle_clock, :05 for found_trend and xsection | decision time and backtest fill time shown apart | stamps of each book's weights; `engine.py` delay of 1 bar |
| 5 | 7a | intraday_clock needs 7 days of 1-h closes | 9 days | Sunday 12:00 reads the Friday 16:00 signal, which looks back 168 h |
| 6 | 7a | trend_slow: 300 days; cycle books: "long daily BTC" | plus band state; cycle_value full history | `band_filter`, `ratchet` are path dependent |
| 7 | 7a | Coin Metrics "published D+1 01:30-05:00" only | the backtest counts day D from D+1 12:00 | `data\ext\onchain\MANIFEST.json` |
| 8 | 7a | premium-index plus seven klines "under 20 weight" unconditionally | 17 under 100 rows, 24 up to 500 | Binance weight tiers |
| 9 | 3 | rejected mix orders are "tiny re-trims; the position is still reached" | BTC/ETH orders up to 3.7% of the account; BTC gap 3.5% at the 99th percentile | `rejects.py` |
| 10 | 3 | base_trend row empty | filled from the engineer's own result file | `res_base_trend.json` |
| 11 | 4a | "too kind" list omitted carry_funding and Hyperliquid | added | the spec's own table: carry 2.15 / 2.08 vs 1.92; clock 2.12 vs 1.88 |
| 12 | 4b | maker saving of 3 bps is an "upper bound" | it is the fee difference only; slippage charged by the lab would be saved too | `lab\config.py`: 5 bps fee plus 1-4 bps slippage |
| 13 | 5 | "size is not a constraint under 100k (trend_slow today is close: 86k)" | under about 85k | 86k is below 100k |
| 14 | 6 | "Portfolio Margin pools spot and futures [13]" | pools Cross Margin and the two futures wallets, not spot | page [13] |
| 15 | 6 | "the lab charges 10% a year" on spot above 1.0x | the engine does not; only final reports subtract it | `engine.py` has no loan; PROTOCOL Additions; `lab\freeze.py borrow_drag` |
| 16 | 6 | trend_slow at 35% size "about 1.16x" | target 1.16x, holding 1.21x | engine run at the 35% size (x1.45) |
| 17 | 7d | dead-man cancel "would also cancel resting stops" | unsourced for Binance conditional stops | page [16] says only "all open orders"; stops use the separate algo endpoint |
| 18 | 8 | -43% "if exits run a day late" | if every order runs a day late | the replay delays entries and exits alike |
| 19 | 7e (new) | no list of differences from the backtest | added | `engine.py`, `timing.py` |

## Claims with no source (marked in SPEC.md, or listed here)

- "Positions are net" on Hyperliquid: neither the pack nor a cited page.
- Whether Binance `countdownCancelAll` cancels algo (conditional) stops.
- Maker orders: saving, fill rate, the 5-15 minute post-only step: never backtested.
- Costs in fast markets, in spot books and around FOMC statements: never measured.
- That today's holiday volume is "on the low side".
- That spot orders have no exemption from the venue minimum.
- A resting stop at +40% "limits" the short-squeeze loss: an untested new rule; a stop can also fill badly.
- Portfolio Margin 100,000 USDT minimum (secondary source; already marked).
- Binance 5% BTC haircut: page [3] 29b45c says 5%; the second page [3] f80415 has an example implying 2.5%.
- Binance klines maximum 1,500 rows: a search excerpt only; the cited page did not render.
- Futures fees for Binance and OKX: their fee tables did not render; the pack took them from other official pages.
