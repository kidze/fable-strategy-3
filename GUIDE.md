# GUIDE for research agents

Read `PROTOCOL.md` first (the rules; you may not change it). This page is how to work inside them.

## The job
Find trading / investing rules for crypto that make money AFTER costs on the research years, keep the
worst drop moderate, can be run by a plain bot through an exchange API (orders minutes late are fine),
and have a reason to keep working. Results are ranked by growth per year, then Calmar (growth / worst drop);
the worst-drop budget is about -35%. An honest "nothing here" is a good result; a tuned illusion is the
worst one.

## A strategy file
`strategies/<family>/<name>.py`:

```python
import numpy as np, pandas as pd
from lab.config import MAJORS

META = {"family": "trend_slow", "name": "primary", "desc": "one line saying exactly what it does",
        "params": {"lookbacks": [20, 50, 100]}}

def make_weights(ctx):
    c = ctx.close("1d")[MAJORS]                 # index = bar CLOSE time: the moment each row is known
    sig = np.sign(c / c.rolling(50).mean() - 1)
    w = (sig / len(MAJORS)).fillna(0.0)
    return w.iloc[50:]                           # index = decision time, columns = instruments
```
- Columns: `btc eth sol xrp ada doge bnb hype fartcoin` = Binance USDT perpetuals (long or short, funding
  paid/received). `btc:spot` etc. = spot (long only, no funding, higher fee).
- Values: target weight as a fraction of the account, signed. NaN = leave that instrument alone.
  The account trades to the targets 5 minutes after each decision, skips orders under 0.5% of the
  account, and caps the sum of |weights| at 3.
- Score it:  `.\.venv\Scripts\python.exe -X utf8 -m lab.run strategies\<family>\<name>.py`
  (runs the look-ahead test, then base / double-cost / one-hour-late accounts on 2020-10-01 to H, prints
  one line each, appends to results/ledger.jsonl). Optional in the file: `START = "2021-01-01"`.

## Data (only through `ctx`)
```python
from lab.data import Ctx
ctx = Ctx()                              # research scope: everything known before H = 2025-12-26
b = ctx.bars("4h")                       # dict: open high low close volume traded; any multiple of 5 min
b = ctx.bars("1d", offset="13h")         # days that close at 13:00 UTC
g = ctx.grid()                           # raw 5-minute arrays (ts = bar OPEN time in ns, [n, coins])
f = ctx.funding()                        # funding rate per settlement, index = settlement time
dv = ctx.dollar_volume("1d")             # traded dollars
ctx.ext_list()                           # outside packs: {pack: [series, ...]}
m = ctx.ext("macro", "dgs2")             # index = available_at (when it could be known), columns ts + values
x = ctx.ext_on("macro", "dgs2", c.index) # latest known value at each decision time (as-of join)
from lab.longhist import long_bars, long_grid   # BTC daily from 2011, other majors from 2017 (spot)
```
Outside packs live in `data/ext/<pack>/`; read each pack's `MANIFEST.json` before using a series: it
says what the series is, how late it is published, and whether its history gets revised (a revised
series is a trap: today's file is not what a trader saw then). Packs: macro (Fed, yields, rate
expectations, liquidity, dollar, risk, release calendars), prices (long daily BTC, spot hourly),
onchain (Coin Metrics daily, Fear & Greed, DVOL), deriv (open interest, long/short ratios, premium,
taker-buy volume, hourly), flows (stablecoins, ETF flows, CFTC, Coinbase, Upbit), venues (execution facts).
Slow strategies on the long daily grid: put `GRID = lambda ctx: long_grid(ctx, ["btc"])` and
`START = "2012-06-01"` in the file and use `btc:spot` columns (see strategies/_baselines/btc_200d_long.py).

## In-process tools
```python
from lab.score import evaluate, record, log_sweep
ev = evaluate(W, ctx, stress=False)["base"]      # dict: cagr mdd mdd_intrabar calmar sharpe by_year ...
log_sweep("trend_slow", "ma_grid", table, what="close vs N-day mean, N in 10..300, 3 vol targets")
from lab.tools import wf_pick, realized_vol, expanding_rank, rolling_z, size_for_drop
from lab.checks import lookahead
```
- EVERY sweep is logged with `log_sweep` (one row per variant: its settings + cagr, mdd, calmar, sharpe),
  the bad variants included. The average of everything you tried will be shown beside your pick.
- For every sweep also compute `wf_pick` (pick each year's variant from the years before it) and report it.
  Easiest: `log_sweep(..., curves={label: result.daily() for each variant})` saves the curves and puts the
  walk-forward pick and the average of all variants into the ledger line for you (read `line["wf"]`).

## The seven marks (the lab's own judge)
`.\.venv\Scripts\python.exe -X utf8 -m lab.marks strategies\<family>\<name>.py` computes the marks a to g of
PROTOCOL section 7 the same way for every entry and prints one line (`marks abcdefg`, a dash where one
fails, `?` where it could not be computed). Run it on each entry before you hand in. For mark f
(neighbouring settings) the file must expose its settings:

```python
PARAMS = {"lookback": 50, "vol_days": 30}
NEIGHBOURS = {"lookback": [40, 60], "vol_days": [20, 45]}   # each setting one step down and one step up
META = {"family": "...", "name": "primary", "desc": "...", "params": PARAMS}

def make_weights(ctx, **overrides):
    p = {**PARAMS, **overrides}
    ...
```
The judge runs every neighbour once (`make_weights(ctx, lookback=40)` and so on). The official size of a
book is the one where its worst drop on the harsh in-bar mark is 25%, so what counts is growth per unit
of drop and steadiness, not the size you happen to test at.

## Outside data: what is blocked
`ctx.ext("onchain", "cm_btc_daily")` and `cm_eth_daily` come WITHOUT the exchange-flow and
supply-on-exchange columns: their history is rewritten by the provider (today's numbers disagree with
older copies on a fifth to a third of days), so nothing built on them can be tested. Other series marked
`revisable` in a MANIFEST must be used with care (long lags, coarse features) and the report must say so.
`btc:spot` in the account uses the perpetual's price path with the spot fee and no funding; the real spot
bars are in the prices pack (`spot_btc_1h` ...) if you need the gap between spot and perpetual.

## Hard rules
1. Research scope only. Never `Ctx("full")`, never set FS3_UNSEAL, never read the files under data/
   directly, never look at anything dated after 2025-12-26 05:05 UTC (the sealed year). Prices or facts
   about 2026 from your own knowledge or the web must not shape a rule.
2. The look-ahead test must pass before any number is quoted. Typical leaks: a bar used before it has
   closed; `shift(-1)`; statistics over the whole sample (use expanding or rolling ones); centered
   windows; outside data used at its reference date instead of its publication; resampling that labels a
   bar by its start; choosing coins by what they did later.
3. Costs, funding, the 5-minute delay and the order minimum are part of every number. Do not switch them off.
4. Crypto is the only thing traded. Other series are inputs.
5. No tiny coins, nothing that needs speed. A rule must keep most of its result with orders 15 minutes
   late (`simulate(..., delay=4)`), and must not rest on filling at one exact minute.
6. Write only inside C:\fable-strategy-3: strategies\<family>\, research\<family>\, scratch\<family>\.
   Do not edit lab\, tests\, PROTOCOL.md, GUIDE.md or other families' folders. If you think the lab has a
   bug, prove it in your report; do not patch it.
7. No git. No scheduling or messaging tools. No background processes left behind; every wait has a time
   limit. At most 3 Python processes at a time, started at low priority for long sweeps.
8. Keep console output short. Never print big tables into your context; write them to files.

## Working well
- Start from the plainest version of an idea and score it before adding anything. Keep it as the
  yardstick; an extra rule must earn its place on BOTH halves of the window.
- Say WHY it should pay (who is on the other side, what risk is carried, why it is not arbitraged away)
  and what would break it.
- Prefer few settings, round numbers, and families of neighbouring settings averaged together over one
  sharp setting.
- Look at each year, at each coin, at longs and shorts apart, at the result without the best coin and
  without the best year, at double costs, at one hour late.
- Beat the bars: BTC simply held made +49.6%/yr with a 77% drop on the research window; the plain trend
  book (strategies/_baselines/trend_plain.py) made +26.3%/yr with a 53% drop, Calmar 0.49.
- Costs were raised on 2026-12-26 05:50 UTC to the measured order-book figures (PROTOCOL, Additions):
  slippage DOGE 2.5, ADA 4, FARTCOIN 35 bps. Numbers scored before that moment are slightly too kind
  for ADA / DOGE and far too kind for FARTCOIN: re-score your entries before you hand in.
- A result that looks too good (Calmar far above 2, Sharpe above 2.5 on years of data) is probably a
  leak or a bug: find it before you report it.

## What to hand in
- At most THREE entries: `strategies/<family>/primary.py`, `alt1.py`, `alt2.py` (fewer is fine; zero is
  fine if nothing holds). Each scored with `lab.run` (so it is in the ledger with its look-ahead result).
- `research/<family>/REPORT.md`, at most 150 lines: the ideas tried in the order tried (a table: idea,
  variants tried, average result, best result, verdict), the sweeps and their walk-forward picks, the
  entries with their three score lines, the reason each should keep working, the weak points, and what
  you would test next.
- Your final answer: the structured summary asked for in your task.

## Round 2 (from 2026-12-26 06:40 UTC): final entries

Read PROTOCOL.md, Additions, "round 2". In short, for a `final.py`:

* **Liquidity rule (mandatory).** `from lab.tools import tradable`; a coin gets a non-zero target only while
  `tradable(ctx)` is True for it at the decision time:
  `ok = tradable(ctx).reindex(W.index, method="ffill").fillna(False)` (index = day ends, known then), then
  `W = W.where(ok[coins], 0.0)`. Rank-based books rank only the tradable coins. A spot column `btc:spot`
  uses the gate of `btc`.
* **Settings exposed.** `PARAMS = {...}` (at most 8 numbers that matter), `NEIGHBOURS = {"name": [down, up]}`
  with real steps (about a quarter to a half away, not 1%), `make_weights(ctx, **overrides)` merging
  `{**PARAMS, **overrides}`.
* **Deterministic.** Round a ranked quantity to 10 decimals and rank with `method="average"`; iterate coins
  in a fixed order; no randomness, no files, no caches on disk, no `Ctx()` inside the file.
* **No re-tuning.** Every setting keeps the audited entry's value.
* The judge now prints the official size (worst in-bar drop 25%), growth at that size, growth since 2022,
  the share of orders under 1% of the hour's dollars and the largest order since 2022. Mark g needs 99%
  under 1% AND nothing above 1% since 2022, at the official size.
* `ctx.funding()` now shows a settlement that falls exactly on the context's end (it used to drop it, which
  made honest 8-hour books fail the look-ahead test). Exactly-zero funding rates are real rates.

### Round 2, later notes (2026-12-26)

* **Gate the targets you HOLD, not only the rows you write.** If a file writes a row only when a target
  changes, apply the liquidity rule to the per-bar (or per-day) targets BEFORE reducing them to changes;
  otherwise a coin that stops being tradable stays open until its next change (found by a round-2 engineer).
* `tradable(ctx)` reads `ctx.traded_dollars("1h")`: the perpetual's real dollars. It equals
  `ctx.dollar_volume("1h")` except for SOL, whose panel volume before 2026-05 is the spot market's (about a
  fifth of the perpetual's). Do not use SOL's panel volume as a signal.

## The wide universe (only when `data/panels_wide/READY` exists)

`w = ctx.widen()` gives the same moment in time on a second, much larger store: the lab's 9 coins first,
then every other Binance USDT perpetual that ever cleared the liquidity floor, DELISTED ONES INCLUDED
(`w.coins`; read `research/_wide_pack/FOR_RESEARCHERS.md` first: what the store is and its traps; do not
open the store's `meta.json` or the other files of that folder, they reach past the research years).
Everything works on it as on `ctx`:
`w.close("1h")`, `w.bars("4h")`, `w.funding()`, `w.dollar_volume("1d")`, `w.traded_dollars("1h")`,
`tradable(w)`. Calling `ctx.widen()` inside `make_weights` is allowed (building a `Ctx` is not).

* A coin's columns are NaN before its first bar and after its last one (delisting). Never fill prices
  forward across the end of a coin's life; a target for a coin without a price is ignored by the account.
* `tradable(w)` is mandatory and decides the universe on each day (a new listing needs 30 full days first).
  Decide the day's coin list from it only: never from "coins that exist today" or from the full-sample
  statistics of a coin. Shares must be computed from what is tradable at that moment.
* Return targets for wide coins as plain columns (`"link"`, `"1000pepe"`): perpetuals only, no `:spot`.
  The account widens by itself. A position in a coin whose data ends is paid out at its last close.
* Costs for coins outside the measured table: 5 + 5 basis points a side. Funding intervals differ by coin
  and over time (8, 4, 2, 1 hours): use `w.funding()` as given, do not assume 8 hours.
* The wide arrays are large (hundreds of coins x 767,000 bars): prefer `w.close("1h")` / `w.bars("1h")` or
  coarser over the raw 5-minute `w.grid()`, and select columns before copying.
* Report every wide result three ways: all tradable coins, only the lab's 7 majors, only the coins outside
  the 9 (the coins no earlier rule was built on).
* Columns: return only the coins your rule ever used, or all of them, as you like. The look-ahead test
  accepts a coin that is missing from the shorter run as long as it holds no target up to the cut (a coin
  first used later); a coin that holds a target before the cut in one run only fails the test.
* The store's coin list was built up to today, so a handful of names belong to coins with no price in the
  research years. Never read anything from the list of names itself: only `tradable(w)` decides.
